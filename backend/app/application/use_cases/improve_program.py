"""Bring a program up: the gaps it has, and a copy of it with the exercises the person chose."""

import math
from dataclasses import dataclass, replace
from decimal import Decimal
from enum import StrEnum

from app.application.services.workout_view import RestRules
from app.application.use_cases.save_program import SaveProgram
from app.domain.entities.exercise import ExerciseEntity, Muscle
from app.domain.entities.preferences import UserSettingsEntity
from app.domain.entities.program import (
    AdjustmentEntity,
    DayDraft,
    DayExerciseEntity,
    ProgramDraft,
    ProgramEntity,
)
from app.domain.exceptions import ProgramNotFoundError, ProgramTooLongError
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.limit_repository import ILimitRepository
from app.domain.interfaces.preferences_repository import IPreferencesRepository
from app.domain.interfaces.program_repository import IProgramRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.domain.services.program_analysis import analyze
from app.domain.services.program_improve import Gap, suggest_gaps
from app.domain.services.program_norms import ProgramNorms
from app.engine.config import EngineConfig
from app.engine.day_plan import DayItem, estimate_minutes
from app.engine.types import Scheme

_MINUTES_STEP = 5


class TimeMode(StrEnum):
    TRIM = "trim"  # take out the minor exercises until the day fits
    EXTEND = "extend"  # keep the days and raise the time of the questionnaire


@dataclass(frozen=True)
class Choice:
    muscle: Muscle
    exercise_id: int
    day_id: int
    sets: int


@dataclass(frozen=True)
class DayInfo:
    id: int
    name: str
    minutes: int  # now


@dataclass(frozen=True)
class Suggestions:
    gaps: list[Gap]
    days: list[DayInfo]
    budget_minutes: int | None


@dataclass(frozen=True)
class DayLength:
    name: str
    before: int
    after: int
    over: bool
    removed: tuple[str, ...]  # taken out to make it fit


@dataclass
class _Row:
    plan: DayExerciseEntity
    name: str
    exercise: ExerciseEntity
    added: bool = False


class ImproveProgram:
    def __init__(
        self,
        preferences: IPreferencesRepository,
        exercises: IExerciseRepository,
        programs: IProgramRepository,
        limits: ILimitRepository,
        save_program: SaveProgram,
        rest_rules: RestRules,
        norms: ProgramNorms,
        config: EngineConfig,
        uow: IUnitOfWork,
        language: str = "ru",
    ) -> None:
        self._language = language
        self._preferences = preferences
        self._exercises = exercises
        self._programs = programs
        self._limits = limits
        self._save_program = save_program
        self._rest_rules = rest_rules
        self._norms = norms
        self._config = config
        self._uow = uow

    async def _program(self, user_id: int, program_id: int) -> ProgramEntity:
        program = await self._programs.get(program_id, user_id)
        if program is None:
            raise ProgramNotFoundError
        return program

    def _minutes(self, rows: list[_Row], settings: UserSettingsEntity) -> int:
        items = [
            DayItem(
                position,
                row.plan.sets,
                self._rest_rules.working(row.plan.rest_seconds, row.exercise.is_compound, settings),
                0,
                row.exercise.is_compound,
                row.plan.priority,
                row.exercise.primary_muscles,
                row.exercise.secondary_muscles,
            )
            for position, row in enumerate(rows)
        ]
        return estimate_minutes(items, self._config)

    def _limit(self, budget: int | None) -> float | None:
        return None if budget is None else budget * (1 + self._norms.time_tolerance)

    def _trim(self, rows: list[_Row], settings: UserSettingsEntity, limit: float) -> list[_Row]:
        """Minor exercises of the day come out from its end: first those whose muscles are worked
        by the others anyway. What was just added stays."""
        rows = list(rows)

        def minor(row: _Row, position: int) -> bool:
            main = position < 2 or row.exercise.is_compound or row.plan.priority is True
            return not row.added and not main

        def repeats(row: _Row) -> bool:
            others = {
                m
                for other in rows
                if other is not row
                for m in (*other.exercise.primary_muscles, *other.exercise.secondary_muscles)
            }
            return (
                bool(row.exercise.primary_muscles) and set(row.exercise.primary_muscles) <= others
            )

        while self._minutes(rows, settings) > limit:
            candidates = [r for i, r in enumerate(rows) if minor(r, i)]
            if not candidates:
                break
            pick = next((r for r in reversed(candidates) if repeats(r)), candidates[-1])
            rows.remove(pick)
        return rows

    async def suggestions(self, user_id: int, program_id: int) -> Suggestions:
        program = await self._program(user_id, program_id)
        profile = await self._preferences.get_profile(user_id)
        coach = await self._preferences.get_coach(user_id)
        settings = await self._preferences.get_settings(user_id)
        exercises = {e.id: e for e in await self._exercises.search(user_id, "", None, None)}
        analysis = analyze(
            program,
            exercises,
            profile.experience,
            coach.accents,
            self._norms,
            profile.days_per_week,
        )
        gaps = suggest_gaps(
            program,
            exercises,
            analysis,
            coach.accents,
            profile.experience,
            self._norms,
            coach.cautions,
            coach.excluded,
            await self._limits.list_active(user_id),
            profile.days_per_week,
        )
        days = [
            DayInfo(
                day.id,
                day.name,
                self._minutes(
                    [
                        _Row(r.plan, r.name, exercises[r.plan.exercise_id])
                        for r in day.exercises
                        if r.plan.exercise_id in exercises
                    ],
                    settings,
                ),
            )
            for day in program.days
        ]
        return Suggestions(gaps, days, profile.minutes)

    async def _build(
        self,
        user_id: int,
        program: ProgramEntity,
        choices: list[Choice],
        mode: TimeMode | None,
    ) -> tuple[list[DayDraft], list[AdjustmentEntity], list[DayLength]]:
        profile = await self._preferences.get_profile(user_id)
        settings = await self._preferences.get_settings(user_id)
        exercises = {e.id: e for e in await self._exercises.search(user_id, "", None, None)}
        days_by_id = {d.id for d in program.days}
        if any(c.day_id not in days_by_id or c.exercise_id not in exercises for c in choices):
            raise ProgramNotFoundError
        limit = self._limit(profile.minutes)
        drafts: list[DayDraft] = []
        adjustments = list(program.adjustments)
        lengths: list[DayLength] = []
        for day in program.days:
            rows = [
                _Row(r.plan, r.name, exercises[r.plan.exercise_id])
                for r in day.exercises
                if r.plan.exercise_id in exercises
            ]
            before = self._minutes(rows, settings)
            for choice in (c for c in choices if c.day_id == day.id):
                exercise = exercises[choice.exercise_id]
                shared = program.defaults
                plan = DayExerciseEntity(
                    exercise.id,
                    Scheme.STRAIGHT,
                    choice.sets,
                    shared.reps_low,
                    shared.reps_high,
                    None,
                    shared.progression,
                    custom=choice.sets != shared.sets,
                )
                rows.append(_Row(plan, exercise.name, exercise, added=True))
                adjustments.append(
                    AdjustmentEntity(
                        day.name, None, False, "", exercise.name, "added", choice.muscle
                    )
                )
            kept = rows
            if mode == TimeMode.TRIM and limit is not None:
                kept = self._trim(rows, settings, limit)
            removed = tuple(r.name for r in rows if r not in kept)
            adjustments.extend(
                AdjustmentEntity(day.name, None, False, name, None, "time") for name in removed
            )
            after = self._minutes(kept, settings)
            lengths.append(
                DayLength(day.name, before, after, limit is not None and after > limit, removed)
            )
            # A superset whose other half was taken out is an ordinary exercise again.
            groups = [r.plan.superset_group for r in kept if r.plan.superset_group is not None]
            plans = tuple(
                replace(r.plan, superset_group=None)
                if r.plan.superset_group is not None and groups.count(r.plan.superset_group) < 2
                else r.plan
                for r in kept
            )
            drafts.append(DayDraft(None, day.name, day.weekdays, plans))
        return drafts, adjustments, lengths

    async def preview(
        self, user_id: int, program_id: int, choices: list[Choice], mode: TimeMode | None
    ) -> list[DayLength]:
        program = await self._program(user_id, program_id)
        _, _, lengths = await self._build(user_id, program, choices, mode)
        return lengths

    async def apply(
        self, user_id: int, program_id: int, choices: list[Choice], mode: TimeMode | None
    ) -> int:
        """The copy is made active; the program it came from stays."""
        program = await self._program(user_id, program_id)
        days, adjustments, lengths = await self._build(user_id, program, choices, mode)
        longest = max((d.after for d in lengths), default=0)
        if any(d.over for d in lengths):
            if mode != TimeMode.EXTEND:
                raise ProgramTooLongError
            profile = await self._preferences.get_profile(user_id)
            raised = math.ceil(Decimal(longest) / _MINUTES_STEP) * _MINUTES_STEP
            await self._preferences.save_profile(user_id, replace(profile, minutes=raised))
        draft = ProgramDraft(
            f"{program.name}, {'improved' if self._language == 'en' else 'улучшенная'}",
            program.schedule,
            program.defaults,
            tuple(days),
        )
        new_id = await self._save_program.execute(user_id, None, draft)
        await self._programs.set_adjustments(new_id, tuple(adjustments))
        await self._programs.activate(new_id, user_id)
        await self._uow.commit()
        return new_id

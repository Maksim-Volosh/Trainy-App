"""The ready program for the answers of the questionnaire: shown first, then taken."""

from dataclasses import dataclass

from app.application.services.workout_view import RestRules
from app.application.use_cases.save_program import SaveProgram
from app.domain.entities.exercise import ExerciseEntity
from app.domain.entities.preferences import ProfileEntity, UserSettingsEntity
from app.domain.entities.program import (
    AdjustmentEntity,
    DayDraft,
    DayExerciseEntity,
    ProgramDraft,
    ProgramEntity,
    Schedule,
)
from app.domain.exceptions import ProgramNotFoundError
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.preferences_repository import IPreferencesRepository
from app.domain.interfaces.program_repository import IProgramRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository
from app.domain.services.program_catalog import (
    CATALOG,
    CatalogProgram,
    Fit,
    build_catalog_program,
    get_catalog_program,
    program_fit,
)
from app.domain.services.program_templates import Template, TemplateExercise, build_program
from app.domain.services.program_texts_en import catalog_program, russian_name
from app.domain.services.program_texts_en import template as localized
from app.domain.services.schedule import usual_weekdays
from app.domain.services.training_style import detect_style
from app.engine.config import EngineConfig
from app.engine.day_plan import DayItem, estimate_minutes
from app.engine.types import Scheme, Target

# A day may be this much longer than the time there is.
_SPARE_MINUTES = 10


@dataclass(frozen=True)
class PreviewExercise:
    exercise: ExerciseEntity
    plan: TemplateExercise


@dataclass(frozen=True)
class PreviewDay:
    name: str
    exercises: tuple[PreviewExercise, ...]
    minutes: int


@dataclass(frozen=True)
class ProgramPreview:
    name: str
    defaults: Target
    days: tuple[PreviewDay, ...]
    adjustments: tuple[AdjustmentEntity, ...]


@dataclass(frozen=True)
class CatalogItem:
    program: CatalogProgram
    fit: Fit
    preview: ProgramPreview
    is_current: bool  # the active program is this one, as it was taken


def _same_program(program: ProgramEntity, preview: ProgramPreview) -> bool:
    """Whether a stored program is still the previewed one: edits make it the user's own."""
    if russian_name(program.name) != russian_name(preview.name) or len(program.days) != len(
        preview.days
    ):
        return False
    for stored, planned in zip(program.days, preview.days, strict=True):
        if russian_name(stored.name) != russian_name(planned.name) or len(stored.exercises) != len(
            planned.exercises
        ):
            return False
        for left, right in zip(stored.exercises, planned.exercises, strict=True):
            plan = left.plan
            if (plan.exercise_id, plan.sets, plan.reps_low, plan.reps_high) != (
                right.exercise.id,
                right.plan.sets,
                right.plan.reps_low,
                right.plan.reps_high,
            ):
                return False
    return True


class ProgramFromTemplate:
    def __init__(
        self,
        preferences: IPreferencesRepository,
        exercises: IExerciseRepository,
        programs: IProgramRepository,
        log: IWorkoutLogRepository,
        save_program: SaveProgram,
        rest_rules: RestRules,
        config: EngineConfig,
        uow: IUnitOfWork,
        language: str = "ru",
    ) -> None:
        self._language = language
        self._preferences = preferences
        self._exercises = exercises
        self._programs = programs
        self._log = log
        self._save_program = save_program
        self._rest_rules = rest_rules
        self._config = config
        self._uow = uow

    def _preview_of(
        self,
        template: Template,
        profile: ProfileEntity,
        settings: UserSettingsEntity,
        by_slug: dict[str, ExerciseEntity],
    ) -> ProgramPreview:
        def minutes(rows: list[PreviewExercise]) -> int:
            items = [
                DayItem(
                    position,
                    row.plan.sets,
                    self._rest_rules.working(None, row.exercise.is_compound, settings),
                    0,
                    row.exercise.is_compound,
                    None,
                    row.exercise.primary_muscles,
                    row.exercise.secondary_muscles,
                )
                for position, row in enumerate(rows)
            ]
            return estimate_minutes(items, self._config)

        template = localized(template, self._language)
        days = []
        adjustments: list[AdjustmentEntity] = []
        for day in template.days:
            rows = [PreviewExercise(by_slug[p.slug], p) for p in day.exercises]
            limit = None if profile.minutes is None else profile.minutes + _SPARE_MINUTES
            if limit is not None and minutes(rows) > limit:
                rows = rows[:-1]
            days.append(PreviewDay(day.name, tuple(rows), minutes(rows)))
            adjustments.extend(
                AdjustmentEntity(
                    day.name,
                    change.area,
                    change.excluded,
                    by_slug[change.removed].name,
                    by_slug[change.added].name if change.added else None,
                )
                for change in day.changes
            )
        defaults = Target(
            Scheme.STRAIGHT,
            template.sets,
            template.reps_low,
            template.reps_high,
            template.progression,
        )
        return ProgramPreview(template.name, defaults, tuple(days), tuple(adjustments))

    async def _library(self, user_id: int) -> dict[str, ExerciseEntity]:
        library = await self._exercises.search(user_id, "", None, None)
        return {e.slug: e for e in library if e.owner_id is None and e.slug is not None}

    async def preview(self, user_id: int) -> ProgramPreview:
        profile = await self._preferences.get_profile(user_id)
        coach = await self._preferences.get_coach(user_id)
        settings = await self._preferences.get_settings(user_id)
        library = await self._library(user_id)
        template = build_program(profile, coach.cautions, coach.excluded, library)
        return self._preview_of(template, profile, settings, library)

    async def catalog(self, user_id: int, days_per_week: int | None) -> list[CatalogItem]:
        """Every ready program, the best fit first; `days_per_week` stands in for the answer."""
        profile = await self._preferences.get_profile(user_id)
        coach = await self._preferences.get_coach(user_id)
        settings = await self._preferences.get_settings(user_id)
        by_slug = await self._library(user_id)
        everything = {e.id: e for e in await self._exercises.search(user_id, "", None, None)}
        style = detect_style(await self._log.list_all(user_id), everything)
        active = next(
            (p for p in await self._programs.list_summaries(user_id) if p.is_active), None
        )
        current = None if active is None else await self._programs.get(active.id, user_id)
        items = []
        for program in CATALOG:
            preview = self._preview_of(
                build_catalog_program(program, profile, coach.cautions, coach.excluded, by_slug),
                profile,
                settings,
                by_slug,
            )
            items.append(
                CatalogItem(
                    catalog_program(program, self._language),
                    program_fit(program, profile, days_per_week, style),
                    preview,
                    current is not None and _same_program(current, preview),
                )
            )
        return sorted(items, key=lambda item: -item.fit.score)

    async def take(self, user_id: int) -> int:
        """Create the previewed program and make it the active one."""
        return await self._take(user_id, await self.preview(user_id))

    async def take_catalog(self, user_id: int, catalog_id: str) -> int:
        """The same for a program of the catalogue."""
        program = get_catalog_program(catalog_id)
        if program is None:
            raise ProgramNotFoundError()
        profile = await self._preferences.get_profile(user_id)
        coach = await self._preferences.get_coach(user_id)
        settings = await self._preferences.get_settings(user_id)
        library = await self._library(user_id)
        template = build_catalog_program(program, profile, coach.cautions, coach.excluded, library)
        preview = self._preview_of(template, profile, settings, library)
        return await self._take(user_id, preview)

    async def _take(self, user_id: int, preview: ProgramPreview) -> int:
        weekdays = usual_weekdays(len(preview.days))
        days = tuple(
            DayDraft(
                None,
                day.name,
                (weekdays[position % len(weekdays)],),
                tuple(
                    DayExerciseEntity(
                        row.exercise.id,
                        Scheme.STRAIGHT,
                        row.plan.sets,
                        row.plan.reps_low,
                        row.plan.reps_high,
                        None,
                        row.plan.progression,
                        row.plan.custom,
                    )
                    for row in day.exercises
                ),
            )
            for position, day in enumerate(preview.days)
        )
        draft = ProgramDraft(preview.name, Schedule.WEEKDAYS, preview.defaults, days)
        program_id = await self._save_program.execute(user_id, None, draft)
        await self._programs.set_adjustments(program_id, preview.adjustments)
        await self._programs.activate(program_id, user_id)
        await self._uow.commit()
        return program_id

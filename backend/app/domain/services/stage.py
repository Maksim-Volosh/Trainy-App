"""The facts of the current stage, gathered from all workouts of a user."""

from datetime import date
from decimal import Decimal
from itertools import pairwise

from app.domain.entities.exercise import ExerciseEntity, Muscle
from app.domain.entities.program import ProgramEntity
from app.domain.entities.workout import WorkoutEntity
from app.domain.interfaces.program_repository import IProgramRepository
from app.domain.services.journal import Performance, map_performance_to_session, performances
from app.engine.config import EngineConfig
from app.engine.progress import best_set
from app.engine.reasons import Reason, StageFacts, reasons
from app.engine.stage import prior_best, stage_start

_JUMPS_WORKOUTS = 8


def training_days(workouts: list[WorkoutEntity]) -> list[date]:
    return sorted({w.performed_on for w in workouts if any(item.sets for item in w.exercises)})


async def active_program(programs: IProgramRepository, user_id: int) -> ProgramEntity | None:
    for summary in await programs.list_summaries(user_id):
        if summary.is_active:
            return await programs.get(summary.id, user_id)
    return None


class Stage:
    """Reads the workouts once; `reasons` is then asked per exercise or for all of them."""

    def __init__(
        self,
        workouts: list[WorkoutEntity],
        exercises: dict[int, ExerciseEntity],
        program: ProgramEntity | None,
        today: date,
        config: EngineConfig,
        planned: dict[Muscle, Decimal] | None = None,
    ) -> None:
        self._exercises = exercises
        self._workouts = workouts
        self._config = config
        trained = [w for w in workouts if any(item.sets for item in w.exercises)]
        days = training_days(trained)
        self.start = stage_start(days, config)
        first = self.start or (days[0] if days else today)
        self._pause = None
        self.paused_on: date | None = None
        if self.start is not None:
            self.paused_on = days[days.index(self.start) - 1]
            self._pause = (self.start - self.paused_on).days
        current = [w for w in trained if w.performed_on >= first]
        current_days = sorted({w.performed_on for w in current})
        self._weeks = max(1, round(((today - first).days + 1) / 7))
        self._per_week = (Decimal(len(current_days)) / self._weeks).quantize(Decimal("0.1"))
        ends = [*current_days, today]
        gaps = sorted(((b - a).days for a, b in pairwise(ends)), reverse=True)
        self._gaps = tuple(gaps[:2])
        self._longest = max(pairwise(ends), key=lambda pair: pair[1] - pair[0], default=None)
        self._planned = planned or {}
        self._share = self._planned_share(current, program)

    def _planned_share(
        self, workouts: list[WorkoutEntity], program: ProgramEntity | None
    ) -> int | None:
        if program is None:
            return None
        plans = {d.id: {e.plan.exercise_id for e in d.exercises} for d in program.days}
        shares = [
            len(plan & {i.exercise_id for i in w.exercises if i.sets}) / len(plan)
            for w in workouts
            if w.program_day_id is not None and (plan := plans.get(w.program_day_id))
        ]
        if len(shares) < self._config.reason_planned_workouts:
            return None
        return round(sum(shares) / len(shares) * 100)

    def reasons(
        self,
        exercise: ExerciseEntity | None,
        done: list[Performance],
        body: Decimal = Decimal(0),
        regained: bool = True,
    ) -> tuple[Reason, ...]:
        """Without an exercise: what holds for all of them."""
        count, muscle, planned, back = None, None, None, regained
        weights: tuple[Decimal, ...] = ()
        if exercise is not None:
            sessions = tuple(map_performance_to_session(p) for p in done)
            current = [s for s in sessions if self.start is None or s.day >= self.start]
            # A light workout is no miss, though it is not in `done`.
            count = sum(
                1
                for p in performances(self._workouts, exercise.id)
                if self.start is None or p.day >= self.start
            )
            # The least planned of its main muscles that the program works at all.
            in_plan = [m for m in exercise.primary_muscles if self._planned.get(m, Decimal(0)) > 0]
            if in_plan:
                muscle = min(in_plan, key=lambda m: self._planned[m])
                planned = self._planned[muscle]
            weights = tuple(
                fact.weight
                for s in current[-_JUMPS_WORKOUTS:]
                if (fact := best_set(s, body, self._config)) is not None
            )
            prior = prior_best(sessions, self.start, body, self._config)
            back = prior is None or prior.regained
        facts = StageFacts(
            pause_days=self._pause,
            start=self.start,
            per_week=self._per_week,
            longest_gaps=self._gaps,
            weeks=self._weeks,
            done=count,
            muscle=muscle,
            planned_sets=planned,
            weights=weights,
            planned_share=self._share,
            regained=back,
            paused_on=self.paused_on,
            longest_gap=self._longest,
        )
        return reasons(facts, self._config)

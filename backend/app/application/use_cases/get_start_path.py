from collections import Counter
from dataclasses import replace
from datetime import date

from app.application.use_cases.get_progress import GetProgress
from app.domain.entities.start_path import PathFacts, StartPath, StepState
from app.domain.entities.workout import WorkoutSource
from app.domain.interfaces.preferences_repository import IPreferencesRepository
from app.domain.interfaces.program_repository import IProgramRepository
from app.domain.interfaces.start_path_repository import IStartPathRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository
from app.domain.services.start_path import build_path, visible
from app.engine.progress import Status


class GetStartPath:
    """The card of the newcomer: the steps, which one is next and what is new since last time."""

    def __init__(
        self,
        path: IStartPathRepository,
        preferences: IPreferencesRepository,
        programs: IProgramRepository,
        log: IWorkoutLogRepository,
        progress: GetProgress,
        uow: IUnitOfWork,
        review_workouts: int,
    ) -> None:
        self._path = path
        self._preferences = preferences
        self._programs = programs
        self._log = log
        self._progress = progress
        self._uow = uow
        self._review_workouts = review_workouts

    async def _facts(self, user_id: int, today: date) -> PathFacts:
        profile = await self._preferences.get_profile(user_id)
        coach = await self._preferences.get_coach(user_id)
        workouts = await self._log.list_all(user_id)
        own = [
            w
            for w in workouts
            if w.source != WorkoutSource.IMPORT and any(i.sets for i in w.exercises)
        ]
        per_exercise = Counter(
            item.exercise_id for w in workouts for item in w.exercises if item.sets
        )
        best = max(per_exercise.values(), default=0)
        ready = False
        # The statuses are worked out only when some exercise has enough workouts for one.
        if best >= self._review_workouts:
            overview = await self._progress.execute(user_id, today, "all", workouts)
            ready = any(row.status != Status.LOW_DATA for row in overview.exercises)
        return PathFacts(
            onboarded=profile.onboarded,
            experience=profile.experience,
            has_body_weight=profile.body_weight is not None,
            has_program=any(s.is_active for s in await self._programs.list_summaries(user_id)),
            imported_workouts=sum(w.source == WorkoutSource.IMPORT for w in workouts),
            own_workouts=len(own),
            lessons_read=len([i for i in coach.lessons_read if i != "card"]),
            reminder_on=coach.reminder,
            best_exercise_workouts=best,
            review_ready=ready,
        )

    async def execute(self, user_id: int, today: date) -> StartPath | None:
        """None when the card is not shown: hidden, faded, finished long ago, or not a newcomer."""
        state = await self._path.get(user_id)
        if not visible(state, today):
            return None
        facts = await self._facts(user_id, today)
        first_view = state.first_seen_on is None
        if first_view:
            overview = build_path(facts, state, self._review_workouts, first_view=True)
            # Whoever has trained for a while already is not a newcomer: no card, ever.
            veteran = facts.own_workouts >= self._review_workouts
            seen = tuple(s.id.value for s in overview.steps if s.state == StepState.DONE)
            celebrated = tuple(m.value for m in overview.milestones_done)
            claimed = await self._path.claim_first_view(user_id, today, seen, celebrated, veteran)
            await self._uow.commit()
            if claimed:
                return None if veteran else overview
            state = await self._path.get(user_id)
            if not visible(state, today):
                return None
        path = build_path(facts, state, self._review_workouts)
        if path.finished and state.finished_on is None:
            await self._path.save(user_id, replace(state, finished_on=today))
            await self._uow.commit()
        return path

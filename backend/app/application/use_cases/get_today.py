"""The home screen: the next day of the program with a suggestion per exercise."""

from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta
from decimal import Decimal

from app.application.services.workout_view import RestRules, map_settings_to_addons
from app.application.use_cases.finish_workout import FinishWorkout
from app.application.use_cases.suggest_exercise import ExerciseSuggestion, SuggestExercise
from app.domain.entities.exercise import ExerciseEntity, Muscle, RecordType
from app.domain.entities.limit import LimitEntity
from app.domain.entities.plan import PlannedWorkoutEntity
from app.domain.entities.preferences import (
    CoachSettingsEntity,
    Experience,
    UserSettingsEntity,
)
from app.domain.entities.program import DayEntity, ProgramEntity, Schedule
from app.domain.entities.workout import WarmupMode, WorkoutEntity
from app.domain.interfaces.body_weight_repository import IBodyWeightRepository
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.exercise_settings_repository import IExerciseSettingsRepository
from app.domain.interfaces.limit_repository import ILimitRepository
from app.domain.interfaces.plan_repository import IPlanRepository
from app.domain.interfaces.preferences_repository import IPreferencesRepository
from app.domain.interfaces.program_repository import IProgramRepository
from app.domain.interfaces.user_repository import IUserRepository
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository
from app.domain.services.areas import break_reason_for, note_for, pain_of
from app.domain.services.duration import personal_factor
from app.domain.services.even_targets import even_targets_on
from app.domain.services.first_weight import light_start
from app.domain.services.journal import (
    body_of,
    excused_days,
    felt_easier_last,
    goal_set,
    map_performance_to_history,
    muscle_days,
    performances,
    personal_break,
    progress_of,
    tired_streak,
    unwell_days,
)
from app.domain.services.light_week import (
    is_light,
    light_floor,
    lighten_program,
    monday,
    worth_offering,
)
from app.domain.services.muscle_volume import HALF, MuscleVolume, planned_volume, weekly_volume
from app.domain.services.next_day import next_day
from app.domain.services.schedule import long_pause, missed_workout, planned_workouts
from app.domain.services.stage import training_days
from app.domain.services.warmup_coverage import warmed_by
from app.engine.config import EngineConfig
from app.engine.day_plan import DayItem, estimate_minutes, shorten
from app.engine.plan import PlannedSet, warmup_sets
from app.engine.progress import Status
from app.engine.stage import stage_start
from app.engine.types import BreakReason, Flag, Target
from app.engine.types import WeightType as EngineWeightType

# How often the body weight is asked for, and how long after the first visit it starts.
WEIGH_INTERVAL_DAYS = 7


@dataclass(frozen=True)
class TodayExercise:
    exercise: ExerciseEntity
    suggestion: ExerciseSuggestion
    record_close: bool  # the suggested weight has never been lifted
    # Set where the exercise is going down or stuck, and the user wants the marks.
    stall: Status | None
    stall_since: date | None
    pain: LimitEntity | None
    caution_note: str | None


@dataclass(frozen=True)
class TodayCut:
    """The day fitted into the time; exercises are named by their position in the day."""

    budget: int
    minutes: int
    fits: bool
    short_warmup: bool
    rest: dict[int, tuple[int, int]]  # seconds before and after
    sets: dict[int, tuple[int, int]]
    removed: tuple[int, ...]
    pairs: tuple[tuple[int, int], ...]  # supersets offered to save time


@dataclass(frozen=True)
class TodayDay:
    day: DayEntity
    number: int
    total: int
    minutes: int
    exercises: tuple[TodayExercise, ...]
    items: tuple[DayItem, ...]  # what the length is estimated from
    ask_break_reason: bool
    can_report: bool  # the break add-on is on
    usual_minutes: int | None  # from the questionnaire
    cut: TodayCut | None  # None when no time was given


@dataclass(frozen=True)
class Today:
    active: WorkoutEntity | None
    program: ProgramEntity | None
    day: TodayDay | None
    last_workout: date | None
    volume: list[MuscleVolume] | None  # None when the counter is switched off
    planned_volume: dict[Muscle, Decimal]  # by the active program; empty without one
    exercise_names: dict[int, str]
    settings: UserSettingsEntity
    missed: PlannedWorkoutEntity | None
    # A program tied to weekdays has nothing planned for today.
    rest_day: bool
    upcoming: dict[int, PlannedWorkoutEntity]  # by day ID, the next date of each day
    limit_questions: list[LimitEntity]  # time to ask how it is now
    whats_new: bool
    # The last workout finished today, with something recorded in it.
    done_today: int | None = None
    # The day the program has in turn, when the user chose another one by hand.
    due_day_name: str | None = None
    # The latest workouts all went with no energy: a soft hint to rest.
    tired_streak: bool = False
    # Time to suggest a weighing: the last one is a week old, or there is none.
    weigh_in_due: bool = False
    light_week: bool = False  # this week is a light one
    # The Sunday it lasts until, or the Monday one is planned from.
    light_until: date | None = None
    light_from: date | None = None
    light_offer: bool = False  # time to suggest one


class GetToday:
    def __init__(
        self,
        log: IWorkoutLogRepository,
        programs: IProgramRepository,
        exercises: IExerciseRepository,
        exercise_settings: IExerciseSettingsRepository,
        preferences: IPreferencesRepository,
        suggest_exercise: SuggestExercise,
        finish: FinishWorkout,
        rest_rules: RestRules,
        plan: IPlanRepository,
        config: EngineConfig,
        limits: ILimitRepository,
        body_weights: IBodyWeightRepository,
        users: IUserRepository,
    ) -> None:
        self._users = users
        self._body_weights = body_weights
        self._limits = limits
        self._log = log
        self._programs = programs
        self._exercises = exercises
        self._exercise_settings = exercise_settings
        self._preferences = preferences
        self._suggest_exercise = suggest_exercise
        self._finish = finish
        self._rest_rules = rest_rules
        self._plan = plan
        self._config = config

    async def _weigh_in_due(
        self, user_id: int, today: date, joined_on: date, enabled: bool, has_workouts: bool
    ) -> bool:
        # Not at once: the user first gets used to the app.
        if not enabled or not has_workouts or (today - joined_on).days < WEIGH_INTERVAL_DAYS:
            return False
        rows = await self._body_weights.list(user_id)
        return not rows or (today - rows[-1].weighed_on).days >= WEIGH_INTERVAL_DAYS

    async def execute(
        self,
        user_id: int,
        today: date,
        day_id: int | None,
        break_reason: BreakReason | None,
        now: datetime,
        minutes: int | None = None,
    ) -> Today:
        await self._finish.close_stale(user_id, now)
        workouts = await self._log.list_all(user_id)
        exercises = {e.id: e for e in await self._exercises.search(user_id, "", None, None)}
        settings = await self._preferences.get_settings(user_id)
        profile = await self._preferences.get_profile(user_id)
        coach = await self._preferences.get_coach(user_id)
        joined_on = await self._users.registered_on(user_id) or today
        secondary = HALF if coach.secondary_muscles else Decimal(0)
        limits = await self._limits.list_active(user_id)
        program = None
        for summary in await self._programs.list_summaries(user_id):
            if summary.is_active:
                program = await self._programs.get(summary.id, user_id)
        light_state = await self._preferences.get_light_week(user_id)
        light = is_light(light_state, today)
        if program is not None and light:
            program = lighten_program(program, self._config)
        done = [w for w in workouts if not w.is_active]
        day = missed = None
        rest_day = False
        due_day_name = None
        upcoming: dict[int, PlannedWorkoutEntity] = {}
        if program is not None:
            changes = await self._plan.list_all(user_id)
            planned = planned_workouts(program, changes, today, today + timedelta(days=13))
            for item in planned:
                upcoming.setdefault(item.day_id, item)
            rest_day = (
                program.schedule == Schedule.WEEKDAYS
                and bool(planned)
                and all(item.on != today for item in planned)
            )
            missed = missed_workout(program, changes, done, today)
            # The reason given when a workout was moved holds on its new date.
            break_reason = break_reason or next(
                (c.reason for c in changes if c.moved_to == today), None
            )
            due = next_day(program, workouts, today, changes)
            chosen = next((d for d in program.days if d.id == day_id), None) or due
            if due is not None and chosen is not None and due.id != chosen.id:
                due_day_name = due.name
            if chosen is not None:
                day = await self._day(
                    user_id,
                    program,
                    chosen,
                    done,
                    exercises,
                    settings,
                    today,
                    break_reason,
                    coach,
                    limits,
                    profile.experience,
                    profile.body_weight,
                    joined_on,
                    light,
                )
                day = replace(day, usual_minutes=profile.minutes)
                factor = personal_factor(
                    done, exercises, self._rest_seconds(settings), self._config
                )
                day = self._fit(day, minutes, factor)
                if missed:
                    # The missed workout has its own question.
                    day = replace(day, ask_break_reason=False)
        return Today(
            active=next((w for w in workouts if w.is_active), None),
            program=program,
            day=day,
            last_workout=done[-1].performed_on if done else None,
            volume=(
                weekly_volume(workouts, exercises, today, secondary)
                if settings.muscle_counter
                else None
            ),
            planned_volume=(
                planned_volume(program, exercises, profile.days_per_week, secondary)
                if program
                else {}
            ),
            exercise_names={k: e.name for k, e in exercises.items()},
            settings=settings,
            missed=missed,
            rest_day=rest_day,
            due_day_name=due_day_name,
            upcoming=upcoming,
            limit_questions=[limit for limit in limits if limit.ask_on <= today],
            # Only for someone who knew the app before.
            whats_new=bool(done) and not coach.seen_whats_new,
            tired_streak=tired_streak(done, today, self._config),
            weigh_in_due=await self._weigh_in_due(
                user_id, today, joined_on, coach.weigh_reminder, bool(done)
            ),
            light_week=light,
            light_until=monday(today) + timedelta(days=6) if light else None,
            light_from=(
                light_state.week
                if light_state.week is not None and light_state.week > today
                else None
            ),
            light_offer=worth_offering(done, light_state, profile.experience, today, self._config),
            done_today=next(
                (
                    w.id
                    for w in reversed(done)
                    if w.performed_on == today
                    and w.finished_at is not None
                    and any(e.sets for e in w.exercises)
                ),
                None,
            ),
        )

    def _rest_seconds(self, settings: UserSettingsEntity) -> Callable[[int | None, bool], int]:
        return lambda chosen, compound: self._rest_rules.working(chosen, compound, settings)

    def _fit(self, day: TodayDay, budget: int | None, factor: float) -> TodayDay:
        """Estimate the day and, with a budget, cut it to fit."""
        if budget is None:
            return replace(day, minutes=estimate_minutes(day.items, self._config, factor))
        plan = shorten(day.items, budget, self._config, factor)
        before = {item.key: item for item in day.items}
        cut = TodayCut(
            budget=budget,
            minutes=plan.minutes,
            fits=plan.fits,
            short_warmup=any(i.warmups < before[i.key].warmups for i in plan.items),
            rest={
                i.key: (before[i.key].rest_seconds, i.rest_seconds)
                for i in plan.items
                if i.rest_seconds < before[i.key].rest_seconds
            },
            sets={
                i.key: (before[i.key].sets, i.sets)
                for i in plan.items
                if i.sets < before[i.key].sets
            },
            removed=tuple(i.key for i in plan.removed),
            pairs=tuple(
                (a.key, b.key)
                for index, a in enumerate(plan.items)
                for b in plan.items[index + 1 :]
                if a.superset_group is not None
                and a.superset_group == b.superset_group
                and before[a.key].superset_group is None
            ),
        )
        full = estimate_minutes(day.items, self._config, factor)
        return replace(day, minutes=full, cut=cut)

    async def _day(
        self,
        user_id: int,
        program: ProgramEntity,
        day: DayEntity,
        workouts: list[WorkoutEntity],
        exercises: dict[int, ExerciseEntity],
        settings: UserSettingsEntity,
        today: date,
        break_reason: BreakReason | None,
        coach: CoachSettingsEntity,
        limits: list[LimitEntity],
        experience: Experience | None,
        body_weight: Decimal | None,
        joined_on: date,
        light: bool,
    ) -> TodayDay:
        rows = []
        # Only about being away: muscles can wait for weeks while the user keeps training.
        # A program tied to weekdays asks about the missed workout instead. The time before the
        # first visit is not asked about: it counts from the day the user came to the app.
        ask = (
            settings.breaks
            and program.schedule != Schedule.WEEKDAYS
            and (today - joined_on).days >= self._config.pause_days
            and long_pause(sorted({w.performed_on for w in workouts}), today, self._config)
        )
        past = personal_break(workouts, exercises, self._config)
        since = stage_start(training_days(workouts), self._config)
        items: list[DayItem] = []
        warmed: set[Muscle] = set()
        for position, named in enumerate(day.exercises):
            plan = named.plan
            exercise = exercises[plan.exercise_id]
            own = await self._exercise_settings.get(user_id, exercise.id)
            done = performances(workouts, exercise.id)
            loaded = muscle_days(workouts, exercises, exercise.primary_muscles)
            pain = pain_of(limits, exercise)
            own_step = own.step if own else None
            weight_type = EngineWeightType((own and own.weight_type) or exercise.weight_type)
            history = [map_performance_to_history(p) for p in reversed(done)]
            step = self._suggest_exercise.step_for(exercise, own_step, weight_type, history)
            suggestion = self._suggest_exercise.execute(
                user_id,
                exercise,
                own_step,
                history,
                loaded,
                today,
                target=Target(
                    plan.scheme,
                    plan.sets,
                    # No goal unless the program sets one: the usual 8-12 means nothing here.
                    plan.reps_low if goal_set(exercise, plan.custom) else 0,
                    plan.reps_high if goal_set(exercise, plan.custom) else 0,
                    plan.progression,
                ),
                break_reason=break_reason_for(break_reason or BreakReason.REST, limits, exercise),
                pain=pain is not None,
                pain_since=pain.started_on if pain else None,
                body=body_weight,
                unwell_days=unwell_days(workouts),
                weight_type=weight_type,
                addons=map_settings_to_addons(settings),
                personal_break=past,
                felt_easier_last=felt_easier_last(workouts, exercise.id),
                light_start=light_start(
                    exercise,
                    (own and own.weight_type) or exercise.weight_type,
                    coach,
                    experience,
                    self._config,
                ),
                range_kept=own.range_kept if own else False,
                even_targets=even_targets_on(coach, own),
                excused_days=excused_days(workouts, exercise.id, coach.readiness, self._config),
                light_week=light,
                light_floor=light_floor(exercise, weight_type, coach),
            )
            weight = suggestion.decision.weight
            best = max((s.values.weight for p in done for s in p.sets), default=None)
            body = body_of(weight_type, body_weight, self._config)
            progress = progress_of(done, today, self._config, body, since)
            weighted = exercise.record_type == RecordType.WEIGHTED
            stalled = (
                settings.plateau
                and weighted
                and pain is None
                and progress.status in (Status.DECLINE, Status.PLATEAU)
            )
            rows.append(
                TodayExercise(
                    exercise=exercise,
                    suggestion=suggestion,
                    record_close=(
                        pain is None
                        and weight is not None
                        and best is not None
                        and weight > best
                        and Flag.AFTER_BREAK not in suggestion.decision.flags
                    ),
                    stall=progress.status if stalled else None,
                    stall_since=progress.since if stalled else None,
                    pain=pain,
                    caution_note=note_for(exercise, coach.cautions, limits),
                )
            )
            chosen_rest = (own.rest_seconds if own else None) or plan.rest_seconds
            pause = self._rest_rules.working(chosen_rest, exercise.is_compound, settings)
            warmups: tuple[PlannedSet, ...] = ()
            # A light start is a warm-up of its own.
            second = plan.superset_group is not None and any(
                o.plan.superset_group == plan.superset_group for o in day.exercises[:position]
            )
            if (
                weighted
                and done
                and not second
                and plan.warmup != WarmupMode.NONE
                and not warmed & set(exercise.primary_muscles)
            ):
                warmups = warmup_sets(
                    weight,
                    step,
                    (),
                    replace(self._config, warmups=self._config.warmups[-1:])
                    if plan.warmup == WarmupMode.ONE
                    else self._config,
                    scheme=plan.scheme,
                )
            warmed |= warmed_by(exercise)
            cardio = exercise.record_type == RecordType.CARDIO
            items.append(
                DayItem(
                    position,
                    1 if cardio else plan.sets,
                    0 if cardio else pause,
                    len(warmups),
                    exercise.is_compound,
                    plan.priority,
                    tuple(exercise.primary_muscles),
                    tuple(exercise.secondary_muscles),
                    plan.superset_group,
                    # The goal in minutes when the program has one, else a usual run.
                    (plan.reps_low if plan.custom else self._config.cardio_seconds)
                    if cardio
                    else 0,
                )
            )
        return TodayDay(
            day=day,
            number=next(i for i, d in enumerate(program.days, 1) if d.id == day.id),
            total=len(program.days),
            minutes=0,  # estimated with the personal factor
            usual_minutes=None,
            cut=None,
            items=tuple(items),
            exercises=tuple(rows),
            ask_break_reason=ask,
            can_report=settings.breaks,
        )

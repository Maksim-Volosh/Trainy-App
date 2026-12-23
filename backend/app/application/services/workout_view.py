"""A workout with everything the screen shows: suggestions, rows to do, records."""

from dataclasses import dataclass, replace
from datetime import timedelta
from decimal import Decimal
from enum import StrEnum

from app.application.use_cases.suggest_exercise import ExerciseSuggestion, SuggestExercise
from app.domain.entities.exercise import (
    ExerciseEntity,
    ExerciseSettingsEntity,
    RecordType,
    WeightType,
)
from app.domain.entities.limit import LimitEntity
from app.domain.entities.preferences import (
    CoachSettingsEntity,
    Experience,
    UserSettingsEntity,
)
from app.domain.entities.workout import (
    HistoryEntry,
    SetType,
    WarmupMode,
    WorkoutEntity,
    WorkoutExerciseEntity,
)
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.exercise_settings_repository import IExerciseSettingsRepository
from app.domain.interfaces.limit_repository import ILimitRepository
from app.domain.interfaces.preferences_repository import IPreferencesRepository
from app.domain.services.areas import break_reason_for, note_for, pain_of
from app.domain.services.even_targets import even_targets_on
from app.domain.services.exercise_defaults import ExerciseDefaults
from app.domain.services.first_weight import helps_with_first_weight, light_start
from app.domain.services.journal import (
    excused_days,
    felt_easier_last,
    map_performance_to_history,
    map_performance_to_session,
    map_set_to_fact,
    muscle_days,
    performances,
    personal_break,
    records_by_set,
    unwell_days,
    usual,
)
from app.domain.services.last_set_rest import worth_suggesting
from app.domain.services.light_week import light_floor
from app.domain.services.supersets import partner_of
from app.domain.services.warmup_coverage import warmed_by
from app.engine.config import EngineConfig
from app.engine.plan import PlannedSet, lighter_weight, remaining_sets, warmup_sets
from app.engine.probe import probe
from app.engine.records import Record, RecordColor
from app.engine.sets import counted
from app.engine.suggest import (
    adjust_during_workout,
    ease_during_light_week,
    overachieved,
    with_taken_weight,
)
from app.engine.targets import during, verdict
from app.engine.types import (
    Addons,
    BreakReason,
    Choice,
    Code,
    ExerciseVerdict,
    PersonalBreak,
    Reason,
    Rule,
    Scheme,
    Session,
    SetFact,
    Suggestion,
    Target,
)
from app.engine.types import WeightType as EngineWeightType

# The main reasons that add weight by the suggestion itself.
_ADDS_WEIGHT = (Code.TOP_REACHED, Code.ALL_DONE, Code.TOO_EASY, Code.FAR_ABOVE)
# A new weight still being got used to, the second workout with it or later.
_ADAPTING = (Code.NEW_WEIGHT_AGAIN, Code.MISSED_GROWING)


@dataclass(frozen=True)
class SupersetView:
    position: int  # 1 or 2
    partner_id: int
    heavy_warning: bool


# The usual gap to the next workout with an exercise, to ask the engine about it.
_NEXT_WORKOUT_IN = timedelta(days=3)


class NextTimeCode(StrEnum):
    RAISE = "raise"
    LIMIT = "limit"  # every set at the limit: the weight is secured once
    BIG_STEP = "big_step"  # repetitions grow further before a heavy step
    PAIN = "pain"
    HOLD = "hold"


@dataclass(frozen=True)
class NextTime:
    """What the engine will advise after a workout with every set at the top."""

    code: NextTimeCode
    weight: Decimal  # the weight of the next workout
    top: int | None = None  # BIG_STEP: repetitions to reach first
    heavier: Decimal | None = None  # BIG_STEP: the weight after them


def _topped(done: tuple[SetFact, ...], target: Target) -> Decimal | None:
    """The weight when every planned set of a straight scheme reached the top at it."""
    sets = counted(done)
    if target.scheme != Scheme.STRAIGHT or len(sets) < target.sets:
        return None
    top = max(s.weight for s in sets)
    reached = [s for s in sets if s.weight == top and s.reps >= target.reps_high]
    return top if len(reached) >= target.sets else None


def next_time(made: Suggestion, done_weight: Decimal, pain: bool) -> NextTime | None:
    if made.weight is None:
        return None
    if made.weight > done_weight:
        return NextTime(NextTimeCode.RAISE, made.weight)
    if pain:
        return NextTime(NextTimeCode.PAIN, made.weight)
    if Code.LIMIT_REACHED in (made.main, made.limit):
        return NextTime(NextTimeCode.LIMIT, made.weight)
    if made.main == Code.MORE_REPS and made.options:
        return NextTime(NextTimeCode.BIG_STEP, made.weight, made.reps_high, made.options[0].weight)
    return NextTime(NextTimeCode.HOLD, made.weight)


@dataclass(frozen=True)
class ExerciseView:
    item: WorkoutExerciseEntity
    exercise: ExerciseEntity
    note: str | None  # the pinned note of the user
    step: Decimal
    rest_seconds: int
    suggestion: ExerciseSuggestion | None  # None for imported workouts
    recent: tuple[HistoryEntry, ...]  # the latest eight workouts with the exercise, newest first
    planned: tuple[PlannedSet, ...]
    adjustment: Reason | None
    records: dict[int, Record]  # by set ID
    replaced_name: str | None
    weight_type: WeightType
    pain: LimitEntity | None
    caution_note: str | None
    lighter_weight: Decimal | None  # what "make it easier" would take
    tired_weight: Decimal | None  # the same for "no energy": less is taken
    probing: bool  # a new exercise: the working weight is being looked for
    how_to: tuple[str, ...]  # technique, shown to a beginner
    how_to_open: bool
    superset: SupersetView | None = None
    offer_last_set_rest: bool = False  # suggest more rest before the last set
    next_time: NextTime | None = None  # only when every set reached the top
    verdict: ExerciseVerdict | None = None


@dataclass(frozen=True)
class WorkoutView:
    workout: WorkoutEntity
    exercises: tuple[ExerciseView, ...]
    easier_than_usual: bool  # worth asking the user about
    removed: tuple[ExerciseEntity, ...]  # left out for lack of time


def map_settings_to_addons(settings: UserSettingsEntity) -> Addons:
    return Addons(reserve=settings.reserve, breaks=settings.breaks, adjust=settings.adjust)


class RestRules:
    """How long to rest: the exercise's own choice, then the user's, then the app's."""

    def __init__(self, defaults: ExerciseDefaults, warmup_seconds: int) -> None:
        self._defaults = defaults
        self._warmup = warmup_seconds

    def working(self, chosen: int | None, is_compound: bool, settings: UserSettingsEntity) -> int:
        if chosen is not None:
            return chosen
        own = settings.rest_compound_seconds if is_compound else settings.rest_isolation_seconds
        return self._defaults.rest_seconds(is_compound) if own is None else own

    def warmup(self, settings: UserSettingsEntity) -> int:
        own = settings.rest_warmup_seconds
        return self._warmup if own is None else own


class WorkoutViewBuilder:
    def __init__(
        self,
        exercises: IExerciseRepository,
        exercise_settings: IExerciseSettingsRepository,
        preferences: IPreferencesRepository,
        suggest_exercise: SuggestExercise,
        rest_rules: RestRules,
        config: EngineConfig,
        limits: ILimitRepository,
    ) -> None:
        self._limits = limits
        self._exercises = exercises
        self._exercise_settings = exercise_settings
        self._preferences = preferences
        self._suggest_exercise = suggest_exercise
        self._rest_rules = rest_rules
        self._config = config

    def _rest_before_latest(self, item: WorkoutExerciseEntity) -> tuple[SetFact | None, int | None]:
        """The first working set and the seconds rested before the latest one."""
        working = [s for s in item.sets if s.values.type in (SetType.WORK, SetType.FAILURE)]
        if len(working) < 2:
            return None, None
        latest = working[-1]
        previous = item.sets[item.sets.index(latest) - 1]
        if latest.done_at is None or previous.done_at is None:
            return None, None
        between = int((latest.done_at - previous.done_at).total_seconds())
        return map_set_to_fact(working[0]), max(0, between - self._config.set_seconds)

    async def build(
        self, user_id: int, workout: WorkoutEntity, all_workouts: list[WorkoutEntity]
    ) -> WorkoutView:
        """all_workouts is oldest first and includes the workout itself."""
        exercises = {e.id: e for e in await self._exercises.search(user_id, "", None, None)}
        settings = await self._preferences.get_settings(user_id)
        index = next(i for i, w in enumerate(all_workouts) if w.id == workout.id)
        before = all_workouts[:index]
        past = personal_break(before, exercises, self._config)
        coach = await self._preferences.get_coach(user_id)
        profile = await self._preferences.get_profile(user_id)
        experience = profile.experience
        # "So-so" or worse on the scale of five.
        readiness_low = coach.readiness and workout.feeling in (1, 2)
        config = self._config
        if workout.trim and workout.trim.short_warmup:
            # The set closest to the working weight is the one that stays.
            config = replace(config, warmups=config.warmups[-1:])
        limits = await self._limits.list_active(user_id)
        views = []
        easier = False
        for position, item in enumerate(workout.exercises):
            exercise = exercises[item.exercise_id]
            own = await self._exercise_settings.get(user_id, exercise.id)
            # The first exercise on a muscle warms it up; later ones find it warm.
            earlier = workout.exercises[:position]
            warm = any(
                warmed_by(exercises[o.exercise_id]) & set(exercise.primary_muscles) for o in earlier
            )
            # The owner's own choice for this exercise of the program.
            mode = item.plan.warmup if item.plan else None
            warm = warm or mode == WarmupMode.NONE
            item_config = (
                replace(config, warmups=config.warmups[-1:]) if mode == WarmupMode.ONE else config
            )
            partner = partner_of(workout.exercises, item)
            superset = None
            if partner is not None:
                other = exercises[partner.exercise_id]
                second = partner in earlier
                superset = SupersetView(
                    position=2 if second else 1,
                    partner_id=partner.id,
                    heavy_warning=(
                        exercise.is_compound
                        and other.is_compound
                        and bool(set(exercise.primary_muscles) & set(other.primary_muscles))
                    ),
                )
                # Warm-ups come only before the pair starts.
                warm = warm or second
            view = await self._view(
                user_id,
                workout,
                item,
                exercise,
                own,
                settings,
                before,
                exercises,
                warm,
                past,
                readiness_low,
                item_config,
                coach,
                limits,
                experience,
                profile.body_weight,
            )
            # What was left of a replaced exercise is done by its replacement now.
            if any(o.replaced_exercise_id == item.exercise_id for o in workout.exercises):
                view = replace(view, planned=(), adjustment=None)
            views.append(replace(view, superset=superset))
            if view.suggestion is not None and view.pain is None and not workout.light_week:
                done = tuple(map_set_to_fact(s) for s in item.sets)
                easier = easier or overachieved(
                    view.suggestion.decision, done, self._config.overachieve_reserve
                )
        present = {item.exercise_id for item in workout.exercises}
        removed = tuple(
            exercises[r.exercise_id]
            for r in (workout.trim.removed if workout.trim else ())
            if r.exercise_id not in present and r.exercise_id in exercises
        )
        return WorkoutView(workout, tuple(views), easier, removed)

    async def _view(
        self,
        user_id: int,
        workout: WorkoutEntity,
        item: WorkoutExerciseEntity,
        exercise: ExerciseEntity,
        own: ExerciseSettingsEntity | None,
        settings: UserSettingsEntity,
        before: list[WorkoutEntity],
        exercises: dict[int, ExerciseEntity],
        warm: bool,
        past: PersonalBreak | None,
        readiness_low: bool,
        warmup_config: EngineConfig,
        coach: CoachSettingsEntity,
        limits: list[LimitEntity],
        experience: Experience | None,
        body_weight: Decimal | None,
    ) -> ExerciseView:
        pain = pain_of(limits, exercise)
        weight_type = (own and own.weight_type) or exercise.weight_type
        lighter = None
        tired = None
        done_before = performances(before, exercise.id)
        history = [map_performance_to_history(p) for p in reversed(done_before)]
        own_step = own.step if own else None
        step = self._suggest_exercise.step_for(
            exercise, own_step, EngineWeightType(weight_type), history
        )
        loaded = muscle_days(before, exercises, exercise.primary_muscles)
        full_before = usual(done_before)
        previous = full_before[-1] if full_before else None
        weighted = exercise.record_type == RecordType.WEIGHTED
        # Time and cardio are only written down: no cups, no advice.
        records = (
            records_by_set(performances([*before, workout], exercise.id), self._config)
            if weighted
            else {}
        )
        ids = {s.id for s in item.sets}
        suggestion, adjustment = None, None
        planned: tuple[PlannedSet, ...] = ()
        probing = False
        offered = False
        following: NextTime | None = None
        judged: ExerciseVerdict | None = None
        if item.plan is not None and weighted:
            plan = item.plan
            target = Target(plan.scheme, plan.sets, plan.reps_low, plan.reps_high, plan.progression)
            suggestion = self._suggest_exercise.execute(
                user_id,
                exercise,
                own_step,
                history,
                loaded,
                workout.performed_on,
                target=target,
                break_reason=break_reason_for(
                    workout.break_reason or BreakReason.REST, limits, exercise
                ),
                pain=pain is not None,
                pain_since=pain.started_on if pain else None,
                body=body_weight,
                addons=map_settings_to_addons(settings),
                personal_break=past,
                felt_easier_last=felt_easier_last(before, exercise.id),
                readiness_low=readiness_low,
                unwell_days=unwell_days(before),
                weight_type=EngineWeightType(weight_type),
                light_start=light_start(exercise, weight_type, coach, experience, self._config),
                range_kept=own.range_kept if own else False,
                even_targets=even_targets_on(coach, own),
                excused_days=excused_days(before, exercise.id, coach.readiness, self._config),
                light_week=workout.light_week,
                light_floor=light_floor(exercise, weight_type, coach),
            )
            done = tuple(map_set_to_fact(s) for s in item.sets)
            decision = with_taken_weight(suggestion.decision, done)
            # The suggestion itself added weight: the new one gets time to be got used to.
            before_weight = suggestion.previous_weight
            added = suggestion.decision
            new_weight_from = (
                before_weight
                if added.main in _ADDS_WEIGHT
                and added.weight is not None
                and before_weight is not None
                and added.weight > before_weight
                else None
            )
            # The second workout with it: the former weight comes with the reason.
            adapting = next((r for r in added.reasons if r.code in _ADAPTING), None)
            if adapting is not None and added.main == adapting.code:
                new_weight_from = Decimal(adapting.params["former"])
            if decision.weight != added.weight:
                # The weight offered to a stuck user is as new as one the reps have earned.
                stuck = any(
                    o.choice == Choice.STUCK and o.weight == decision.weight for o in added.options
                )
                new_weight_from = added.weight if stuck else None
            suggestion = replace(suggestion, decision=decision)
            done_counted = counted(done)
            topped = _topped(done, target)
            even = decision.targets
            full = (
                even is not None
                # Who keeps doing fewer sets hears about them once the workout is over.
                and sum(1 for s in done_counted if s.weight == decision.weight)
                >= (target.sets if workout.is_active else even.short_sets or target.sets)
            )
            # A light week leads nowhere on purpose: the weight before it comes back.
            if (topped is not None or full) and not workout.light_week:
                after = [*before, workout]
                later = self._suggest_exercise.execute(
                    user_id,
                    exercise,
                    own_step,
                    [
                        map_performance_to_history(p)
                        for p in reversed(performances(after, exercise.id))
                    ],
                    muscle_days(after, exercises, exercise.primary_muscles),
                    workout.performed_on + _NEXT_WORKOUT_IN,
                    target=target,
                    break_reason=break_reason_for(BreakReason.REST, limits, exercise),
                    pain=pain is not None,
                    pain_since=pain.started_on if pain else None,
                    body=body_weight,
                    addons=map_settings_to_addons(settings),
                    personal_break=past,
                    felt_easier_last=felt_easier_last(after, exercise.id),
                    unwell_days=unwell_days(after),
                    weight_type=EngineWeightType(weight_type),
                    range_kept=own.range_kept if own else False,
                    even_targets=even_targets_on(coach, own),
                    excused_days=excused_days(after, exercise.id, coach.readiness, self._config),
                )
                if topped is not None:
                    following = next_time(later.decision, topped, pain is not None)
                if even is not None and decision.weight is not None:
                    judged = verdict(
                        done,
                        even,
                        decision.weight,
                        target.reps_low,
                        target.reps_high,
                        later.decision,
                        self._config,
                        new_weight=new_weight_from is not None or decision.main == Code.TOOK_WEIGHT,
                        first_time_with_it=adapting is None
                        and (new_weight_from is not None or decision.main == Code.TOOK_WEIGHT),
                        pain=pain is not None,
                    )
            offered = not workout.light_week and worth_suggesting(
                coach,
                own,
                plan.sets,
                len(done_counted),
                Session(workout.performed_on, done),
                tuple(map_performance_to_session(p) for p in full_before),
                plan.scheme,
                plan.reps_low,
                plan.reps_high,
            )
            # Nothing about pain may push towards more, or towards going on.
            if settings.adjust and done_counted and pain is None:
                last = done_counted[-1]
                # The light sets of a pyramid say nothing about the heavy one.
                heavy = decision.weight is None or last.weight >= decision.weight
                if plan.scheme == Scheme.STRAIGHT or heavy:
                    first, rested = self._rest_before_latest(item)
                    latest = [s for s in item.sets if map_set_to_fact(s) in done_counted][-1]
                    cup = records.get(latest.id)
                    adjustment = adjust_during_workout(
                        last,
                        target,
                        step,
                        self._config,
                        weight_type=EngineWeightType(weight_type),
                        first=first,
                        rested=rested,
                        last_set=len(done_counted) >= target.sets,
                        record=cup is not None and cup.color != RecordColor.FORM,
                        planned_weight=decision.weight,
                        new_weight_from=new_weight_from,
                        body_weight=body_weight,
                    )
                    # A lighter weight than the advised one is no reason to offer the advised
                    # weight again as a new step, and with fewer repetitions at that.
                    if (
                        adjustment is not None
                        and adjustment.code == Code.OFFER_MORE
                        and decision.weight is not None
                        and adjustment.weight is not None
                        and adjustment.weight <= decision.weight
                    ):
                        kept = {
                            "done_weight": str(last.weight),
                            "done_reps": str(last.reps),
                            "goal_reps": str(decision.reps_high),
                        }
                        if last.reps_in_reserve:
                            kept["reserve"] = str(last.reps_in_reserve)
                        adjustment = Reason(Rule.ADJUST, Code.GOAL_KEPT, decision.weight, kept)
                    if even is not None:
                        known = any(
                            counted(tuple(map_set_to_fact(s) for s in p.sets)) for p in done_before
                        )
                        adjustment = during(
                            adjustment,
                            last,
                            len(done_counted) - 1,
                            even,
                            decision.weight,
                            known,
                            self._config,
                        )
                    if workout.light_week:
                        adjustment = ease_during_light_week(last, adjustment)
            search = None
            new = not any(counted(tuple(map_set_to_fact(s) for s in p.sets)) for p in done_before)
            if new and pain is None and helps_with_first_weight(coach, experience):
                search = probe(done, target, step, exercise.is_compound, self._config)
                probing = search.active
                if search.reason is not None:
                    adjustment = search.reason
                elif probing and adjustment and adjustment.code != Code.TOO_HEAVY:
                    adjustment = None
            base = done_counted[-1].weight if done_counted else decision.weight
            if base is not None:
                lighter = lighter_weight(base, step, EngineWeightType(weight_type), self._config)
                tired = lighter_weight(
                    base,
                    step,
                    EngineWeightType(weight_type),
                    self._config,
                    self._config.tired_lighter,
                )
            session = map_performance_to_session(previous) if previous else None
            planned = remaining_sets(decision, session, done, adjustment)
            if search is not None and search.planned is not None:
                planned = search.planned
            elif probing and adjustment is not None and adjustment.code == Code.TOO_HEAVY:
                planned = (PlannedSet(adjustment.weight, target.reps_low),) * target.sets
            # The light sets of the search are the warm-up already.
            if not warm and planned and search is None:
                warmups = warmup_sets(
                    decision.weight, step, done, warmup_config, scheme=plan.scheme
                )
                planned = (*warmups, *planned)
        return ExerciseView(
            item=item,
            exercise=exercise,
            note=own.note if own else None,
            step=step,
            rest_seconds=self._rest_rules.working(
                item.plan.rest_seconds if item.plan else None, exercise.is_compound, settings
            ),
            suggestion=suggestion,
            recent=tuple(map_performance_to_history(p) for p in reversed(done_before[-8:])),
            planned=planned,
            adjustment=adjustment,
            verdict=judged,
            records={k: v for k, v in records.items() if k in ids},
            replaced_name=(
                exercises[item.replaced_exercise_id].name
                if item.replaced_exercise_id in exercises
                else None
            ),
            weight_type=weight_type,
            pain=pain,
            caution_note=note_for(exercise, coach.cautions, limits),
            lighter_weight=lighter,
            tired_weight=tired,
            probing=probing,
            how_to=exercise.technique if experience == Experience.BEGINNER else (),
            # Open for the first two workouts with the exercise.
            how_to_open=len(done_before) < 2,
            offer_last_set_rest=offered,
            next_time=following,
        )

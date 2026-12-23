from datetime import date, datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.api.schemas.exercise import (
    HistoryData,
    ReasonData,
    SuggestionData,
    map_history_to_data,
    map_reason_to_data,
    map_suggestion_to_data,
)
from app.api.schemas.limit import CautionNote, PainData, map_to_pain
from app.api.schemas.record import RecordData, map_record
from app.application.services.workout_view import ExerciseView, NextTimeCode, WorkoutView
from app.domain.entities.exercise import Equipment, ExerciseEntity, RecordType, WeightType
from app.domain.entities.workout import (
    FeltEasier,
    Hardship,
    LoggedSetEntity,
    ReplaceReason,
    SetType,
    SetValues,
    WarmupMode,
    WorkoutDetails,
    WorkoutSource,
)
from app.domain.services.spotter import needs_spotter
from app.engine.progress import Status
from app.engine.records import Record
from app.engine.types import BreakReason, Scheme, VerdictCode

Comment = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]


class StartWorkoutRequest(BaseModel):
    day_id: int | None = None  # None starts an empty workout
    today: date
    break_reason: BreakReason | None = None
    minutes: Annotated[int, Field(ge=10, le=300)] | None = None  # the time there is


class SetValuesData(BaseModel):
    type: SetType
    weight: Annotated[float, Field(ge=-1000, le=2000)]
    # Seconds for a time or cardio exercise, so the limit is a day.
    reps: Annotated[int, Field(ge=0, le=86400)]
    reps_in_reserve: Annotated[int, Field(ge=0, le=10)] | None = None
    note: Comment | None = None
    distance_km: Annotated[float, Field(ge=0, le=1000)] | None = None
    timed: bool = False


class NewSetRequest(SetValuesData):
    client_key: Annotated[str, StringConstraints(min_length=8, max_length=40)]
    rest: bool = True  # False when the next set is a drop set


class WorkoutDetailsRequest(BaseModel):
    feeling: Annotated[int, Field(ge=1, le=5)] | None
    felt_easier: FeltEasier | None
    note: Comment | None
    break_reason: BreakReason | None


class RestoreExerciseRequest(BaseModel):
    exercise_id: int


class SupersetRequest(BaseModel):
    superset_with_next: bool  # False splits the pair


class ReasonRequest(BaseModel):
    reason: Hardship


class HardshipRequest(BaseModel):
    reason: Hardship
    sets: int | None = Field(default=None, ge=1, le=20)  # the new number of working sets


class WarmupRequest(BaseModel):
    mode: WarmupMode | None  # None: the full warm-up


class AddExerciseRequest(BaseModel):
    exercise_id: int


class ReplaceExerciseRequest(BaseModel):
    exercise_id: int
    reason: ReplaceReason


class OrderRequest(BaseModel):
    ids: Annotated[list[int], Field(max_length=100)]


class RestAdjustRequest(BaseModel):
    delta: Annotated[int, Field(ge=-300, le=300)]


class LoggedSetData(BaseModel):
    id: int
    client_key: str | None
    type: SetType
    weight: float
    reps: int
    reps_in_reserve: int | None
    note: str | None
    distance_km: float | None
    timed: bool = False
    record: RecordData | None


class PlanData(BaseModel):
    scheme: Scheme
    sets: int
    reps_low: int
    reps_high: int
    warmup: WarmupMode | None = None


class PlannedSetData(BaseModel):
    weight: float | None
    reps: int
    type: SetType
    open_to: int | None  # the last set is open: as many as can be done, up to this


class RestData(BaseModel):
    ends_at: datetime
    seconds: int
    workout_exercise_id: int


class SupersetData(BaseModel):
    position: int  # 1 or 2
    partner_id: int  # the workout exercise done in turns with this one
    heavy_warning: bool  # both are compound lifts for one muscle


class NextTimeData(BaseModel):
    code: NextTimeCode
    weight: float
    top: int | None
    heavier: float | None


class VerdictData(BaseModel):
    code: VerdictCode
    params: dict[str, str]


class WorkoutExerciseData(BaseModel):
    id: int
    exercise_id: int
    name: str
    image: str | None
    weight_type: WeightType
    record_type: RecordType
    has_distance: bool
    equipment: Equipment
    needs_spotter: bool  # a set to the limit is not for doing alone
    step: float
    rest_seconds: int
    note: str | None
    replaced_name: str | None
    replace_reason: ReplaceReason | None
    plan: PlanData | None
    suggestion: SuggestionData | None
    recent: list[HistoryData]
    sets: list[LoggedSetData]
    planned: list[PlannedSetData]
    adjustment: ReasonData | None
    verdict: VerdictData | None  # the last word once every set is done, with even targets
    pain: PainData | None
    pain_today: bool  # marked in this very workout
    caution_note: CautionNote | None
    lighter_weight: float | None
    tired_weight: float | None  # a tenth less, for "no energy"
    hardship: Hardship | None
    probing: bool
    how_to: list[str]
    how_to_open: bool
    superset: SupersetData | None
    offer_last_set_rest: bool
    next_time: NextTimeData | None


def _removed_reason(view: WorkoutView, exercise_id: int) -> Hardship | None:
    trim = view.workout.trim
    found = next((r for r in (trim.removed if trim else ()) if r.exercise_id == exercise_id), None)
    return None if found is None else found.reason


class RemovedExerciseData(BaseModel):
    exercise_id: int
    name: str
    reason: Hardship | None  # None: no reason named, or left out for the time budget


class ProgressChangeResponse(BaseModel):
    exercise_id: int
    name: str
    before: Status
    after: Status
    steady: bool  # worse by the best set, but the repetitions went up or held


class WorkoutResponse(BaseModel):
    id: int
    performed_on: date
    source: WorkoutSource
    started_at: datetime | None
    finished_at: datetime | None
    day_name: str | None
    feeling: int | None
    felt_easier: FeltEasier | None
    note: str | None
    break_reason: BreakReason | None
    server_time: datetime  # the rest timer counts from the server's clock
    rest: RestData | None
    easier_than_usual: bool
    light_week: bool
    shortened: bool  # something was cut to fit the time
    removed: list[RemovedExerciseData]
    exercises: list[WorkoutExerciseData]


class ReplacementData(BaseModel):
    id: int
    name: str
    is_done: bool
    image: str | None
    slug: str | None = None


def map_data_to_values(data: SetValuesData) -> SetValues:
    return SetValues(
        type=data.type,
        weight=Decimal(str(data.weight)).quantize(Decimal("0.01")),
        reps=data.reps,
        reps_in_reserve=data.reps_in_reserve,
        note=data.note or None,
        timed=data.timed,
        distance_km=(
            None
            if data.distance_km is None
            else Decimal(str(data.distance_km)).quantize(Decimal("0.01"))
        ),
    )


def map_data_to_details(data: WorkoutDetailsRequest) -> WorkoutDetails:
    return WorkoutDetails(data.feeling, data.felt_easier, data.note or None, data.break_reason)


def _map_set(item: LoggedSetEntity, record: Record | None) -> LoggedSetData:
    values = item.values
    return LoggedSetData(
        id=item.id,
        client_key=item.client_key,
        type=values.type,
        weight=float(values.weight),
        reps=values.reps,
        reps_in_reserve=values.reps_in_reserve,
        note=values.note,
        distance_km=None if values.distance_km is None else float(values.distance_km),
        timed=values.timed,
        record=map_record(record),
    )


def _map_exercise(view: ExerciseView, image_base_url: str) -> WorkoutExerciseData:
    item, exercise = view.item, view.exercise
    plan = item.plan
    return WorkoutExerciseData(
        id=item.id,
        exercise_id=exercise.id,
        name=exercise.name,
        image=image_base_url + exercise.images[0] if exercise.images else None,
        weight_type=view.weight_type,
        record_type=view.exercise.record_type,
        has_distance=view.exercise.has_distance,
        equipment=exercise.equipment,
        needs_spotter=needs_spotter(exercise),
        step=float(view.step),
        rest_seconds=view.rest_seconds,
        note=view.note,
        replaced_name=view.replaced_name,
        replace_reason=item.replace_reason,
        plan=None
        if plan is None
        else PlanData(
            scheme=plan.scheme,
            sets=plan.sets,
            reps_low=plan.reps_low,
            reps_high=plan.reps_high,
            warmup=plan.warmup,
        ),
        suggestion=None if view.suggestion is None else map_suggestion_to_data(view.suggestion),
        recent=[map_history_to_data(entry) for entry in view.recent],
        sets=[_map_set(s, view.records.get(s.id)) for s in item.sets],
        planned=[
            PlannedSetData(
                weight=None if p.weight is None else float(p.weight),
                reps=p.reps,
                type=SetType(p.kind),
                open_to=p.open_to,
            )
            for p in view.planned
        ],
        adjustment=None if view.adjustment is None else map_reason_to_data(view.adjustment),
        verdict=None
        if view.verdict is None
        else VerdictData(code=view.verdict.code, params=view.verdict.params),
        pain=map_to_pain(view.pain),
        pain_today=item.pain_area is not None,
        caution_note=view.caution_note,
        lighter_weight=None if view.lighter_weight is None else float(view.lighter_weight),
        tired_weight=None if view.tired_weight is None else float(view.tired_weight),
        hardship=item.hardship,
        probing=view.probing,
        how_to=list(view.how_to),
        how_to_open=view.how_to_open,
        offer_last_set_rest=view.offer_last_set_rest,
        next_time=(
            None
            if view.next_time is None
            else NextTimeData.model_validate(view.next_time, from_attributes=True)
        ),
        superset=None
        if view.superset is None
        else SupersetData(
            position=view.superset.position,
            partner_id=view.superset.partner_id,
            heavy_warning=view.superset.heavy_warning,
        ),
    )


def map_view_to_response(view: WorkoutView, image_base_url: str, now: datetime) -> WorkoutResponse:
    workout = view.workout
    rest = workout.rest
    return WorkoutResponse(
        id=workout.id,
        performed_on=workout.performed_on,
        source=workout.source,
        started_at=workout.started_at,
        finished_at=workout.finished_at,
        day_name=workout.day_name,
        feeling=workout.feeling,
        felt_easier=workout.felt_easier,
        note=workout.note,
        break_reason=workout.break_reason,
        server_time=now,
        rest=None
        if rest is None
        else RestData(
            ends_at=rest.ends_at,
            seconds=rest.seconds,
            workout_exercise_id=rest.workout_exercise_id,
        ),
        easier_than_usual=view.easier_than_usual,
        light_week=workout.light_week,
        shortened=workout.trim is not None,
        removed=[
            RemovedExerciseData(exercise_id=e.id, name=e.name, reason=_removed_reason(view, e.id))
            for e in view.removed
        ],
        exercises=[_map_exercise(e, image_base_url) for e in view.exercises],
    )


def map_to_replacement(
    exercise: ExerciseEntity, is_done: bool, image_base_url: str
) -> ReplacementData:
    return ReplacementData(
        id=exercise.id,
        name=exercise.name,
        is_done=is_done,
        image=image_base_url + exercise.images[0] if exercise.images else None,
        slug=exercise.slug,
    )

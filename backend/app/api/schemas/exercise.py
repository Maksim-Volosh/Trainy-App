from dataclasses import asdict
from datetime import date
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.api.schemas.record import RecordData, map_record
from app.application.use_cases.get_exercise import Best, ExerciseCard
from app.application.use_cases.suggest_exercise import ExerciseSuggestion
from app.domain.entities.exercise import (
    Equipment,
    ExerciseEntity,
    ExerciseSettingsEntity,
    MovementType,
    Muscle,
    NewExerciseEntity,
    RecordType,
    WeightType,
)
from app.domain.entities.workout import HistoryEntry, SetEntity, SetType
from app.domain.services.exercise_defaults import ExerciseDefaults
from app.domain.services.exercise_graph import GraphPoint
from app.engine.progress import Status
from app.engine.records import Record
from app.engine.types import Choice, Code, Flag, Reason, Rule, Scheme, TargetMode

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Note = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]


class ExerciseSummaryResponse(BaseModel):
    id: int
    name: str
    primary_muscles: list[Muscle]
    equipment: Equipment
    is_custom: bool
    is_done: bool
    is_compound: bool
    image: str | None
    slug: str | None = None
    record_type: RecordType = RecordType.WEIGHTED
    has_distance: bool = False


class PlannedSetsRequest(BaseModel):
    sets: Annotated[int, Field(ge=1, le=10)]
    # A fixed number of reps, the weight growing every time (5 x 5); null keeps the reps.
    reps: Annotated[int, Field(ge=1, le=30)] | None = None


class ExerciseSettingsData(BaseModel):
    """Overrides of the exercise defaults; null keeps the default."""

    step: Annotated[float, Field(gt=0, le=50, multiple_of=0.25)] | None
    rest_seconds: Annotated[int, Field(ge=0, le=900)] | None
    weight_type: WeightType | None
    note: Note | None
    last_set_rest: bool | None = None  # null follows the profile
    even_targets: bool | None = None  # null follows the user; sent as null, it is not changed


class ExerciseDefaultsData(BaseModel):
    step: float
    rest_seconds: int
    weight_type: WeightType


class SetData(BaseModel):
    type: SetType
    weight: float
    reps: int
    reps_in_reserve: int | None
    note: str | None
    distance_km: float | None = None
    timed: bool = False
    record: RecordData | None = None


class HistoryData(BaseModel):
    workout_id: int | None
    performed_on: date
    sets: list[SetData]
    light_week: bool


class LeadInData(BaseModel):
    weight: float
    reps: int


class ReasonData(BaseModel):
    rule: Rule
    code: Code
    weight: float | None
    params: dict[str, str]


class OptionData(BaseModel):
    choice: Choice
    weight: float
    reps_high: int | None


class TargetsData(BaseModel):
    """The repetitions asked of every set; only with even targets on."""

    mode: TargetMode
    reps: list[int]
    ceiling: int
    goal: int | None
    best: int | None
    basis: list[date]
    lowered: bool
    filled: bool
    open_last: bool
    stale: int
    stalled: int
    near_top: bool


class SuggestionData(BaseModel):
    weight: float | None  # null when there is no history yet
    previous_weight: float | None
    next_weight: float | None
    reps_low: int
    reps_high: int
    sets: int
    scheme: Scheme
    lead_ins: list[LeadInData]
    reasons: list[ReasonData]
    flags: list[Flag]
    options: list[OptionData]
    main: Code  # the code whose text explains the weight
    would_be: float | None  # what progression gave before a limit
    limit: Code | None
    targets: TargetsData | None


class BestData(BaseModel):
    weight: float
    reps: int
    performed_on: date
    estimate: float | None


class ExerciseResponse(BaseModel):
    id: int
    name: str
    name_en: str | None
    primary_muscles: list[Muscle]
    secondary_muscles: list[Muscle]
    equipment: Equipment
    movement_type: MovementType
    is_compound: bool
    is_custom: bool
    record_type: RecordType
    has_distance: bool
    images: list[str]
    technique: list[str]
    technique_mistakes: list[str]
    technique_tips: list[str]
    slug: str | None
    defaults: ExerciseDefaultsData
    settings: ExerciseSettingsData
    history: list[HistoryData]
    suggestion: SuggestionData
    status: Status
    status_since: date | None
    status_history: list[HistoryData]  # the workouts the status was judged by
    working_weight: float | None
    best_weight: BestData | None
    best_estimate: BestData | None


class ExerciseRequest(BaseModel):
    name: Name
    primary_muscles: Annotated[list[Muscle], Field(min_length=1)]
    secondary_muscles: list[Muscle]
    equipment: Equipment
    movement_type: MovementType
    is_compound: bool
    weight_type: WeightType
    record_type: RecordType = RecordType.WEIGHTED
    has_distance: bool = False


class ExerciseCreatedResponse(BaseModel):
    id: int


def _image_url(image: str, base_url: str) -> str:
    # Own pictures are kept here and have a full path of the app; library ones are on the CDN.
    return image if image.startswith("/") else base_url + image


def map_exercise_to_summary(
    exercise: ExerciseEntity, is_done: bool, image_base_url: str
) -> ExerciseSummaryResponse:
    return ExerciseSummaryResponse(
        id=exercise.id,
        name=exercise.name,
        primary_muscles=list(exercise.primary_muscles),
        equipment=exercise.equipment,
        is_custom=exercise.owner_id is not None,
        is_done=is_done,
        is_compound=exercise.is_compound,
        image=_image_url(exercise.images[0], image_base_url) if exercise.images else None,
        slug=exercise.slug,
        record_type=exercise.record_type,
        has_distance=exercise.has_distance,
    )


def _with_records(data: HistoryData, marks: list[Record | None]) -> HistoryData:
    for item, mark in zip(data.sets, marks, strict=True):
        item.record = map_record(mark)
    return data


def _map_best(best: Best | None) -> BestData | None:
    if best is None:
        return None
    return BestData(
        weight=float(best.weight),
        reps=best.reps,
        performed_on=best.performed_on,
        estimate=None if best.estimate is None else round(float(best.estimate), 1),
    )


def map_card_to_response(
    card: ExerciseCard, defaults: ExerciseDefaults, image_base_url: str
) -> ExerciseResponse:
    exercise, settings, history = card.exercise, card.settings, card.history
    overrides = settings or ExerciseSettingsEntity(None, None, None, None, None, range_kept=False)
    return ExerciseResponse(
        id=exercise.id,
        name=exercise.name,
        name_en=exercise.name_en,
        primary_muscles=list(exercise.primary_muscles),
        secondary_muscles=list(exercise.secondary_muscles),
        equipment=exercise.equipment,
        movement_type=exercise.movement_type,
        is_compound=exercise.is_compound,
        is_custom=exercise.owner_id is not None,
        record_type=exercise.record_type,
        has_distance=exercise.has_distance,
        images=[_image_url(image, image_base_url) for image in exercise.images],
        technique=list(exercise.technique),
        technique_mistakes=list(exercise.technique_mistakes),
        technique_tips=list(exercise.technique_tips),
        slug=exercise.slug,
        defaults=ExerciseDefaultsData(
            step=float(exercise.step),
            rest_seconds=defaults.rest_seconds(exercise.is_compound),
            weight_type=exercise.weight_type,
        ),
        settings=ExerciseSettingsData(
            step=None if overrides.step is None else float(overrides.step),
            rest_seconds=overrides.rest_seconds,
            weight_type=overrides.weight_type,
            note=overrides.note,
            last_set_rest=overrides.last_set_rest,
            even_targets=overrides.even_targets,
        ),
        history=[
            _with_records(map_history_to_data(entry), marks)
            for entry, marks in zip(history, card.records, strict=True)
        ],
        suggestion=map_suggestion_to_data(card.suggestion),
        status=card.progress.status,
        status_since=card.progress.since,
        status_history=[
            map_history_to_data(
                HistoryEntry(
                    None,
                    s.day,
                    tuple(
                        SetEntity(SetType(f.kind), f.weight, f.reps, f.reps_in_reserve, None)
                        for f in s.sets
                    ),
                    s.imported,
                )
            )
            for s in card.progress.sessions
        ],
        working_weight=None if card.working_weight is None else float(card.working_weight),
        best_weight=_map_best(card.best_weight),
        best_estimate=_map_best(card.best_estimate),
    )


def map_history_to_data(entry: HistoryEntry) -> HistoryData:
    return HistoryData(
        workout_id=entry.workout_id,
        performed_on=entry.performed_on,
        light_week=entry.light_week,
        sets=[
            SetData(
                type=s.type,
                weight=float(s.weight),
                reps=s.reps,
                reps_in_reserve=s.reps_in_reserve,
                note=s.note,
                distance_km=None if s.distance_km is None else float(s.distance_km),
                timed=s.timed,
            )
            for s in entry.sets
        ],
    )


def map_reason_to_data(reason: Reason) -> ReasonData:
    return ReasonData(
        rule=reason.rule,
        code=reason.code,
        weight=None if reason.weight is None else float(reason.weight),
        params=reason.params,
    )


def map_suggestion_to_data(suggestion: ExerciseSuggestion) -> SuggestionData:
    decision = suggestion.decision
    return SuggestionData(
        weight=None if decision.weight is None else float(decision.weight),
        previous_weight=(
            None if suggestion.previous_weight is None else float(suggestion.previous_weight)
        ),
        next_weight=None if suggestion.next_weight is None else float(suggestion.next_weight),
        reps_low=decision.reps_low,
        reps_high=decision.reps_high,
        sets=decision.sets,
        scheme=decision.scheme,
        lead_ins=[LeadInData(weight=float(s.weight), reps=s.reps) for s in decision.lead_ins],
        reasons=[map_reason_to_data(r) for r in decision.reasons],
        flags=list(decision.flags),
        options=[
            OptionData(choice=o.choice, weight=float(o.weight), reps_high=o.reps_high)
            for o in decision.options
        ],
        main=decision.main,
        would_be=None if decision.would_be is None else float(decision.would_be),
        limit=decision.limit,
        targets=None
        if decision.targets is None
        else TargetsData(
            **{
                **asdict(decision.targets),
                "reps": list(decision.targets.reps),
                "basis": list(decision.targets.basis),
            }
        ),
    )


def map_request_to_entity(
    request: ExerciseRequest, owner_id: int, defaults: ExerciseDefaults
) -> NewExerciseEntity:
    primary = tuple(dict.fromkeys(request.primary_muscles))
    secondary = tuple(m for m in dict.fromkeys(request.secondary_muscles) if m not in primary)
    return NewExerciseEntity(
        owner_id=owner_id,
        name=request.name,
        primary_muscles=primary,
        secondary_muscles=secondary,
        equipment=request.equipment,
        movement_type=request.movement_type,
        is_compound=request.is_compound,
        weight_type=request.weight_type,
        step=defaults.step(request.equipment),
        record_type=request.record_type,
        has_distance=request.has_distance and request.record_type == RecordType.CARDIO,
    )


def map_data_to_settings(data: ExerciseSettingsData) -> ExerciseSettingsEntity:
    return ExerciseSettingsEntity(
        step=None if data.step is None else Decimal(str(data.step)),
        rest_seconds=data.rest_seconds,
        weight_type=data.weight_type,
        note=data.note or None,
        last_set_rest=data.last_set_rest,
        range_kept=False,  # not saved by the form
        even_targets=data.even_targets,
    )


class RepsBestResponse(BaseModel):
    reps: int
    weight: float


class GraphSetResponse(BaseModel):
    weight: float
    reps: int


class RepsWinData(BaseModel):
    weight: float
    then: int
    now: int


class GraphPointResponse(BaseModel):
    workout_id: int | None
    day: date
    estimate: float | None  # estimated one-rep maximum
    weight: float  # the heaviest set
    volume: float  # kg of the whole workout with the exercise
    reps: int  # all repetitions
    best_by_reps: list[RepsBestResponse]
    sets: list[GraphSetResponse]  # the sets that count, in order
    estimate_from: GraphSetResponse | None  # the set the estimate was taken from
    light_week: bool  # done lighter on purpose
    win: RepsWinData | None  # more repetitions with the same weight


class GraphResponse(BaseModel):
    points: list[GraphPointResponse]  # oldest first


def map_graph_to_response(points: list[GraphPoint]) -> GraphResponse:
    return GraphResponse(
        points=[
            GraphPointResponse(
                workout_id=p.workout_id,
                day=p.day,
                estimate=None if p.estimate is None else float(p.estimate),
                weight=float(p.weight),
                volume=float(p.volume),
                reps=p.reps,
                light_week=p.light_week,
                best_by_reps=[
                    RepsBestResponse(reps=reps, weight=float(weight))
                    for reps, weight in sorted(p.best_by_reps.items())
                ],
                sets=[GraphSetResponse(weight=float(w), reps=r) for w, r in p.sets],
                win=None
                if p.win is None
                else RepsWinData(weight=float(p.win.weight), then=p.win.then, now=p.win.now),
                estimate_from=(
                    None
                    if p.estimate_from is None
                    else GraphSetResponse(weight=float(p.estimate_from[0]), reps=p.estimate_from[1])
                ),
            )
            for p in points
        ]
    )


class EvenTargetsData(BaseModel):
    on: bool

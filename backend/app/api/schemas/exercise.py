from datetime import date
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.application.use_cases.get_exercise import ExerciseCard
from app.application.use_cases.suggest_exercise import ExerciseSuggestion
from app.domain.entities.exercise import (
    Equipment,
    ExerciseEntity,
    ExerciseSettingsEntity,
    MovementType,
    Muscle,
    NewExerciseEntity,
    WeightType,
)
from app.domain.entities.workout import HistoryEntry, SetType
from app.domain.services.exercise_defaults import ExerciseDefaults
from app.engine.types import Code, Flag, Reason, Rule, Scheme

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Note = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]


class ExerciseSummaryResponse(BaseModel):
    id: int
    name: str
    primary_muscles: list[Muscle]
    equipment: Equipment
    is_custom: bool
    is_done: bool
    image: str | None


class ExerciseSettingsData(BaseModel):
    """Overrides of the exercise defaults; null keeps the default."""

    step: Annotated[float, Field(gt=0, le=50)] | None
    rest_seconds: Annotated[int, Field(ge=0, le=900)] | None
    weight_type: WeightType | None
    note: Note | None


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


class HistoryData(BaseModel):
    performed_on: date
    sets: list[SetData]


class LeadInData(BaseModel):
    weight: float
    reps: int


class ReasonData(BaseModel):
    rule: Rule
    code: Code
    weight: float | None
    params: dict[str, str]


class SuggestionData(BaseModel):
    weight: float | None  # null when there is no history yet
    previous_weight: float | None
    reps_low: int
    reps_high: int
    sets: int
    scheme: Scheme
    lead_ins: list[LeadInData]
    reasons: list[ReasonData]
    flags: list[Flag]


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
    images: list[str]
    technique: list[str]
    defaults: ExerciseDefaultsData
    settings: ExerciseSettingsData
    history: list[HistoryData]
    suggestion: SuggestionData


class ExerciseRequest(BaseModel):
    name: Name
    primary_muscles: Annotated[list[Muscle], Field(min_length=1)]
    secondary_muscles: list[Muscle]
    equipment: Equipment
    movement_type: MovementType
    is_compound: bool
    weight_type: WeightType


class ExerciseCreatedResponse(BaseModel):
    id: int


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
        image=image_base_url + exercise.images[0] if exercise.images else None,
    )


def map_card_to_response(
    card: ExerciseCard, defaults: ExerciseDefaults, image_base_url: str
) -> ExerciseResponse:
    exercise, settings, history = card.exercise, card.settings, card.history
    overrides = settings or ExerciseSettingsEntity(None, None, None, None)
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
        images=[image_base_url + image for image in exercise.images],
        technique=list(exercise.technique),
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
        ),
        history=[map_history_to_data(entry) for entry in history],
        suggestion=map_suggestion_to_data(card.suggestion),
    )


def map_history_to_data(entry: HistoryEntry) -> HistoryData:
    return HistoryData(
        performed_on=entry.performed_on,
        sets=[
            SetData(
                type=s.type,
                weight=float(s.weight),
                reps=s.reps,
                reps_in_reserve=s.reps_in_reserve,
                note=s.note,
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
        reps_low=decision.reps_low,
        reps_high=decision.reps_high,
        sets=decision.sets,
        scheme=decision.scheme,
        lead_ins=[LeadInData(weight=float(s.weight), reps=s.reps) for s in decision.lead_ins],
        reasons=[map_reason_to_data(r) for r in decision.reasons],
        flags=list(decision.flags),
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
    )


def map_data_to_settings(data: ExerciseSettingsData) -> ExerciseSettingsEntity:
    return ExerciseSettingsEntity(
        step=None if data.step is None else Decimal(str(data.step)),
        rest_seconds=data.rest_seconds,
        weight_type=data.weight_type,
        note=data.note or None,
    )

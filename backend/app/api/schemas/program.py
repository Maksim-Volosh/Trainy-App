from dataclasses import asdict
from typing import Annotated, Self

from pydantic import BaseModel, Field, StringConstraints, model_validator

from app.domain.entities.exercise import Muscle, RecordType
from app.domain.entities.preferences import Area
from app.domain.entities.program import (
    AdjustmentEntity,
    DayDraft,
    DayExerciseEntity,
    ProgramDraft,
    ProgramEntity,
    ProgramSummaryEntity,
    Schedule,
)
from app.domain.entities.workout import WarmupMode
from app.engine.config import EngineConfig
from app.engine.types import Progression, Scheme, Target

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


class TargetData(BaseModel):
    scheme: Scheme
    sets: Annotated[int, Field(ge=1, le=10)]
    reps_low: Annotated[int, Field(ge=1, le=50)]
    reps_high: Annotated[int, Field(ge=1, le=50)]
    progression: Progression = Progression.REPS

    @model_validator(mode="after")
    def _ordered_range(self) -> Self:
        if self.reps_low > self.reps_high:
            raise ValueError("reps_low is above reps_high")
        return self


class DayExerciseData(TargetData):
    exercise_id: int
    rest_seconds: Annotated[int, Field(ge=0, le=900)] | None
    custom: bool = True  # False: take the program's defaults
    priority: bool | None = None  # kept when time is short; None decides by itself
    superset_group: Annotated[int, Field(ge=1, le=1000)] | None = None
    warmup: WarmupMode | None = None  # None: the full warm-up


_USUAL = TargetData(scheme=Scheme.STRAIGHT, sets=3, reps_low=8, reps_high=12)


class DayRequest(BaseModel):
    id: int | None
    name: Name
    weekdays: list[Annotated[int, Field(ge=1, le=7)]]
    exercises: Annotated[list[DayExerciseData], Field(max_length=30)]


class ProgramRequest(BaseModel):
    name: Name
    schedule: Schedule
    defaults: TargetData = _USUAL
    days: Annotated[list[DayRequest], Field(max_length=14)]


class DayExerciseResponse(DayExerciseData):
    name: str
    slug: str | None = None
    record_type: RecordType = RecordType.WEIGHTED


class DayResponse(BaseModel):
    id: int
    name: str
    weekdays: list[int]
    exercises: list[DayExerciseResponse]


class AdjustmentData(BaseModel):
    """What was left out of a made program because of an area, and what took its place."""

    day: str
    area: Area | None
    excluded: bool
    removed: str
    added: str | None
    reason: str
    muscle: Muscle | None


def map_adjustment_to_data(adjustment: AdjustmentEntity) -> AdjustmentData:
    return AdjustmentData(**asdict(adjustment))


class ProgramResponse(BaseModel):
    id: int
    name: str
    schedule: Schedule
    is_active: bool
    defaults: TargetData
    days: list[DayResponse]
    adjustments: list[AdjustmentData]


class ProgramSummaryResponse(BaseModel):
    id: int
    name: str
    is_active: bool
    days: int


class RepsRange(BaseModel):
    low: int
    high: int


class ProgramDefaultsResponse(BaseModel):
    """Targets of an exercise newly added to a day."""

    sets: int
    reps: RepsRange
    heavy_reps: RepsRange  # of the heavy set of a pyramid


def map_request_to_draft(request: ProgramRequest) -> ProgramDraft:
    return ProgramDraft(
        name=request.name,
        schedule=request.schedule,
        defaults=Target(**request.defaults.model_dump()),
        days=tuple(
            DayDraft(
                id=day.id,
                name=day.name,
                weekdays=tuple(sorted(set(day.weekdays))),
                exercises=tuple(DayExerciseEntity(**item.model_dump()) for item in day.exercises),
            )
            for day in request.days
        ),
    )


def map_program_to_response(program: ProgramEntity) -> ProgramResponse:
    return ProgramResponse(
        id=program.id,
        name=program.name,
        schedule=program.schedule,
        is_active=program.is_active,
        defaults=TargetData(**asdict(program.defaults)),
        adjustments=[map_adjustment_to_data(a) for a in program.adjustments],
        days=[
            DayResponse(
                id=day.id,
                name=day.name,
                weekdays=list(day.weekdays),
                exercises=[
                    DayExerciseResponse(
                        name=item.name,
                        slug=item.slug,
                        record_type=item.record_type,
                        exercise_id=item.plan.exercise_id,
                        scheme=item.plan.scheme,
                        sets=item.plan.sets,
                        reps_low=item.plan.reps_low,
                        reps_high=item.plan.reps_high,
                        rest_seconds=item.plan.rest_seconds,
                        progression=item.plan.progression,
                        custom=item.plan.custom,
                        priority=item.plan.priority,
                        superset_group=item.plan.superset_group,
                        warmup=item.plan.warmup,
                    )
                    for item in day.exercises
                ],
            )
            for day in program.days
        ],
    )


def map_summary_to_response(summary: ProgramSummaryEntity) -> ProgramSummaryResponse:
    return ProgramSummaryResponse(
        id=summary.id, name=summary.name, is_active=summary.is_active, days=summary.days
    )


def map_config_to_defaults(config: EngineConfig) -> ProgramDefaultsResponse:
    # Compound and isolation exercises currently share one range.
    low, high = config.compound_reps
    heavy_low, heavy_high = config.heavy_reps
    return ProgramDefaultsResponse(
        sets=config.sets,
        reps=RepsRange(low=low, high=high),
        heavy_reps=RepsRange(low=heavy_low, high=heavy_high),
    )

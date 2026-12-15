from typing import Annotated

from pydantic import BaseModel, Field

from app.application.use_cases.analyze_program import ProgramAnalysisResult
from app.application.use_cases.improve_program import (
    Choice,
    DayLength,
    Suggestions,
    TimeMode,
)
from app.domain.entities.exercise import Equipment, Muscle
from app.domain.services.program_analysis import Kind, Verdict


class FindingData(BaseModel):
    kind: Kind
    muscle: Muscle | None
    value: float | None
    norm: float | None
    day: str | None
    lacking: str | None


class MuscleWeekData(BaseModel):
    muscle: Muscle
    sets: float
    times: float


class DayMinutesData(BaseModel):
    name: str
    minutes: int


class AnalysisResponse(BaseModel):
    verdict: Verdict
    findings: list[FindingData]
    muscles: list[MuscleWeekData]
    days: list[DayMinutesData]
    budget_minutes: int | None


def map_result_to_response(result: ProgramAnalysisResult) -> AnalysisResponse:
    analysis = result.analysis
    return AnalysisResponse(
        verdict=analysis.verdict,
        findings=[
            FindingData(
                kind=f.kind,
                muscle=f.muscle,
                value=None if f.value is None else float(f.value),
                norm=None if f.norm is None else float(f.norm),
                day=f.day,
                lacking=f.lacking,
            )
            for f in analysis.findings
        ],
        muscles=[
            MuscleWeekData(muscle=m, sets=float(v), times=float(analysis.times[m]))
            for m, v in analysis.sets.items()
        ],
        days=[DayMinutesData(name=n, minutes=m) for n, m in result.minutes.items()],
        budget_minutes=result.budget_minutes,
    )


class OptionData(BaseModel):
    exercise_id: int
    name: str
    slug: str | None
    equipment: Equipment
    is_compound: bool


class GapData(BaseModel):
    muscle: Muscle
    kind: Kind
    sets: float
    target: int
    day_id: int
    sets_per_visit: int
    options: list[OptionData]  # the first one is recommended


class DayOptionData(BaseModel):
    id: int
    name: str
    minutes: int


class ImprovementResponse(BaseModel):
    gaps: list[GapData]
    days: list[DayOptionData]
    budget_minutes: int | None


def map_suggestions_to_response(result: Suggestions) -> ImprovementResponse:
    return ImprovementResponse(
        gaps=[
            GapData(
                muscle=g.muscle,
                kind=g.kind,
                sets=float(g.sets),
                target=g.target,
                day_id=g.day_id,
                sets_per_visit=g.sets_per_visit,
                options=[
                    OptionData(
                        exercise_id=e.id,
                        name=e.name,
                        slug=e.slug,
                        equipment=e.equipment,
                        is_compound=e.is_compound,
                    )
                    for e in g.options
                ],
            )
            for g in result.gaps
        ],
        days=[DayOptionData(id=d.id, name=d.name, minutes=d.minutes) for d in result.days],
        budget_minutes=result.budget_minutes,
    )


class ImproveChoiceData(BaseModel):
    muscle: Muscle
    exercise_id: int
    day_id: int
    sets: Annotated[int, Field(ge=1, le=8)]


class ImproveRequest(BaseModel):
    choices: Annotated[list[ImproveChoiceData], Field(max_length=14)]
    time: TimeMode | None = None


class DayLengthData(BaseModel):
    name: str
    before: int
    after: int
    over: bool
    removed: list[str]


class ImprovePreviewResponse(BaseModel):
    days: list[DayLengthData]


def map_request_to_choices(request: ImproveRequest) -> list[Choice]:
    return [Choice(c.muscle, c.exercise_id, c.day_id, c.sets) for c in request.choices]


def map_lengths_to_response(lengths: list[DayLength]) -> ImprovePreviewResponse:
    return ImprovePreviewResponse(
        days=[
            DayLengthData(
                name=d.name, before=d.before, after=d.after, over=d.over, removed=list(d.removed)
            )
            for d in lengths
        ]
    )

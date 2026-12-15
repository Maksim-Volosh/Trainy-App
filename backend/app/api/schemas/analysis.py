from pydantic import BaseModel

from app.application.use_cases.analyze_program import ProgramAnalysisResult
from app.domain.entities.exercise import Muscle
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

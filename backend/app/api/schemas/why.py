from datetime import date

from pydantic import BaseModel

from app.application.use_cases.explain_progress import ProgressExplanation
from app.domain.entities.workout import SetType
from app.engine.progress import Evidence, Growth, Status
from app.engine.why import SetRole


class EvidenceData(BaseModel):
    date: date
    weight: float
    reps: list[int]


class ComparedSetData(BaseModel):
    type: SetType
    weight: float
    reps: int
    role: SetRole


class ComparedData(BaseModel):
    date: date
    latest: bool
    reps_low: int
    sets: list[ComparedSetData]


class GoalData(BaseModel):
    weight: float
    reps: int


class WhyResponse(BaseModel):
    status: Status
    grown_by: Growth | None
    workouts: int
    before: EvidenceData | None
    after: EvidenceData | None
    estimate_before: float | None
    estimate_after: float | None
    compared: list[ComparedData]
    goals: list[GoalData]
    already: bool
    break_since: date | None
    restarted: bool
    plateau_workouts: int
    plateau_days: int
    plateau_growth_percent: int


def _map_evidence(evidence: Evidence | None) -> EvidenceData | None:
    if evidence is None:
        return None
    return EvidenceData(date=evidence.day, weight=float(evidence.weight), reps=list(evidence.reps))


def map_explanation_to_response(found: ProgressExplanation) -> WhyResponse:
    explanation = found.explanation
    progress = explanation.progress
    return WhyResponse(
        status=progress.status,
        grown_by=progress.grown_by,
        workouts=len(progress.sessions),
        before=_map_evidence(progress.before),
        after=_map_evidence(progress.after),
        estimate_before=(
            None
            if explanation.estimate_before is None
            else round(float(explanation.estimate_before), 1)
        ),
        estimate_after=(
            None
            if explanation.estimate_after is None
            else round(float(explanation.estimate_after), 1)
        ),
        compared=[
            ComparedData(
                date=workout.day,
                latest=workout.latest,
                reps_low=workout.reps_low,
                sets=[
                    ComparedSetData(
                        type=SetType(marked.fact.kind),
                        weight=float(marked.fact.weight),
                        reps=marked.fact.reps,
                        role=marked.role,
                    )
                    for marked in workout.sets
                ],
            )
            for workout in explanation.compared
        ],
        goals=[GoalData(weight=float(g.weight), reps=g.reps) for g in explanation.goals],
        already=explanation.already,
        break_since=found.break_since,
        restarted=found.restarted,
        plateau_workouts=found.plateau_workouts,
        plateau_days=found.plateau_days,
        plateau_growth_percent=found.plateau_growth_percent,
    )

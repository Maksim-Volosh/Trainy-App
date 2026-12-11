from dataclasses import asdict
from datetime import date
from decimal import Decimal

from pydantic import BaseModel

from app.api.schemas.progress import PriorBestResponse, ReasonResponse
from app.application.use_cases.explain_progress import ProgressExplanation
from app.domain.entities.workout import SetType
from app.engine.progress import LowData, Point, Status
from app.engine.why import SetRole


class LevelData(BaseModel):
    day: date
    level: float
    set_date: date
    weight: float
    reps: int


class ComparedSetData(BaseModel):
    type: SetType
    weight: float
    reps: int
    role: SetRole


class ComparedData(BaseModel):
    date: date
    latest: bool
    sets: list[ComparedSetData]


class GoalData(BaseModel):
    weight: float
    reps: int
    workouts: int
    becomes: Status


Day = date  # for classes that have a field named `date`


class TrendPointData(BaseModel):
    date: date
    e1rm: float
    weight: float  # the set the level is taken from
    reps: int
    set_date: Day


class TrendData(BaseModel):
    points: list[TrendPointData]
    change_percent: int | None
    since: date | None


class WhyResponse(BaseModel):
    status: Status
    since: date | None
    low_data: LowData | None
    workouts: int
    last_date: date | None
    then: LevelData | None
    now: LevelData | None
    needed: float | None
    compared: list[ComparedData]
    goals: list[GoalData]
    actions: bool
    stage_start: date | None
    prior: PriorBestResponse | None
    reasons: list[ReasonResponse]
    peak: LevelData | None
    trend: TrendData | None
    stage_paused_on: date | None


def _kilograms(value: Decimal) -> float:
    return round(float(value), 1)


def _map_point(point: Point | None) -> LevelData | None:
    if point is None:
        return None
    return LevelData(
        day=point.day,
        level=_kilograms(point.level),
        set_date=point.set_day,
        weight=float(point.weight),
        reps=point.reps,
    )


def map_explanation_to_response(found: ProgressExplanation) -> WhyResponse:
    explanation = found.explanation
    progress = explanation.progress
    return WhyResponse(
        status=progress.status,
        since=progress.since,
        low_data=progress.low_data,
        workouts=len(progress.sessions),
        last_date=found.last_day,
        then=_map_point(progress.then),
        now=_map_point(progress.now),
        needed=None if progress.needed is None else _kilograms(progress.needed),
        compared=[
            ComparedData(
                date=workout.day,
                latest=workout.latest,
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
        goals=[
            GoalData(weight=float(g.weight), reps=g.reps, workouts=g.workouts, becomes=g.becomes)
            for g in explanation.goals
        ],
        actions=found.actions,
        stage_start=found.stage_start,
        prior=None
        if found.prior is None
        else PriorBestResponse.model_validate(asdict(found.prior)),
        reasons=[ReasonResponse.model_validate(asdict(r)) for r in found.reasons],
        peak=_map_point(found.peak),
        stage_paused_on=found.stage_paused_on,
        trend=None
        if found.trend is None
        else TrendData(
            points=[
                TrendPointData(
                    date=p.day,
                    e1rm=_kilograms(p.level),
                    weight=float(p.weight),
                    reps=p.reps,
                    set_date=p.set_day,
                )
                for p in found.trend.points
            ],
            change_percent=found.trend.change_percent,
            since=found.trend.since,
        ),
    )

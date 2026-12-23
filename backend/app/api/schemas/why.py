from dataclasses import asdict
from datetime import date
from decimal import Decimal

from pydantic import BaseModel

from app.api.schemas.progress import PriorBestResponse, ReasonResponse, RepsTrendData
from app.application.use_cases.explain_progress import ProgressExplanation
from app.engine.change import Change
from app.engine.progress import LowData, Point, Status


class LevelData(BaseModel):
    day: date
    level: float
    set_date: date
    weight: float
    reps: int


Day = date  # for classes that have a field named `date`


class TrendPointData(BaseModel):
    date: Day
    e1rm: float
    weight: float
    reps: int


class WhyResponse(BaseModel):
    status: Status
    since: date | None
    low_data: LowData | None
    workouts: int
    settled: int  # the first workouts after the pause, left out of the comparison
    window: int  # workouts in each of the two compared groups; 0 with too little data
    grow_percent: float | None  # the change that counts as growth (or decline) at this window
    slow_percent: float | None  # from this it is slow growth; None: too few workouts to tell
    last_date: date | None
    then: LevelData | None
    now: LevelData | None
    stage_start: date | None
    prior: PriorBestResponse | None
    reasons: list[ReasonResponse]
    trend: list[TrendPointData]  # empty while there is too little to draw
    stage_paused_on: date | None
    # The exercise's own latest pause inside what is judged: the comparison starts after it.
    exercise_paused_on: date | None = None
    exercise_back_on: date | None = None
    change: Change | None
    shown_status: Status
    reps_trend: RepsTrendData | None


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
    progress = found.progress
    return WhyResponse(
        shown_status=found.shown_status or found.progress.status,
        reps_trend=None
        if found.reps_trend is None
        else RepsTrendData.model_validate(asdict(found.reps_trend)),
        status=progress.status,
        since=progress.since,
        low_data=progress.low_data,
        workouts=len(progress.sessions),
        settled=progress.settled,
        window=progress.window,
        grow_percent=None if progress.step is None else float(progress.step.change * 100),
        slow_percent=None
        if progress.step is None or progress.step.slow is None
        else float(progress.step.slow * 100),
        last_date=found.last_day,
        then=_map_point(progress.then),
        now=_map_point(progress.now),
        stage_start=found.stage_start,
        prior=None
        if found.prior is None
        else PriorBestResponse.model_validate(asdict(found.prior)),
        reasons=[ReasonResponse.model_validate(asdict(r)) for r in found.reasons],
        stage_paused_on=found.stage_paused_on,
        exercise_paused_on=progress.paused_on,
        exercise_back_on=progress.back_on,
        change=found.change,
        trend=[
            TrendPointData(
                date=r.day,
                e1rm=_kilograms(r.strength),
                weight=float(r.weight),
                reps=r.reps,
            )
            for r in found.trend
        ],
    )

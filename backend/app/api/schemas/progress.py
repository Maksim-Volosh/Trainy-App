from dataclasses import asdict
from datetime import date

from pydantic import BaseModel

from app.application.use_cases.get_muscle_progress import MuscleProgress, to_float
from app.application.use_cases.get_progress import ProgressOverview
from app.domain.entities.exercise import Muscle
from app.domain.services.history_insights import HistoryInsights, MuscleShare
from app.engine.progress import Status
from app.engine.reasons import ReasonCode
from app.engine.trend import RepsDirection


class ProgressResultResponse(BaseModel):
    weight: float
    reps: int
    performed_on: date


class PriorBestResponse(BaseModel):
    day: date
    weight: float
    reps: int
    regained: bool


class ReasonResponse(BaseModel):
    code: ReasonCode
    count: int | None
    total: int | None
    value: float | None
    muscle: Muscle | None
    day: date | None
    since: date | None


class TrendWorkoutData(BaseModel):
    day: date
    reps: list[int]


class RepsTrendData(BaseModel):
    """Repetitions at the latest weight, earlier against of late."""

    direction: RepsDirection
    weight: float
    then: int
    now: int
    weeks: int
    workouts: list[TrendWorkoutData]  # oldest first


class ExerciseProgressResponse(BaseModel):
    exercise_id: int
    name: str
    status: Status
    since: date | None
    before: ProgressResultResponse | None
    after: ProgressResultResponse
    workouts: int
    prior: PriorBestResponse | None
    reasons: list[ReasonResponse]
    sessions: int
    first: ProgressResultResponse | None
    shown_status: Status  # softer than the status while the repetitions hold
    reps_trend: RepsTrendData | None


class WeekResponse(BaseModel):
    start: date
    workouts: int


class ProgressResponse(BaseModel):
    weeks: list[WeekResponse]
    exercises: list[ExerciseProgressResponse]
    stage_start: date | None
    stage_paused_on: date | None  # the last workout before the pause the stage began after
    reasons: list[ReasonResponse]


def map_overview_to_response(overview: ProgressOverview) -> ProgressResponse:
    return ProgressResponse.model_validate(asdict(overview))


class MuscleTopResponse(BaseModel):
    exercise_id: int
    name: str
    sets: float


class MuscleTrendResponse(BaseModel):
    muscle: Muscle
    sets: list[float]  # per shown week, oldest first
    load: list[float]  # kg lifted per shown week
    sets_change: float | None  # percent, last 4 whole weeks against the 4 before
    load_change: float | None
    top: list[MuscleTopResponse]


class MuscleProgressResponse(BaseModel):
    weeks: list[date]
    muscles: list[MuscleTrendResponse]


def map_muscle_progress_to_response(progress: MuscleProgress) -> MuscleProgressResponse:
    return MuscleProgressResponse(
        weeks=progress.weeks,
        muscles=[
            MuscleTrendResponse(
                muscle=m.muscle,
                sets=[float(x) for x in m.sets],
                load=[float(x) for x in m.load],
                sets_change=to_float(m.sets_change),
                load_change=to_float(m.load_change),
                top=[
                    MuscleTopResponse(
                        exercise_id=exercise_id, name=progress.names[exercise_id], sets=float(sets)
                    )
                    for exercise_id, sets in m.top
                    if exercise_id in progress.names
                ],
            )
            for m in progress.muscles
        ],
    )


class MuscleShareResponse(BaseModel):
    muscle: Muscle
    share: float  # of all counted sets, 0 to 1


class HistoryInsightsResponse(BaseModel):
    first_day: date
    last_day: date
    workouts: int
    per_week: float  # recent workouts a week, to a half
    most: list[MuscleShareResponse]
    forgotten: list[MuscleShareResponse]


def map_history_insights_to_response(found: HistoryInsights) -> HistoryInsightsResponse:
    def rows(items: list[MuscleShare]) -> list[MuscleShareResponse]:
        return [MuscleShareResponse(muscle=i.muscle, share=float(i.share)) for i in items]

    return HistoryInsightsResponse(
        first_day=found.first_day,
        last_day=found.last_day,
        workouts=found.workouts,
        per_week=float(found.per_week),
        most=rows(found.most),
        forgotten=rows(found.forgotten),
    )

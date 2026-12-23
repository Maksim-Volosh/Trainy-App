from datetime import date, datetime

from pydantic import BaseModel

from app.domain.entities.admin_stats import (
    AccessRequestRow,
    AdminStats,
    PersonDetail,
    PersonRow,
)
from app.domain.entities.survey import SurveyOverview


class CountData(BaseModel):
    key: str
    count: int


class WeekData(BaseModel):
    week_start: date
    new_users: int
    active_users: int
    workouts: int
    sets: int


class TrainingNowData(BaseModel):
    name: str
    minutes: int


class ExerciseTimeData(BaseModel):
    name: str
    count: int
    avg_minutes: float


class AdminStatsResponse(BaseModel):
    days: int
    users_total: int
    users_new: int
    active_today: int
    active_week: int
    workouts_total: int
    workouts_period: int
    sets_total: int
    sets_period: int
    avg_minutes: float | None
    avg_sets_per_workout: float | None
    adherence: int | None
    planned_minutes: float | None
    real_minutes: float | None
    compared_workouts: int
    training_now: list[TrainingNowData]
    funnel: list[CountData]
    weekly: list[WeekData]
    exercise_times: list[ExerciseTimeData]
    suggestion_outcomes: list[CountData]
    suggestion_reasons: list[CountData]
    replace_reasons: list[CountData]
    pain_areas: list[CountData]
    replaced_exercises: list[CountData]
    daily_opens: list[CountData]
    tour: list[CountData]
    onboarding_steps: list[CountData]
    path_done: list[CountData]
    path_skipped: list[CountData]
    at_risk: int
    pending_requests: int
    db_megabytes: float
    reminders_on: int
    reminders_sent_week: int
    feedback_week: int


class PersonData(BaseModel):
    id: int
    telegram_id: int
    first_name: str
    language: str | None
    joined_at: datetime
    last_seen_at: datetime | None
    onboarded: bool
    program_name: str | None
    workouts: int
    sets: int
    last_workout_on: date | None
    adherence: int | None
    risk: str | None


class PersonDetailResponse(BaseModel):
    person: PersonData
    weeks: list[WeekData]
    avg_minutes: float | None
    pace: float | None
    replaced: int
    pains: int
    feedback: int
    events_week: int
    reminder: bool


class AccessRequestData(BaseModel):
    telegram_id: int
    first_name: str
    username: str | None
    status: str
    created_at: datetime


def map_stats(stats: AdminStats) -> AdminStatsResponse:
    return AdminStatsResponse.model_validate(stats, from_attributes=True)


def map_person(person: PersonRow) -> PersonData:
    return PersonData.model_validate(person, from_attributes=True)


def map_detail(detail: PersonDetail) -> PersonDetailResponse:
    return PersonDetailResponse.model_validate(detail, from_attributes=True)


def map_request(row: AccessRequestRow) -> AccessRequestData:
    return AccessRequestData.model_validate(row, from_attributes=True)


class SurveyTouchData(BaseModel):
    label: str
    sent: int
    answered: int


class SurveyChoiceData(BaseModel):
    label: str
    count: int


class SurveyQuestionData(BaseModel):
    touch: str
    touch_label: str
    question: str
    choices: list[SurveyChoiceData]


class SurveyProblemData(BaseModel):
    number: int
    name: str
    count: int


class SurveyTextData(BaseModel):
    name: str
    touch_label: str
    question: str
    choice: str | None
    text: str
    created_at: datetime


class SurveyEllisData(BaseModel):
    very: int
    somewhat: int
    nothing: int
    started: int


class SurveyResponse(BaseModel):
    touches: list[SurveyTouchData]
    questions: list[SurveyQuestionData]
    problems: list[SurveyProblemData]
    ellis: SurveyEllisData
    texts: list[SurveyTextData]
    off: int


def map_survey(overview: SurveyOverview) -> SurveyResponse:
    return SurveyResponse.model_validate(overview, from_attributes=True)


class EvenTargetsRequest(BaseModel):
    on: bool

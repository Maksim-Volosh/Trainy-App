from dataclasses import dataclass, field
from datetime import date, datetime


@dataclass(frozen=True)
class CountItem:
    key: str
    count: int


@dataclass(frozen=True)
class WeekPoint:
    week_start: date
    new_users: int
    active_users: int
    workouts: int
    sets: int


@dataclass(frozen=True)
class TrainingNow:
    name: str
    minutes: int


@dataclass(frozen=True)
class ExerciseTime:
    name: str
    count: int
    avg_minutes: float


@dataclass(frozen=True)
class PersonRow:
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
    adherence: int | None  # percent of planned days done over the last four weeks
    risk: str | None  # gone | quit | falling


@dataclass(frozen=True)
class AccessRequestRow:
    telegram_id: int
    first_name: str
    username: str | None
    status: str
    created_at: datetime


@dataclass(frozen=True)
class AdminStats:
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
    planned_minutes: float | None  # the estimate of the same workouts, for the comparison
    real_minutes: float | None
    compared_workouts: int
    training_now: list[TrainingNow] = field(default_factory=list)
    funnel: list[CountItem] = field(default_factory=list)
    weekly: list[WeekPoint] = field(default_factory=list)
    exercise_times: list[ExerciseTime] = field(default_factory=list)
    suggestion_outcomes: list[CountItem] = field(default_factory=list)
    suggestion_reasons: list[CountItem] = field(default_factory=list)
    replace_reasons: list[CountItem] = field(default_factory=list)
    pain_areas: list[CountItem] = field(default_factory=list)
    replaced_exercises: list[CountItem] = field(default_factory=list)
    daily_opens: list[CountItem] = field(default_factory=list)
    tour: list[CountItem] = field(default_factory=list)
    onboarding_steps: list[CountItem] = field(default_factory=list)
    path_done: list[CountItem] = field(default_factory=list)
    path_skipped: list[CountItem] = field(default_factory=list)
    at_risk: int = 0
    pending_requests: int = 0
    db_megabytes: float = 0
    reminders_on: int = 0
    reminders_sent_week: int = 0
    feedback_week: int = 0


@dataclass(frozen=True)
class PersonDetail:
    person: PersonRow
    weeks: list[WeekPoint]
    avg_minutes: float | None
    pace: float | None  # real over estimated length
    replaced: int
    pains: int
    feedback: int
    events_week: int
    reminder: bool

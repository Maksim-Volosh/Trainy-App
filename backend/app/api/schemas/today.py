from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel

from app.api.schemas.exercise import SuggestionData, map_suggestion_to_data
from app.api.schemas.limit import (
    CautionNote,
    LimitData,
    PainData,
    map_limit_to_response,
    map_to_pain,
)
from app.api.schemas.plan import PlannedWorkoutData, map_planned_to_data
from app.application.use_cases.get_today import Today, TodayDay
from app.application.use_cases.list_history import HistoryItem
from app.application.use_cases.manage_light_week import LightWeekChoice
from app.domain.entities.exercise import Muscle, RecordType
from app.domain.entities.workout import WorkoutSource
from app.engine.progress import Status


class ActiveWorkoutData(BaseModel):
    id: int
    started_at: datetime


class DayChoiceData(BaseModel):
    id: int
    name: str
    planned: PlannedWorkoutData | None  # the next date of this day, if it has one


class TodayExerciseData(BaseModel):
    exercise_id: int
    name: str
    record_type: RecordType
    suggestion: SuggestionData
    record_close: bool
    stall: Status | None
    stall_since: date | None
    pain: PainData | None
    caution_note: CautionNote | None


class CutChangeData(BaseModel):
    kind: Literal["warmup", "rest", "sets", "removed", "superset"]
    exercise_id: int | None  # None: about all warm-ups
    name: str | None
    before: int | None  # warm-up sets, seconds of rest or sets
    after: int | None


class CutData(BaseModel):
    budget: int
    minutes_estimate: int
    fits: bool
    changes: list[CutChangeData]


class TodayDayData(BaseModel):
    id: int
    name: str
    number: int
    total: int
    minutes: int  # of the whole day
    usual_minutes: int | None
    plan: CutData | None  # with ?minutes=
    exercises: list[TodayExerciseData]
    ask_break_reason: bool
    can_report: bool


class VolumeSourceData(BaseModel):
    name: str
    sets: float


class MuscleData(BaseModel):
    muscle: Muscle
    sets: float
    target: int | None
    planned: float | None  # what the active program gives in a week
    sources: list[VolumeSourceData]


class LightWeekData(BaseModel):
    on: bool
    until: date | None  # the Sunday it ends on
    planned_from: date | None  # the Monday of one chosen in advance
    offer: bool  # time to suggest it


class LightWeekRequest(BaseModel):
    choice: LightWeekChoice
    today: date


class TodayResponse(BaseModel):
    active: ActiveWorkoutData | None
    program_name: str | None
    days: list[DayChoiceData]
    day: TodayDayData | None
    last_workout: date | None
    missed: PlannedWorkoutData | None
    rest_day: bool
    limit_questions: list[LimitData]
    whats_new: bool
    weigh_in_due: bool  # a week since the last weighing: a soft suggestion
    tired_streak: bool  # the latest workouts went with no energy: a hint to rest
    done_today: int | None  # the workout finished today, to show its result
    due_day_name: str | None  # the day in turn, when another one was chosen by hand
    light_week: LightWeekData
    muscles: list[MuscleData] | None  # null when the counter is switched off


class HistoryItemData(BaseModel):
    id: int
    performed_on: date
    source: WorkoutSource
    day_name: str | None
    minutes: int | None
    exercises: list[str]
    sets: int
    gold: int
    blue: int
    light_week: bool


def _map_cut(day: TodayDay) -> CutData | None:
    cut = day.cut
    if cut is None:
        return None
    changes = []
    if cut.short_warmup:
        changes.append(CutChangeData(kind="warmup", exercise_id=None, name=None, before=2, after=1))

    def add(
        kind: Literal["rest", "sets", "removed"], position: int, values: tuple[int, int] | None
    ) -> None:
        exercise = day.exercises[position].exercise
        changes.append(
            CutChangeData(
                kind=kind,
                exercise_id=exercise.id,
                name=exercise.name,
                before=values[0] if values else None,
                after=values[1] if values else None,
            )
        )

    for position, rest in cut.rest.items():
        add("rest", position, rest)
    for position, sets in cut.sets.items():
        add("sets", position, sets)
    for position in cut.removed:
        add("removed", position, None)
    for first, second in cut.pairs:
        names = " + ".join(day.exercises[p].exercise.name for p in (first, second))
        changes.append(
            CutChangeData(kind="superset", exercise_id=None, name=names, before=None, after=None)
        )
    return CutData(budget=cut.budget, minutes_estimate=cut.minutes, fits=cut.fits, changes=changes)


def map_today_to_response(today: Today) -> TodayResponse:
    day = None
    if today.day is not None:
        found = today.day
        day = TodayDayData(
            id=found.day.id,
            name=found.day.name,
            number=found.number,
            total=found.total,
            minutes=found.minutes,
            usual_minutes=found.usual_minutes,
            plan=_map_cut(found),
            ask_break_reason=found.ask_break_reason,
            can_report=found.can_report,
            exercises=[
                TodayExerciseData(
                    exercise_id=row.exercise.id,
                    name=row.exercise.name,
                    record_type=row.exercise.record_type,
                    suggestion=map_suggestion_to_data(row.suggestion),
                    record_close=row.record_close,
                    stall=row.stall,
                    stall_since=row.stall_since,
                    pain=map_to_pain(row.pain),
                    caution_note=row.caution_note,
                )
                for row in found.exercises
            ],
        )
    active = today.active
    muscles = None
    if today.volume is not None:
        muscles = [
            MuscleData(
                muscle=v.muscle,
                sets=float(v.sets),
                target=today.settings.muscle_targets.get(v.muscle),
                planned=(
                    float(today.planned_volume[v.muscle])
                    if v.muscle in today.planned_volume
                    else None
                ),
                sources=[
                    VolumeSourceData(name=today.exercise_names[k], sets=float(n))
                    for k, n in sorted(v.exercises.items(), key=lambda pair: -pair[1])
                ],
            )
            for v in today.volume
        ]
    return TodayResponse(
        active=None
        if active is None or active.started_at is None
        else ActiveWorkoutData(id=active.id, started_at=active.started_at),
        program_name=today.program.name if today.program else None,
        days=[
            DayChoiceData(
                id=d.id,
                name=d.name,
                planned=map_planned_to_data(today.upcoming[d.id])
                if d.id in today.upcoming
                else None,
            )
            for d in today.program.days
        ]
        if today.program
        else [],
        day=day,
        last_workout=today.last_workout,
        missed=None if today.missed is None else map_planned_to_data(today.missed),
        rest_day=today.rest_day,
        muscles=muscles,
        limit_questions=[
            map_limit_to_response(limit, today.exercise_names) for limit in today.limit_questions
        ],
        whats_new=today.whats_new,
        tired_streak=today.tired_streak,
        weigh_in_due=today.weigh_in_due,
        light_week=LightWeekData(
            on=today.light_week,
            until=today.light_until,
            planned_from=today.light_from,
            offer=today.light_offer,
        ),
        done_today=today.done_today,
        due_day_name=today.due_day_name,
    )


def map_item_to_history(item: HistoryItem) -> HistoryItemData:
    workout = item.workout
    minutes = None
    if workout.started_at and workout.finished_at:
        minutes = round((workout.finished_at - workout.started_at).total_seconds() / 60)
    return HistoryItemData(
        id=workout.id,
        performed_on=workout.performed_on,
        source=workout.source,
        day_name=workout.day_name,
        minutes=minutes,
        exercises=list(item.exercises),
        sets=item.sets,
        gold=item.gold,
        blue=item.blue,
        light_week=workout.light_week,
    )

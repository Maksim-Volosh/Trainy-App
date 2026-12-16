"""The short message of the week the bot sends: when it is due and what it says.

Every number comes from the records; the words are fixed phrases.
"""

from collections.abc import Collection
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from app.domain.entities.exercise import Muscle, MuscleGroup
from app.domain.entities.preferences import CoachSettingsEntity, Experience
from app.domain.entities.workout import WorkoutEntity
from app.domain.services.bot_texts import MUSCLES_EN, SUMMARY, pick
from app.domain.services.muscle_volume import MuscleVolume
from app.domain.services.program_analysis import NOT_REPORTED
from app.domain.services.program_norms import ProgramNorms, group_of
from app.domain.services.reminder import WINDOW_HOURS, local_time

NAMES_SHOWN = 3
_MUSCLES = {
    Muscle.CHEST: "грудь",
    Muscle.LATS: "широчайшие",
    Muscle.UPPER_BACK: "верх спины",
    Muscle.FRONT_DELT: "передняя дельта",
    Muscle.SIDE_DELT: "средняя дельта",
    Muscle.REAR_DELT: "задняя дельта",
    Muscle.BICEPS: "бицепс",
    Muscle.TRICEPS: "трицепс",
    Muscle.QUADRICEPS: "квадрицепс",
    Muscle.HAMSTRINGS: "бицепс бедра",
    Muscle.GLUTES: "ягодицы",
    Muscle.ADDUCTORS: "приводящие",
    Muscle.CALVES: "икры",
    Muscle.ABS: "пресс",
}


def week_start(day: date) -> date:
    return day - timedelta(days=day.weekday())


def due_summary(
    now: datetime,
    coach: CoachSettingsEntity,
    sent_week: date | None,
    workouts: list[WorkoutEntity],
) -> date | None:
    """The Monday of the week to report on, when the message is due now."""
    if not coach.weekly_summary:
        return None
    local = local_time(now, coach.timezone)
    if local.isoweekday() != coach.summary_day:
        return None
    if not coach.summary_hour <= local.hour < min(24, coach.summary_hour + WINDOW_HOURS):
        return None
    start = week_start(local.date())
    if sent_week == start:
        return None
    if not any(_trained(w) and start <= w.performed_on <= local.date() for w in workouts):
        return None
    return start


def _trained(workout: WorkoutEntity) -> bool:
    return any(item.sets for item in workout.exercises)


@dataclass(frozen=True)
class WeekSummary:
    workouts: int
    minutes: int  # of the workouts that have a start and an end
    growing: tuple[str, ...]  # exercises
    stuck: tuple[str, ...]
    enough: tuple[Muscle, ...]
    low: tuple[Muscle, ...]
    high: tuple[Muscle, ...]


def build_summary(
    workouts: list[WorkoutEntity],
    start: date,
    end: date,
    growing: Collection[str],
    stuck: Collection[str],
    volumes: list[MuscleVolume],
    experience: Experience | None,
    accents: Collection[MuscleGroup],
    norms: ProgramNorms,
) -> WeekSummary:
    week = [w for w in workouts if _trained(w) and start <= w.performed_on <= end]
    minutes = sum(
        round((w.finished_at - w.started_at).total_seconds() / 60)
        for w in week
        if w.started_at is not None and w.finished_at is not None
    )
    minimum = norms.minimum(experience)
    enough: list[Muscle] = []
    low: list[Muscle] = []
    high: list[Muscle] = []
    for volume in volumes:
        if volume.muscle in NOT_REPORTED:
            continue
        maximum = norms.maximum(group_of(volume.muscle) in accents)
        if volume.sets < minimum:
            low.append(volume.muscle)
        elif volume.sets > maximum:
            high.append(volume.muscle)
        else:
            enough.append(volume.muscle)
    return WeekSummary(
        len(week), minutes, tuple(growing), tuple(stuck), tuple(enough), tuple(low), tuple(high)
    )


def _list(names: list[str], words: dict[str, str]) -> str:
    shown = names[:NAMES_SHOWN]
    rest = len(names) - len(shown)
    return ", ".join(shown) + (words["more"].format(rest=rest) if rest > 0 else "")


def _duration(minutes: int, words: dict[str, str]) -> str:
    hours, rest = divmod(minutes, 60)
    if hours:
        return words["hours"].format(hours=hours, minutes=rest)
    return words["minutes"].format(minutes=rest)


def _muscle(muscle: Muscle, language: str) -> str:
    return MUSCLES_EN[muscle.value] if language == "en" else _MUSCLES[muscle]


def summary_text(summary: WeekSummary, language: str = "ru") -> str:
    words = pick(SUMMARY, language)
    lines = [words["title"]]
    trained = words["workouts"].format(count=summary.workouts)
    lines.append(
        trained + words["total"].format(duration=_duration(summary.minutes, words))
        if summary.minutes
        else f"{trained}."
    )
    if summary.growing:
        lines.append(words["growing"].format(names=_list(list(summary.growing), words)))
    if summary.stuck:
        lines.append(words["stuck"].format(names=_list(list(summary.stuck), words)))
    parts = []
    for label, muscles in (
        (words["enough"], summary.enough),
        (words["low"], summary.low),
        (words["high"], summary.high),
    ):
        if muscles:
            parts.append(f"{label}: {_list([_muscle(m, language) for m in muscles], words)}")
    if parts:
        lines.append(words["muscles"].format(parts="; ".join(parts)))
    return "\n".join(lines)

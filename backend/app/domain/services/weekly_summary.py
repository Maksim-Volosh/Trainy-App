"""The short message of the week the bot sends: when it is due and what it says.

Every number comes from the records; the words are fixed phrases.
"""

from collections.abc import Collection
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from html import escape

from app.domain.entities.exercise import Muscle, MuscleGroup
from app.domain.entities.preferences import CoachSettingsEntity, Experience
from app.domain.entities.workout import WorkoutEntity
from app.domain.services.bot_texts import MUSCLES_EN, SUMMARY, SUMMARY_WORKOUTS, pick
from app.domain.services.muscle_volume import MuscleVolume
from app.domain.services.program_analysis import NOT_REPORTED
from app.domain.services.program_norms import ProgramNorms, group_of
from app.domain.services.reminder import WINDOW_HOURS, local_time

NAMES_SHOWN = 5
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
    holding: tuple[str, ...]
    attention: tuple[str, ...]  # a plateau or a decline
    enough: tuple[Muscle, ...]
    low: tuple[Muscle, ...]
    high: tuple[Muscle, ...]
    light: bool = False  # some of the workouts were of a light week


def build_summary(
    workouts: list[WorkoutEntity],
    start: date,
    end: date,
    growing: Collection[str],
    holding: Collection[str],
    attention: Collection[str],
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
        len(week),
        minutes,
        tuple(growing),
        tuple(holding),
        tuple(attention),
        tuple(enough),
        tuple(low),
        tuple(high),
        light=any(w.light_week for w in week),
    )


def _names(names: Collection[str], more: str) -> list[str]:
    """A line for each name, the rest as a number."""
    shown = [f"• {escape(name, quote=False)}" for name in list(names)[:NAMES_SHOWN]]
    rest = len(names) - len(shown)
    return [*shown, more.format(rest=rest)] if rest > 0 else shown


def _form(count: int, language: str) -> str:
    if language == "en":
        return "one" if count == 1 else "many"
    if count % 10 == 1 and count % 100 != 11:
        return "one"
    return "few" if count % 10 in (2, 3, 4) and count % 100 not in (12, 13, 14) else "many"


def _duration(minutes: int, language: str) -> str:
    words = pick(SUMMARY, language)
    hours, rest = divmod(minutes, 60)
    if hours:
        return words["hours"].format(hours=hours, minutes=rest)
    return words["minutes"].format(minutes=rest)


def _muscle(muscle: Muscle, language: str) -> str:
    return MUSCLES_EN[muscle.value] if language == "en" else _MUSCLES[muscle]


def summary_text(summary: WeekSummary, language: str = "ru") -> str:
    """The message as HTML: short blocks with an empty line between them."""
    words = pick(SUMMARY, language)
    trained = pick(SUMMARY_WORKOUTS, language)[_form(summary.workouts, language)]
    totals = [trained.format(count=summary.workouts)]
    if summary.minutes:
        totals.append(words["time"].format(duration=_duration(summary.minutes, language)))
    blocks = [[words["title"]], totals]
    if summary.light:
        blocks.append([words["light"]])
    for title, names in (
        (words["growing"], summary.growing),
        (words["holding"], summary.holding),
        (words["attention"], summary.attention),
    ):
        if names:
            blocks.append([title, *_names(names, words["more"])])
    muscles = [
        f"{label}: {', '.join(_muscle(m, language) for m in found)}"
        for label, found in (
            (words["enough"], summary.enough),
            (words["low"], summary.low),
            (words["high"], summary.high),
        )
        if found
    ]
    if muscles:
        blocks.append([words["muscles"], *muscles])
    blocks.append([words["end"]])
    return "\n\n".join("\n".join(block) for block in blocks)

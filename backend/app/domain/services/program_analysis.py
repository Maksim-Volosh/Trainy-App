"""Is a program enough for a week, and what would make it better.

Counts sets per muscle in a week (only sets of the main muscle count),
how often a muscle is worked, the balance of pushing, pulling, legs and the time of a day.
The answer is a verdict and a list of findings; there is no score.
"""

from collections.abc import Collection, Mapping
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum

from app.domain.entities.exercise import ExerciseEntity, MovementType, Muscle, MuscleGroup
from app.domain.entities.preferences import Experience
from app.domain.entities.program import ProgramEntity, Schedule
from app.domain.services.muscle_volume import shares
from app.domain.services.program_norms import ProgramNorms, group_of

# The norms are in sets of the main muscle: a helping muscle gets nothing.
NO_HELP = Decimal(0)
PUSH = {MovementType.HORIZONTAL_PRESS, MovementType.VERTICAL_PRESS}
PULL = {MovementType.HORIZONTAL_PULL, MovementType.VERTICAL_PULL}
LOWER = {Muscle.QUADRICEPS, Muscle.HAMSTRINGS, Muscle.GLUTES, Muscle.ADDUCTORS, Muscle.CALVES}
# Worked by squats and deadlifts anyway: never reported on their own.
NOT_REPORTED = {Muscle.ADDUCTORS}


class Kind(StrEnum):
    MISSING = "missing"  # not worked at all
    LOW = "low"  # under the minimum
    HIGH = "high"  # over the maximum
    FREQUENCY = "frequency"  # worked fewer times a week than advised
    PUSH_PULL = "push_pull"
    UPPER_LOWER = "upper_lower"
    HIPS_KNEES = "hips_knees"
    TIME = "time"


class Verdict(StrEnum):
    GOOD = "good"  # nothing to add
    CAN_IMPROVE = "can_improve"  # small things
    NEEDS_WORK = "needs_work"  # something is not trained or several things are off


@dataclass(frozen=True)
class Finding:
    kind: Kind
    muscle: Muscle | None = None
    value: Decimal | None = None  # sets, times a week, or minutes of the day
    norm: Decimal | None = None  # what was advised, or the budget in minutes
    day: str | None = None  # the day of a TIME finding
    lacking: str | None = None  # the weaker side of a balance: "push" or "pull", "lower" ...


@dataclass(frozen=True)
class Analysis:
    verdict: Verdict
    findings: tuple[Finding, ...]
    sets: Mapping[Muscle, Decimal]  # per week, a helping muscle as a half
    times: Mapping[Muscle, Decimal]  # how many days a week the muscle is worked


def week_visits(program: ProgramEntity, days_per_week: int | None) -> dict[int, Decimal]:
    """How many times a week each day (by its ID) is trained."""
    if not program.days:
        return {}
    per_turn = Decimal(days_per_week or len(program.days)) / len(program.days)
    return {
        day.id: Decimal(len(day.weekdays)) if program.schedule == Schedule.WEEKDAYS else per_turn
        for day in program.days
    }


def _balance(
    findings: list[Finding], weak: Decimal, strong: Decimal, ratio: float, lacking: str, kind: Kind
) -> None:
    if strong > 0 and weak < strong * Decimal(str(ratio)):
        findings.append(Finding(kind, value=weak, norm=strong, lacking=lacking))


def analyze(
    program: ProgramEntity,
    exercises: Mapping[int, ExerciseEntity],
    experience: Experience | None,
    accents: Collection[MuscleGroup],
    norms: ProgramNorms,
    days_per_week: int | None = None,
    day_minutes: Mapping[str, int] | None = None,
    budget_minutes: int | None = None,
) -> Analysis:
    sets = dict.fromkeys(Muscle, Decimal(0))
    times = dict.fromkeys(Muscle, Decimal(0))
    push = pull = Decimal(0)
    visits_of = week_visits(program, days_per_week)
    if program.days:
        for day in program.days:
            visits = visits_of[day.id]
            in_day = dict.fromkeys(Muscle, Decimal(0))
            for row in day.exercises:
                exercise = exercises.get(row.plan.exercise_id)
                if exercise is None:
                    continue
                count = Decimal(row.plan.sets)
                for muscle, share in shares(exercise, NO_HELP).items():
                    in_day[muscle] += share * count
                    sets[muscle] += share * count * visits
                if exercise.movement_type in PUSH:
                    push += count * visits
                elif exercise.movement_type in PULL:
                    pull += count * visits
            for muscle, worked in in_day.items():
                if worked >= 1:
                    times[muscle] += visits

    findings: list[Finding] = []
    minimum = norms.minimum(experience)
    for muscle in Muscle:
        if muscle in NOT_REPORTED:
            continue
        total = sets[muscle]
        if total == 0:
            findings.append(Finding(Kind.MISSING, muscle, norm=Decimal(minimum)))
            continue
        if total < minimum:
            findings.append(Finding(Kind.LOW, muscle, total, Decimal(minimum)))
        maximum = norms.maximum(group_of(muscle) in accents)
        if total > maximum:
            findings.append(Finding(Kind.HIGH, muscle, total, Decimal(maximum)))
        if total >= minimum and times[muscle] < norms.min_frequency:
            findings.append(
                Finding(Kind.FREQUENCY, muscle, times[muscle], Decimal(norms.min_frequency))
            )
    _balance(
        findings,
        min(push, pull),
        max(push, pull),
        norms.push_pull_ratio,
        "pull" if pull < push else "push",
        Kind.PUSH_PULL,
    )
    lower = sum((v for m, v in sets.items() if m in LOWER), Decimal(0))
    upper = sum((v for m, v in sets.items() if m not in LOWER), Decimal(0))
    _balance(findings, lower, upper, norms.lower_upper_ratio, "lower", Kind.UPPER_LOWER)
    back_of_legs = sets[Muscle.HAMSTRINGS] + sets[Muscle.GLUTES]
    _balance(
        findings,
        back_of_legs,
        sets[Muscle.QUADRICEPS],
        norms.hips_knees_ratio,
        "hips",
        Kind.HIPS_KNEES,
    )
    if day_minutes and budget_minutes:
        limit = Decimal(str(budget_minutes * (1 + norms.time_tolerance)))
        for name, minutes in day_minutes.items():
            if Decimal(minutes) > limit:
                findings.append(
                    Finding(
                        Kind.TIME,
                        value=Decimal(minutes),
                        norm=Decimal(budget_minutes),
                        day=name,
                    )
                )

    # Too much is advice, not a gap: only what is not trained, or trained too little in
    # several places, makes the verdict the severe one.
    missing = any(f.kind == Kind.MISSING for f in findings)
    little = sum(f.kind == Kind.LOW for f in findings)
    if not findings:
        verdict = Verdict.GOOD
    elif missing or little >= 3:
        verdict = Verdict.NEEDS_WORK
    else:
        verdict = Verdict.CAN_IMPROVE
    return Analysis(verdict, tuple(findings), sets, times)

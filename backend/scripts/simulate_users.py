"""Made-up users training by the engine's suggestions (specification, section 12.2).

Usage, from backend/: python scripts/simulate_users.py
Each user has a true estimated maximum that grows at a given rate. The repetitions of a set
come from the reverse of Epley's formula, with a noise of one and a repetition lost per set.
The seed is fixed, and the script runs on the code of main as well, to compare.
"""

import sys
from collections.abc import Callable
from dataclasses import dataclass, fields
from datetime import date, timedelta
from decimal import Decimal
from itertools import pairwise
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.engine import rules
from app.engine.config import EngineConfig
from app.engine.suggest import suggest
from app.engine.types import (
    BreakReason,
    Facts,
    Flag,
    Kind,
    Scheme,
    Session,
    SetFact,
    Target,
)

SEED = 2026
TARGET = Target(Scheme.STRAIGHT, 3, 8, 12)
FACT_FIELDS = {f.name for f in fields(Facts)}


def every(*days: int) -> Callable[[int, Random], int]:
    return lambda index, rng: days[index % len(days)]


def between(low: int, high: int) -> Callable[[int, Random], int]:
    return lambda index, rng: rng.randint(low, high)


@dataclass(frozen=True)
class User:
    name: str
    start: str  # the weight of the first workout
    maximum: float
    growth: float  # share per workout
    gap: Callable[[int, Random], int]
    step: str = "2.5"
    workouts: int = 40
    failure: bool = False  # the last set goes to failure
    marks_reserve: bool = False
    sick_at: int | None = None  # this workout comes 25 days later, sick and 7 % weaker
    pain_at: tuple[int, ...] = ()


USERS = (
    User("новичок, 3 раза в неделю", "20", 49, 0.015, every(2, 2, 3)),
    User("средний, 2 раза в неделю", "70", 96, 0.004, every(3, 4)),
    User("средний, последний подход до отказа", "70", 96, 0.004, every(3, 4), failure=True),
    User("средний, отмечает запас", "70", 96, 0.004, every(3, 4), marks_reserve=True),
    User("раз в неделю", "70", 96, 0.004, every(7)),
    User("раз в 10–12 дней", "70", 96, 0.004, between(10, 12)),
    User("нерегулярный, 2–14 дней", "70", 96, 0.004, between(2, 14)),
    User("возврат после 25 дней болезни", "70", 99, 0.002, every(7), workouts=16, sick_at=9),
    User("махи 8 кг", "8", 11.3, 0.004, every(3, 4)),
    User("тренажёр 40 кг, шаг 5", "40", 56, 0.004, every(3, 4), step="5"),
    User("плато", "72.5", 100, 0.0, every(3, 4)),
    User("владелец: 2–14 дней, болит плечо", "40", 56, 0.004, between(2, 14), pain_at=(18, 19, 20)),
)


@dataclass(frozen=True)
class Result:
    weights: list[Decimal]
    missed: list[bool]  # a set fell short of the range
    flags: int
    gap_at_10: float  # how far the weight is from what ten repetitions would take


def train(user: User, config: EngineConfig) -> Result:
    rng = Random(f"{SEED}:{user.name}")
    # Drawn up front, so that both versions of the engine meet the same luck.
    gaps = [user.gap(i, rng) for i in range(user.workouts)]
    noise = [[rng.randint(-1, 1) for _ in range(TARGET.sets)] for _ in range(user.workouts)]
    step = Decimal(user.step)
    day, maximum = date(2026, 1, 1), user.maximum
    history: list[Session] = []
    unwell: list[date] = []
    weights, missed, flags, gap_at_10 = [], [], 0, 0.0
    for index in range(user.workouts):
        day += timedelta(days=25 if index == user.sick_at else gaps[index])
        reason = BreakReason.REST
        if index == user.sick_at:
            maximum *= 0.93
            reason = BreakReason.SICK
        weight, top = Decimal(user.start), TARGET.reps_high
        if history:
            days = tuple(s.day for s in history)
            extra: dict[str, object] = {"muscle_days": days}
            if "unwell_days" in FACT_FIELDS:
                extra["unwell_days"] = tuple(unwell)
            if "pain" in FACT_FIELDS:
                extra["pain"] = index in user.pain_at
            if "personal_break" in FACT_FIELDS:
                past = rules.PastExercise(tuple(history), days)  # type: ignore[attr-defined]
                extra["personal_break"] = rules.personal_break_share([past], tuple(unwell), config)
            facts = Facts(tuple(history), TARGET, step, day, reason, **extra)  # type: ignore[arg-type]
            suggestion = suggest(facts, config)
            assert suggestion.weight is not None
            weight, top = suggestion.weight, suggestion.reps_high
            flags += Flag.AFTER_BREAK in suggestion.flags
        if reason == BreakReason.SICK:
            unwell.append(day)
        if index == 9:
            gap_at_10 = abs(float(weight) / (maximum / (1 + 10 / 30)) - 1)
        done = []
        for number in range(TARGET.sets):
            able = int(30 * (maximum / float(weight) - 1)) + noise[index][number] - number
            able = max(able, 1)
            if user.failure and number == TARGET.sets - 1:
                done.append(SetFact(Kind.FAILURE, weight, able))
                continue
            reps = min(able, top)
            left = min(able - reps, 5) if user.marks_reserve else None
            done.append(SetFact(Kind.WORK, weight, reps, left))
        history.append(Session(day, tuple(done)))
        weights.append(weight)
        missed.append(any(s.reps < TARGET.reps_low for s in done))
        maximum *= 1 + user.growth
    return Result(weights, missed, flags, gap_at_10)


def has_cycle(result: Result) -> bool:
    """A, then B that falls short, twice in a row."""
    runs: list[tuple[Decimal, bool]] = []  # a weight held, and whether it ever fell short
    for weight, miss in zip(result.weights, result.missed, strict=True):
        if runs and runs[-1][0] == weight:
            runs[-1] = (weight, runs[-1][1] or miss)
        else:
            runs.append((weight, miss))
    return any(
        a[0] == c[0] < b[0] == d[0] and b[1] and d[1]
        for a, b, c, d in zip(runs, runs[1:], runs[2:], runs[3:], strict=False)
    )


def main() -> None:
    config = EngineConfig()
    print("| пользователь | вес | срывов | снижений | цикл | флаг перерыва | разрыв на 10-й |")
    print("|---|---|---|---|---|---|---|")
    for user in USERS:
        result = train(user, config)
        drops = sum(b < a for a, b in pairwise(result.weights))
        misses = sum(result.missed)
        if user.sick_at:
            # Only the way back: until the weight from before the pause is reached again.
            before = result.weights[user.sick_at - 1]
            back = next(
                (i for i in range(user.sick_at, user.workouts) if result.weights[i] >= before),
                user.workouts - 1,
            )
            misses = sum(result.missed[user.sick_at : back + 1])
        print(
            f"| {user.name} | {result.weights[0]} → {result.weights[-1]} | {misses} | {drops} "
            f"| {'да' if has_cycle(result) else 'нет'} | {result.flags} "
            f"| {round(100 * result.gap_at_10)}% |"
        )


if __name__ == "__main__":
    main()

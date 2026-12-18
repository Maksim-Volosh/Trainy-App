"""Records of one exercise, computed from its whole history.

Gold beats everything done before. Blue beats the best since coming back from a break,
until the all-time best is matched again; only the latest blue stays, on the best since.
"""

from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Any

from app.engine.config import EngineConfig
from app.engine.sets import counted_sets
from app.engine.types import Session, SetFact


class RecordColor(StrEnum):
    GOLD = "gold"
    BLUE = "blue"
    FORM = "form"  # the form is back after a break: no record, a check mark


class RecordKind(StrEnum):
    WEIGHT = "weight"
    REPS = "reps"
    ESTIMATE = "estimate"


@dataclass(frozen=True)
class Record:
    color: RecordColor
    kinds: tuple[RecordKind, ...]
    form_returned: bool = False
    # After a break (blue and form): its length in days without the exercise, the day of
    # the first workout after it and of the last one before it.
    break_days: int | None = None
    returned_on: date | None = None
    last_before: date | None = None
    # The best result before the break, for the form check.
    best_weight: Decimal | None = None
    best_reps: int | None = None
    # What the set beat: the best weight, the best repetitions at this weight and the best
    # estimate before it (since the return, for a blue cup).
    before_weight: Decimal | None = None
    before_reps: int | None = None
    before_estimate: Decimal | None = None


def estimate_max(fact: SetFact, config: EngineConfig) -> Decimal | None:
    """Epley: weight x (1 + reps / 30); meaningless without weight or for long sets."""
    if fact.weight <= 0 or not 0 < fact.reps <= config.estimate_max_reps:
        return None
    return fact.weight * (1 + Decimal(fact.reps) / 30)


def _rank(fact: SetFact, config: EngineConfig) -> tuple[Decimal, Decimal, int]:
    return estimate_max(fact, config) or Decimal(0), fact.weight, fact.reps


class _Best:
    def __init__(self, config: EngineConfig) -> None:
        self._config = config
        self.weight: Decimal | None = None
        self.estimate: Decimal | None = None
        self.reps: dict[Decimal, int] = {}
        self.top: SetFact | None = None

    def before(self, fact: SetFact) -> dict[str, Any]:
        return {
            "before_weight": self.weight,
            "before_reps": self.reps.get(fact.weight),
            "before_estimate": self.estimate,
        }

    def beaten_by(self, fact: SetFact) -> tuple[RecordKind, ...]:
        kinds = []
        if self.weight is not None and fact.weight > self.weight:
            kinds.append(RecordKind.WEIGHT)
        if fact.weight in self.reps and fact.reps > self.reps[fact.weight]:
            kinds.append(RecordKind.REPS)
        estimate = estimate_max(fact, self._config)
        if estimate is not None and self.estimate is not None and estimate > self.estimate:
            kinds.append(RecordKind.ESTIMATE)
        return tuple(kinds)

    def add(self, fact: SetFact) -> None:
        if self.top is None or _rank(fact, self._config) > _rank(self.top, self._config):
            self.top = fact
        self.weight = fact.weight if self.weight is None else max(self.weight, fact.weight)
        self.reps[fact.weight] = max(fact.reps, self.reps.get(fact.weight, 0))
        estimate = estimate_max(fact, self._config)
        if estimate is not None:
            self.estimate = max(estimate, self.estimate or estimate)

    def caught_up(self, other: _Best) -> bool:
        if other.estimate is not None:
            return self.estimate is not None and self.estimate >= other.estimate
        if other.weight is None or self.weight is None:
            return False
        return self.weight >= other.weight and self.reps[self.weight] >= other.reps[other.weight]


def _one_gold_of_a_kind(
    session: Session, marks: list[Record | None], config: EngineConfig
) -> list[Record | None]:
    """The records of a workout are measured against the ones before it, so several sets
    may beat the same one: the cup of each kind stays on the best of them, the first of
    equal ones. A workout with a cup gets no "form returned" mark."""
    best: dict[RecordKind, int] = {}

    def value(kind: RecordKind, index: int) -> tuple[Decimal, int]:
        fact = session.sets[index]
        if kind == RecordKind.ESTIMATE:
            return estimate_max(fact, config) or Decimal(0), 0
        return fact.weight, fact.reps

    for index, record in enumerate(marks):
        if record is None or record.color != RecordColor.GOLD:
            continue
        for kind in record.kinds:
            if kind not in best or value(kind, index) > value(kind, best[kind]):
                best[kind] = index
    result: list[Record | None] = []
    for index, record in enumerate(marks):
        if record is not None and record.color == RecordColor.GOLD:
            kinds = tuple(k for k in record.kinds if best[k] == index)
            keep = kinds or record.form_returned
            if keep and not kinds:
                record = replace(record, color=RecordColor.FORM, kinds=())
            else:
                record = replace(record, kinds=kinds) if keep else None
        result.append(record)
    # A cup says more than the return of the form: with one, the check mark is left out.
    if any(r is not None and r.color == RecordColor.GOLD for r in result):
        result = [None if r is not None and r.color == RecordColor.FORM else r for r in result]
    return result


def find_records(
    history: tuple[Session, ...],
    after_break: Callable[[int], bool],
    config: EngineConfig,
    rest_days: Callable[[int], int] | None = None,
) -> list[list[Record | None]]:
    """A record or None for every set of every session; history is oldest first.

    after_break(i) says whether session i is the first one after a break.
    """
    all_time = _Best(config)
    since_return: _Best | None = None
    result: list[list[Record | None]] = []
    # Where the latest blue cup of this return is: a newer one takes it away.
    last_blue: tuple[int, int] | None = None
    gap: tuple[int | None, date | None, date | None] = (None, None, None)
    for index, session in enumerate(history):
        if index and after_break(index):
            since_return = _Best(config)
            last_blue = None
            gap = (rest_days(index) if rest_days else None, session.day, history[index - 1].day)
        counted = counted_sets(session)
        # The first workout ever, or after a break, only sets the starting point.
        marks: list[Record | None] = []
        starting_all = all_time.weight is None
        starting_return = since_return is not None and since_return.weight is None
        for fact in session.sets:
            if fact not in counted:
                marks.append(None)
                continue
            record = None
            if not starting_all:
                gold = all_time.beaten_by(fact)
                if gold:
                    record = Record(RecordColor.GOLD, gold, **all_time.before(fact))
                elif since_return is not None and not starting_return:
                    blue = since_return.beaten_by(fact)
                    if blue:
                        record = Record(
                            RecordColor.BLUE,
                            blue,
                            False,
                            *gap,
                            **since_return.before(fact),
                        )
                        if last_blue is not None:
                            row, column = last_blue
                            (result[row] if row < index else marks)[column] = None
                        last_blue = (index, len(marks))
            if since_return is not None:
                since_return.add(fact)
                if since_return.caught_up(all_time):
                    kinds = record.kinds if record else ()
                    color = record.color if record else RecordColor.FORM
                    top = all_time.top
                    record = Record(
                        color,
                        kinds,
                        True,
                        *gap,
                        None if top is None else top.weight,
                        None if top is None else top.reps,
                    )
                    since_return = None
                    last_blue = None
            marks.append(record)
        for fact in counted:
            all_time.add(fact)
        result.append(_one_gold_of_a_kind(session, marks, config))
    return result


def standing_records(
    history: tuple[Session, ...], marks: list[list[Record | None]]
) -> list[list[Record | None]]:
    """The gold cups that still stand: none stays on a set that a later one beat, that is one
    with at least the weight and at least the repetitions and more of either. Blue ones stay."""
    later: list[SetFact] = []
    result: list[list[Record | None]] = []
    for session, per_set in zip(reversed(history), reversed(marks), strict=True):
        counted = counted_sets(session)
        kept: list[Record | None] = [None] * len(per_set)
        for index in range(len(per_set) - 1, -1, -1):
            fact, record = session.sets[index], per_set[index]
            if fact not in counted:
                continue
            beaten = any(
                other.weight >= fact.weight
                and other.reps >= fact.reps
                and (other.weight > fact.weight or other.reps > fact.reps)
                for other in later
            )
            kept[index] = None if beaten and record and record.color == RecordColor.GOLD else record
            later.append(fact)
        result.append(kept)
    result.reverse()
    return result

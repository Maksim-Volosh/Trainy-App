"""How long a day takes and what to leave out when there is less time.

The cuts go from the cheapest for the result to the dearest: warm-ups, rest, sets of the
isolation exercises, isolation for a muscle trained anyway, sets of the main lifts, the
other isolation. Pairing antagonist isolation exercises goes between rest and sets.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from statistics import median

from app.engine.config import EngineConfig

# Muscles that rest while the other one works.
_ANTAGONISTS = (
    ("biceps", "triceps"),
    ("quadriceps", "hamstrings"),
    ("chest", "rear_delt"),
)

# This many exercises at the start of a day are the main ones unless the user says so.
_MAIN_FIRST = 2


@dataclass(frozen=True)
class DayItem:
    key: int  # position in the day
    sets: int
    rest_seconds: int
    warmups: int
    is_compound: bool
    priority: bool | None  # the user's "main"; None decides by itself
    primary: tuple[str, ...]
    secondary: tuple[str, ...]
    superset_group: int | None = None  # the same number for the two of a pair
    # Time the exercise takes whatever the sets: a run or a bike is one long set.
    fixed_seconds: int = 0

    @property
    def is_main(self) -> bool:
        if self.priority is not None:
            return self.priority
        return self.key < _MAIN_FIRST or self.is_compound


@dataclass(frozen=True)
class ShortPlan:
    items: tuple[DayItem, ...]
    removed: tuple[DayItem, ...]  # as they were in the day
    minutes: int
    fits: bool


def _pairs(items: Sequence[DayItem]) -> list[tuple[DayItem, DayItem]]:
    groups: dict[int, list[DayItem]] = {}
    for item in items:
        if item.superset_group is not None:
            groups.setdefault(item.superset_group, []).append(item)
    return [(g[0], g[1]) for g in groups.values() if len(g) == 2]


def estimate_seconds(items: Sequence[DayItem], config: EngineConfig) -> int:
    if not items:
        return 0
    pairs = _pairs(items)
    paired = {item.key for pair in pairs for item in pair}
    # A pair rests once a round and is walked to as one exercise.
    return (
        config.overhead_seconds
        + config.transition_seconds * (len(items) - len(pairs) - 1)
        + sum(
            i.sets * config.set_seconds
            + (0 if i.key in paired else max(0, i.sets - 1) * i.rest_seconds)
            + i.warmups * config.warmup_set_seconds
            + i.fixed_seconds
            for i in items
        )
        + sum(max(0, max(a.sets, b.sets) - 1) * config.pair_rest_seconds for a, b in pairs)
    )


def estimate_minutes(items: Sequence[DayItem], config: EngineConfig, factor: float = 1) -> int:
    return int(estimate_seconds(items, config) * factor / 60 + 0.5)


def time_factor(ratios: Sequence[float], config: EngineConfig) -> float:
    """How much longer than estimated this user takes, from real to estimated lengths."""
    if len(ratios) < config.factor_min_workouts:
        return 1
    low, high = config.factor_limits
    return min(high, max(low, median(ratios)))


def _repeats(item: DayItem, others: Sequence[DayItem]) -> bool:
    worked = {m for o in others if o.key != item.key for m in (*o.primary, *o.secondary)}
    return bool(item.primary) and set(item.primary) <= worked


def _antagonists(first: DayItem, second: DayItem) -> bool:
    return any(
        (a in first.primary and b in second.primary) or (b in first.primary and a in second.primary)
        for a, b in _ANTAGONISTS
    )


def shorten(
    day: Sequence[DayItem], budget: int, config: EngineConfig, factor: float = 1
) -> ShortPlan:
    items = list(day)

    def fits() -> bool:
        return estimate_minutes(items, config, factor) <= budget

    def change_all(change: Callable[[DayItem], DayItem]) -> None:
        if not fits():
            items[:] = [change(item) for item in items]

    def fewer_sets(item: DayItem) -> DayItem:
        return replace(item, sets=min(item.sets, config.short_sets))

    def shorter_rest(item: DayItem) -> DayItem:
        limit = config.short_rest_compound if item.is_compound else config.short_rest_isolation
        return replace(item, rest_seconds=min(item.rest_seconds, limit))

    change_all(lambda item: replace(item, warmups=min(item.warmups, 1)))
    change_all(shorter_rest)

    def pair_up() -> None:
        for first in range(len(items)):
            for second in range(first + 1, len(items)):
                a, b = items[first], items[second]
                free = a.superset_group is None and b.superset_group is None
                if fits() or not free or a.is_compound or b.is_compound or not _antagonists(a, b):
                    continue
                group = max(i.superset_group or 0 for i in items) + 1
                before = estimate_seconds(items, config)
                items[first] = replace(a, superset_group=group)
                items[second] = replace(b, superset_group=group)
                # A very short own rest can make a pair slower than two exercises.
                if estimate_seconds(items, config) >= before:
                    items[first], items[second] = a, b

    pair_up()
    change_all(lambda item: item if item.is_compound else fewer_sets(item))

    # From here on one exercise at a time, from the end of the day.
    def remove_from_end(wanted: Callable[[DayItem], bool]) -> None:
        for item in reversed(list(items)):
            if not fits() and not item.is_main and not item.is_compound and wanted(item):
                items.remove(item)

    remove_from_end(lambda item: _repeats(item, items))
    for index in reversed(range(len(items))):
        if not fits() and items[index].is_compound:
            items[index] = fewer_sets(items[index])
    remove_from_end(lambda item: True)

    kept = {item.key for item in items}
    return ShortPlan(
        items=tuple(items),
        removed=tuple(item for item in day if item.key not in kept),
        minutes=estimate_minutes(items, config, factor),
        fits=fits(),
    )

"""How long a day takes and what to leave out when there is less time.

The cuts go from the cheapest for the result to the dearest: warm-ups, rest, sets of the
isolation exercises, isolation for a muscle trained anyway, sets of the main lifts, the
other isolation. Supersets (not built yet) would go between rest and sets.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from statistics import median

from app.engine.config import EngineConfig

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


def estimate_seconds(items: Sequence[DayItem], config: EngineConfig) -> int:
    if not items:
        return 0
    return (
        config.overhead_seconds
        + config.transition_seconds * (len(items) - 1)
        + sum(
            i.sets * config.set_seconds
            + max(0, i.sets - 1) * i.rest_seconds
            + i.warmups * config.warmup_set_seconds
            for i in items
        )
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

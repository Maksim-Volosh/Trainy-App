"""Run the engine over a FitNotes export and compare each suggestion with what was done.

Usage, from backend/: python scripts/history_report.py <export.csv> [<report.md>]
Needs no database: exercise properties come from the seeded library file.
"""

import json
import sys
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal
from itertools import pairwise
from pathlib import Path
from statistics import median

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.application.services.fitnotes import parse_fitnotes  # noqa: E402
from app.domain.services.search_text import normalize_search_text  # noqa: E402
from app.engine.config import EngineConfig  # noqa: E402
from app.engine.sets import judged_sets, working_weight  # noqa: E402
from app.engine.suggest import default_target, suggest  # noqa: E402
from app.engine.types import Facts, Flag, Kind, Session, SetFact  # noqa: E402

LONG_BREAK_DAYS = 14


@dataclass(frozen=True)
class Comparison:
    exercise: str
    days_off: int
    suggested: Decimal
    done: Decimal
    step: Decimal
    first_reps: int
    reps_low: int
    scheme: str
    after_break: bool
    training_gap: int  # the longest stretch without any workout since the last time


def load_sessions(path: Path) -> dict[str, list[Session]]:
    by_day: dict[str, dict[date, list[SetFact]]] = defaultdict(lambda: defaultdict(list))
    for line in parse_fitnotes(path.read_text(encoding="utf-8-sig")).sets:
        fact = SetFact(Kind.WORK, line.weight_kg, line.reps)
        by_day[line.exercise_name][line.performed_on].append(fact)
    return {
        name: [Session(day, tuple(sets)) for day, sets in sorted(days.items())]
        for name, days in by_day.items()
    }


def load_library() -> dict[str, dict[str, object]]:
    rows = json.loads((BACKEND / "alembic/data/library_v1.json").read_text(encoding="utf-8"))
    by_name: dict[str, dict[str, object]] = {}
    for row in rows:
        for name in (row["name_ru"], *row["synonyms"]):
            by_name.setdefault(normalize_search_text(name), row)
    return by_name


def training_days(sessions: dict[str, list[Session]]) -> list[date]:
    return sorted({s.day for history in sessions.values() for s in history})


def loading_days(
    sessions: dict[str, list[Session]],
    library: dict[str, dict[str, object]],
    exercise: dict[str, object],
) -> tuple[date, ...]:
    wanted = set(exercise["primary_muscles"])  # type: ignore[call-overload]
    days: set[date] = set()
    for name, history in sessions.items():
        other = library[normalize_search_text(name)]
        loaded = {*other["primary_muscles"], *other["secondary_muscles"]}  # type: ignore[misc]
        if not wanted or wanted & loaded:
            days.update(s.day for s in history)
    return tuple(sorted(days))


def compare(
    sessions: dict[str, list[Session]],
    config: EngineConfig,
    by_muscle: bool = True,
) -> list[Comparison]:
    """Without `by_muscle` a break is counted per exercise, however the muscles were loaded."""
    library = load_library()
    days = training_days(sessions)
    result = []
    for name, history in sessions.items():
        exercise = library[normalize_search_text(name)]
        step = Decimal(str(exercise["step"]))
        for index in range(1, len(history)):
            past, now = tuple(history[:index]), history[index]
            target = default_target(past, bool(exercise["is_compound"]), config)
            between = [d for d in days if past[-1].day <= d <= now.day]
            training_gap = max((b - a).days for a, b in pairwise(between))
            muscle_days = loading_days(sessions, library, exercise) if by_muscle else ()
            facts = Facts(past, target, step, now.day, muscle_days=muscle_days)
            suggestion = suggest(facts, config)
            assert suggestion.weight is not None
            result.append(
                Comparison(
                    exercise=str(exercise["name_ru"]),
                    days_off=(now.day - past[-1].day).days,
                    suggested=suggestion.weight,
                    done=working_weight(now, target.scheme),
                    step=step,
                    first_reps=judged_sets(now, target.scheme)[0].reps,
                    reps_low=target.reps_low,
                    scheme=target.scheme,
                    after_break=Flag.AFTER_BREAK in suggestion.flags,
                    training_gap=training_gap,
                )
            )
    return result


def share(part: int, whole: int) -> str:
    return f"{round(100 * part / whole)}%" if whole else "—"


def totals(rows: list[Comparison]) -> list[str]:
    n = len(rows)
    same = sum(r.suggested == r.done for r in rows)
    near = sum(abs(r.suggested - r.done) <= r.step for r in rows)
    bolder = sum(r.suggested > r.done for r in rows)
    return [str(n), share(same, n), share(near, n), share(bolder, n), share(n - same - bolder, n)]


def table(title: str, groups: dict[str, list[Comparison]]) -> list[str]:
    head = [title, "сравнений", "совпало", "в пределах шага", "движок смелее", "осторожнее"]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for name, rows in groups.items():
        lines.append("| " + " | ".join([name, *totals(rows)]) + " |")
    return lines


def group(rows: list[Comparison], key: Callable[[Comparison], str]) -> dict[str, list[Comparison]]:
    groups: dict[str, list[Comparison]] = defaultdict(list)
    for row in rows:
        groups[key(row)].append(row)
    return dict(sorted(groups.items(), key=lambda item: -len(item[1])))


def break_lines(rows: list[Comparison]) -> list[str]:
    after = [r for r in rows if r.days_off >= LONG_BREAK_DAYS and r.done]
    ratios = [float(r.done / r.suggested) for r in after if r.suggested > 0]
    heavier = sum(r.done > r.suggested for r in after)
    lighter = sum(r.done < r.suggested for r in after)
    real = sum(r.training_gap >= LONG_BREAK_DAYS for r in after)
    return [
        f"Возвращений к упражнению после {LONG_BREAK_DAYS}+ дней: {len(after)}.",
        f"Из них после настоящего перерыва в тренировках: {real}; в остальных {len(after) - real} "
        "ты тренировался, но это упражнение не делал.",
        f"Ты взял тяжелее совета: {heavier}, легче: {lighter}, ровно: "
        f"{len(after) - heavier - lighter}.",
        f"Медиана «сделано / совет»: {median(ratios):.2f}." if ratios else "",
    ]


def break_variants(
    sessions: dict[str, list[Session]], config: EngineConfig
) -> dict[str, list[Comparison]]:
    return {
        "по мышце (принято)": compare(sessions, config),
        "по упражнению": compare(sessions, config, by_muscle=False),
        "без правила перерыва": compare(sessions, replace(config, break_days=10**6)),
    }


def main() -> None:
    sessions = load_sessions(Path(sys.argv[1]))
    config = EngineConfig()
    rows = compare(sessions, config)
    days = training_days(sessions)
    breaks = [(b - a).days for a, b in pairwise(days) if (b - a).days >= LONG_BREAK_DAYS]

    variants = {
        "принято: 8–12": config,
        "изолирующие 12–15": replace(config, isolation_reps=(12, 15)),
        "все 6–12": replace(config, isolation_reps=(6, 12), compound_reps=(6, 12)),
    }
    report = [
        "# Прогон движка по истории",
        "",
        f"Тренировок: {len(days)}, перерывов от {LONG_BREAK_DAYS} дней: {len(breaks)}.",
        "",
        "## Варианты диапазонов",
        "",
        *table("вариант", {name: compare(sessions, c) for name, c in variants.items()}),
        "",
        "## Когда считать перерывом",
        "",
        *table("вариант", break_variants(sessions, config)),
        "",
        "## По схеме",
        "",
        *table("схема", group(rows, lambda r: r.scheme)),
        "",
        "## После перерывов",
        "",
        *break_lines(rows),
        "",
        "## По упражнениям",
        "",
        *table("упражнение", group(rows, lambda r: r.exercise)),
        "",
    ]
    text = "\n".join(report)
    if len(sys.argv) > 2:
        Path(sys.argv[2]).parent.mkdir(parents=True, exist_ok=True)
        Path(sys.argv[2]).write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()

"""Run the engine over a FitNotes export and compare each suggestion with what was done.

Usage, from backend/: python scripts/history_report.py <export.csv> [<report.md>]
Needs no database: exercise properties come from the seeded library file.
Runs on the code of main as well, to compare: what main does not have is left out.
"""

import json
import sys
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, fields, replace
from datetime import date
from decimal import Decimal
from inspect import signature
from itertools import pairwise
from pathlib import Path
from statistics import median

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.application.services.fitnotes import parse_fitnotes  # noqa: E402
from app.domain.services import schedule  # noqa: E402
from app.domain.services.search_text import normalize_search_text  # noqa: E402
from app.engine import rules  # noqa: E402
from app.engine import sets as engine_sets  # noqa: E402
from app.engine.config import EngineConfig  # noqa: E402
from app.engine.sets import judged_sets, working_weight  # noqa: E402
from app.engine.suggest import default_target, suggest  # noqa: E402
from app.engine.types import Facts, Flag, Kind, Session, SetFact  # noqa: E402

LONG_BREAK_DAYS = 14
FACT_FIELDS = {f.name for f in fields(Facts)}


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
    false_limit: bool  # "at the limit" although something was left in reserve
    negative_added: bool
    day: date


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


def personal_before(
    sessions: dict[str, list[Session]],
    loaded: dict[str, tuple[date, ...]],
    day: date,
    config: EngineConfig,
) -> object:
    """The personal correction of breaks as it would have been known on that day."""
    past = [
        rules.PastExercise(  # type: ignore[attr-defined]
            tuple(s for s in history if s.day < day), loaded[name]
        )
        for name, history in sessions.items()
    ]
    return rules.personal_break_share(past, (), config)


def pause_questions(days: list[date], config: EngineConfig) -> int:
    """In how many workouts the user would have been asked why they were away."""
    asked = 0
    for index in range(1, len(days)):
        if hasattr(schedule, "long_pause"):
            asked += schedule.long_pause(days[:index], days[index], config)
        else:
            away = (days[index] - days[index - 1]).days
            asked += away >= config.short_break_days  # type: ignore[attr-defined]
    return asked


def count_cycles(rows: list[Comparison]) -> int:
    """Exercises told B twice after A, each B ending short of the range."""
    by_exercise = group(rows, lambda r: r.exercise).values()
    found = 0
    for items in by_exercise:
        items = sorted(items, key=lambda r: r.day)
        for a, b, c, d in zip(items, items[1:], items[2:], items[3:], strict=False):
            failed = all(r.done == r.suggested and r.first_reps < r.reps_low for r in (b, d))
            if a.suggested == c.suggested < b.suggested == d.suggested and failed:
                found += 1
                break
    return found


def goal_lines(rows: list[Comparison], config: EngineConfig, days: list[date]) -> list[str]:
    """The metrics of the specification of the experimental branch, section 12.1."""
    n, same, near, bolder, cautious = totals(rows)
    after = [r for r in rows if r.days_off >= LONG_BREAK_DAYS and r.done and r.suggested > 0]
    flagged = share(sum(r.after_break for r in rows), len(rows))
    return [
        "| метрика | значение |",
        "|---|---|",
        f"| сравнений | {n} |",
        f"| совпало | {same} |",
        f"| в пределах шага | {near} |",
        f"| движок осторожнее | {cautious} |",
        f"| движок смелее | {bolder} |",
        f"| возвраты 14+: медиана сделано/совет | "
        f"{median(float(r.done / r.suggested) for r in after):.2f} |",
        f"| флаг «после перерыва» | {flagged} |",
        f"| вопрос о паузе, тренировок из {len(days)} | {pause_questions(days, config)} |",
        f"| limit_reached при запасе | {sum(r.false_limit for r in rows)} |",
        f"| отрицательный вес при «доп.» | {sum(r.negative_added for r in rows)} |",
        f"| упражнений с циклом A-B-A-B | {count_cycles(rows)} |",
    ]


def compare(
    sessions: dict[str, list[Session]],
    config: EngineConfig,
    by_muscle: bool = True,
) -> list[Comparison]:
    """Without `by_muscle` a break is counted per exercise, however the muscles were loaded."""
    library = load_library()
    days = training_days(sessions)
    result = []
    loaded = {
        name: loading_days(sessions, library, library[normalize_search_text(name)])
        for name in sessions
    }
    known: dict[date, object] = {}
    for name, history in sessions.items():
        exercise = library[normalize_search_text(name)]
        step = Decimal(str(exercise["step"]))
        for index in range(1, len(history)):
            past, now = tuple(history[:index]), history[index]
            target = default_target(past, bool(exercise["is_compound"]), None, config)
            between = [d for d in days if past[-1].day <= d <= now.day]
            training_gap = max((b - a).days for a, b in pairwise(between))
            extra: dict[str, object] = {"muscle_days": loaded[name] if by_muscle else ()}
            if "weight_type" in FACT_FIELDS:
                extra["weight_type"] = exercise["weight_type"]
            if "personal_break" in FACT_FIELDS:
                if now.day not in known:
                    known[now.day] = personal_before(sessions, loaded, now.day, config)
                extra["personal_break"] = known[now.day]
            used = step
            stack = exercise["equipment"] in ("machine", "cable")
            observe = getattr(engine_sets, "observed_step", None)  # main does not have it
            if observe and stack and exercise["weight_type"] == "total":
                used = observe(past, step)
            facts = Facts(past, target, used, now.day, **extra)  # type: ignore[arg-type]
            suggestion = suggest(facts, config)
            # The code of main picks the working weight without the range.
            low = (target.reps_low,) if "reps_low" in signature(working_weight).parameters else ()
            assert suggestion.weight is not None
            result.append(
                Comparison(
                    exercise=str(exercise["name_ru"]),
                    days_off=(now.day - past[-1].day).days,
                    suggested=suggestion.weight,
                    done=working_weight(now, target.scheme, *low),
                    step=step,
                    first_reps=judged_sets(now, target.scheme, *low)[0].reps,
                    reps_low=target.reps_low,
                    scheme=target.scheme,
                    after_break=Flag.AFTER_BREAK in suggestion.flags,
                    training_gap=training_gap,
                    false_limit=any(r.code == "limit_reached" for r in suggestion.reasons)
                    and any(
                        s.reps_in_reserve != 0 for s in judged_sets(past[-1], target.scheme, *low)
                    ),
                    negative_added=exercise["weight_type"] == "added" and suggestion.weight < 0,
                    day=now.day,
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
        "## Метрики 12.1",
        "",
        *goal_lines(rows, config, days),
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

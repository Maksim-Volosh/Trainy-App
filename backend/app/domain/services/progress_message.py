from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from html import escape

from app.domain.services.bot_texts import PROGRESS_MESSAGE, PROGRESS_STATUS, UNIT_WORD, pick

# More exercises than this do not read as a message.
_MOST = 8
_ORDER = ("decline", "plateau", "holding", "slow", "growing")  # from the worst to the best
_GROUPS = ("better", "steady", "worse", "first", "unclear")
_ARROWS = {"better": "⬆️", "worse": "⬇️"}
POUNDS_PER_KG = Decimal("2.20462")


@dataclass(frozen=True)
class ProgressLine:
    name: str
    before: str  # the values of the status
    after: str
    level_before: Decimal | None = None  # kilograms for one repetition
    level_after: Decimal | None = None
    steady: str | None = None  # "up" or "flat": worse by the best set only


def _number(kg: Decimal, unit: str, language: str) -> str:
    value = kg * POUNDS_PER_KG if unit == "lb" else kg
    rounded = value.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    text = str(rounded).removesuffix(".0")
    return text if language == "en" else text.replace(".", ",")


def _group(change: ProgressLine) -> str:
    if change.before == "low_data":
        return "first"
    if change.after == "low_data":
        return "unclear"
    if _ORDER.index(change.after) > _ORDER.index(change.before):
        return "better"
    return "steady" if change.steady else "worse"


def _level(change: ProgressLine, group: str, language: str, unit: str) -> str | None:
    """The level, when it moved the way the status did: otherwise the two would argue."""
    before, after = change.level_before, change.level_after
    if before is None or after is None or (after > before) != (group == "better"):
        return None
    start, end = _number(before, unit, language), _number(after, unit, language)
    if start == end:
        return None
    unit_word = pick(UNIT_WORD, language).get(unit, unit)
    text = pick(PROGRESS_MESSAGE, language)["level"]
    return text.format(start=start, end=end, unit=unit_word)


def _item(change: ProgressLine, group: str, language: str, unit: str) -> str:
    words = pick(PROGRESS_STATUS, language)
    lines = [f"<b>{escape(change.name, quote=False)}</b>"]
    if group == "first":
        lines.append(words[change.after])
    elif group == "steady":
        kept = pick(PROGRESS_MESSAGE, language)[f"steady_{change.steady}"]
        lines.append(f"{words[change.before]} → {words[change.after]} · {kept}")
    elif group in _ARROWS:
        lines.append(f"{_ARROWS[group]} {words[change.before]} → {words[change.after]}")
        level = _level(change, group, language, unit)
        if level is not None:
            lines.append(level)
    return "\n".join(lines)


def progress_message(changes: list[ProgressLine], language: str, unit: str = "kg") -> str | None:
    """The exercises whose status changed, the better ones first, as HTML; None when empty."""
    if not changes:
        return None
    words = pick(PROGRESS_MESSAGE, language)
    grouped = sorted(((_group(c), c) for c in changes), key=lambda pair: _GROUPS.index(pair[0]))
    shown = grouped[:_MOST]
    blocks = [words["title"]]
    for group in _GROUPS:
        items = [_item(c, group, language, unit) for g, c in shown if g == group]
        if items:
            blocks += [words[group], *items]
    if len(grouped) > len(shown):
        blocks.append(words["more"].format(rest=len(grouped) - len(shown)))
    if any(group == "worse" for group, _ in grouped):
        blocks.append(words["calm"])
    return "\n\n".join(blocks)

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from app.domain.services.bot_texts import (
    PROGRESS_LEVEL,
    PROGRESS_LINE,
    PROGRESS_NEW,
    PROGRESS_OFF_PLATEAU,
    PROGRESS_STATUS,
    PROGRESS_TITLE,
    UNIT_WORD,
    pick,
)

# More lines than this do not read as a message.
_MOST = 8
POUNDS_PER_KG = Decimal("2.20462")


@dataclass(frozen=True)
class ProgressLine:
    name: str
    before: str  # the values of the status
    after: str
    level_before: Decimal | None = None  # kilograms for one repetition
    level_after: Decimal | None = None


def _number(kg: Decimal, unit: str, language: str) -> str:
    value = kg * POUNDS_PER_KG if unit == "lb" else kg
    rounded = value.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    text = str(rounded).removesuffix(".0")
    return text if language == "en" else text.replace(".", ",")


def _line(change: ProgressLine, language: str, unit: str) -> str:
    words = pick(PROGRESS_STATUS, language)
    if change.before == "low_data":
        return pick(PROGRESS_NEW, language).format(name=change.name, after=words[change.after])
    unit_word = pick(UNIT_WORD, language).get(unit, unit)
    before, after = change.level_before, change.level_after
    start = None if before is None else _number(before, unit, language)
    end = None if after is None else _number(after, unit, language)
    moved = start is not None and end is not None and start != end
    rose = moved and before is not None and after is not None and after > before
    if rose and change.before == "plateau" and change.after == "holding":
        return pick(PROGRESS_OFF_PLATEAU, language).format(
            name=change.name, start=start, end=end, unit=unit_word
        )
    line = pick(PROGRESS_LINE, language).format(
        name=change.name, before=words[change.before], after=words[change.after]
    )
    if moved:
        line += pick(PROGRESS_LEVEL, language).format(start=start, end=end, unit=unit_word)
    return line


def progress_message(changes: list[ProgressLine], language: str, unit: str = "kg") -> str | None:
    """The lines of the exercises whose status changed; None when empty."""
    if not changes:
        return None
    lines = [_line(change, language, unit) for change in changes[:_MOST]]
    return "\n".join([pick(PROGRESS_TITLE, language), *(f"• {line}" for line in lines)])

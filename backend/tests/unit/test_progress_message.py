from decimal import Decimal

import pytest

from app.domain.services.progress_message import ProgressLine, progress_message


def told(*changes: ProgressLine, language: str = "ru", unit: str = "kg") -> list[str]:
    """The blocks of the message: there is an empty line between them."""
    text = progress_message(list(changes), language, unit)
    assert text is not None
    return text.split("\n\n")


def test_nothing_changed_nothing_to_say() -> None:
    assert progress_message([], "ru") is None


def test_the_better_ones_come_first_and_the_dip_is_told_calmly() -> None:
    assert told(
        ProgressLine("Жим", "slow", "plateau"),
        ProgressLine("Бицепс", "plateau", "holding", Decimal("40.8"), Decimal(42)),
        ProgressLine("Тяга", "low_data", "growing"),
    ) == [
        "📊 <b>Прогресс после тренировки</b>",
        "🟢 <b>Стало лучше</b>",
        "<b>Бицепс</b>\n⬆️ плато → держится\nуровень 40,8 → 42 кг на один раз",
        "🟡 <b>Немного просело</b>",
        "<b>Жим</b>\n⬇️ рост → плато",
        "🎉 <b>Первый разбор готов</b>",
        "<b>Тяга</b>\nуверенный рост",
        "Так бывает у всех: одна тренировка ничего не решает 🤝",
    ]


@pytest.mark.parametrize(
    ("before", "after", "arrow"),
    [
        ("decline", "plateau", "⬆️"),
        ("holding", "slow", "⬆️"),
        ("slow", "growing", "⬆️"),
        ("growing", "slow", "⬇️"),
        ("holding", "plateau", "⬇️"),
        ("plateau", "decline", "⬇️"),
    ],
)
def test_every_change_says_whether_it_is_better(before: str, after: str, arrow: str) -> None:
    assert arrow in told(ProgressLine("Жим", before, after))[2]


def test_good_news_only_has_no_consolation() -> None:
    assert "🤝" not in told(ProgressLine("Жим", "holding", "slow"))[-1]


def test_too_little_data_again_is_neither_better_nor_worse() -> None:
    assert told(ProgressLine("Жим", "plateau", "low_data"))[1:] == [
        "⚪ <b>Пока мало данных</b>",
        "<b>Жим</b>",
    ]


def test_the_message_stays_short_and_says_how_many_are_left() -> None:
    blocks = told(*(ProgressLine(f"E{n}", "growing", "holding") for n in range(20)))
    assert sum("⬇️" in block for block in blocks) == 8
    assert "И ещё 12 — в приложении." in blocks


def test_the_level_is_in_the_chosen_unit() -> None:
    line = ProgressLine("Bench", "holding", "decline", Decimal(100), Decimal(90))
    assert told(line, language="en", unit="lb")[2] == (
        "<b>Bench</b>\n⬇️ holding → declining\nlevel 220.5 → 198.4 lb for one rep"
    )


def test_a_level_that_moved_the_other_way_is_left_out() -> None:
    line = ProgressLine("Жим", "growing", "holding", Decimal(80), Decimal(81))
    assert told(line)[2] == "<b>Жим</b>\n⬇️ уверенный рост → держится"


def test_a_name_with_marks_does_not_break_the_message() -> None:
    assert (
        "<b>Жим &lt;узкий&gt; &amp; быстрый</b>"
        in told(ProgressLine("Жим <узкий> & быстрый", "slow", "growing"))[2]
    )

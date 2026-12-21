from decimal import Decimal

from app.domain.services.progress_message import ProgressLine, progress_message


def test_nothing_changed_nothing_to_say() -> None:
    assert progress_message([], "ru") is None


def test_a_change_is_told_in_the_words_of_the_user() -> None:
    text = progress_message([ProgressLine("Жим", "growing", "plateau")], "ru")
    assert text is not None
    assert "Жим: уверенный рост → плато" in text
    assert "Bench: confident growth → plateau" in (
        progress_message([ProgressLine("Bench", "growing", "plateau")], "en") or ""
    )


def test_first_data_is_told_differently() -> None:
    text = progress_message([ProgressLine("Squat", "low_data", "growing")], "en")
    assert text is not None
    assert "Squat: the first review is ready, confident growth" in text


def test_the_message_stays_short() -> None:
    lines = [ProgressLine(f"E{n}", "growing", "holding") for n in range(20)]
    text = progress_message(lines, "ru")
    assert text is not None
    assert text.count("•") == 8


def test_off_a_plateau_with_a_higher_level_says_the_numbers() -> None:
    line = ProgressLine(
        "Подъём штанги на бицепс", "plateau", "holding", Decimal("40.8"), Decimal(42)
    )

    text = progress_message([line], "ru")

    assert text is not None
    assert "было плато, теперь держится — уровень вырос с 40,8 до 42 кг" in text


def test_another_change_names_the_level_in_the_chosen_unit() -> None:
    line = ProgressLine("Bench", "holding", "decline", Decimal(100), Decimal(90))

    text = progress_message([line], "en", "lb")

    assert text is not None
    assert "Bench: holding → declining (level 220.5 → 198.4 lb for one rep)" in text

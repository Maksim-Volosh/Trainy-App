from app.domain.services.progress_message import progress_message


def test_nothing_changed_nothing_to_say() -> None:
    assert progress_message([], "ru") is None


def test_a_change_is_told_in_the_words_of_the_user() -> None:
    text = progress_message([("Жим", "growing", "plateau")], "ru")
    assert text is not None
    assert "Жим: растёт → стоит на месте" in text
    assert "Bench: growing → stuck" in (
        progress_message([("Bench", "growing", "plateau")], "en") or ""
    )


def test_first_data_is_told_differently() -> None:
    text = progress_message([("Squat", "low_data", "growing")], "en")
    assert text is not None
    assert "Squat: now it shows, growing" in text


def test_the_message_stays_short() -> None:
    text = progress_message([(f"E{n}", "growing", "holding") for n in range(20)], "ru")
    assert text is not None
    assert text.count("•") == 8

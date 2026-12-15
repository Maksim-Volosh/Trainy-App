from datetime import date
from decimal import Decimal

import pytest

from app.application.services.import_files import parse_import_file
from app.domain.exceptions import InvalidImportFileError

HEVY = (
    '"title","start_time","end_time","description","exercise_title","superset_id",'
    '"exercise_notes","set_index","set_type","weight_kg","reps","distance_km",'
    '"duration_seconds","rpe"\n'
    '"Back","14 Oct 2025, 08:15","14 Oct 2025, 09:13","","Warm Up",,"",0,"normal",,,,3,\n'
    '"Back","14 Oct 2025, 08:15","14 Oct 2025, 09:13","","Lat Pulldown (Machine)",,"",0,'
    '"normal",80,15,,,\n'
    '"Back","14 Oct 2025, 08:15","14 Oct 2025, 09:13","","Row",,"slow",0,"warmup",60,12,,,\n'
    '"Back","14 Oct 2025, 08:15","14 Oct 2025, 09:13","","Row",,"slow",1,"failure",80,14,,,\n'
)
LIFTA = (
    "Title,Date,Duration,Exercise,Superset id,Weight,Reps,Distance,Time,Set Type\n"
    "My workout,2026-12-08 15:50:24,02:27:22,Bench Press,,20.000,12,,,NORMAL_SET\n"
    "My workout,2026-12-08 15:50:24,02:27:22,Bench Press,,10.000,12,,,WARMUP_SET\n"
    "My workout,2026-12-08 15:50:24,02:27:22,Plank,,,,,60,NORMAL_SET\n"
)
FITNOTES = (
    "Date,Exercise,Category,Weight,Weight Unit,Reps,Comment\n2026-01-02,Curl,Biceps,10,kg,8,\n"
)


def test_reads_hevy_without_warmups_and_timers() -> None:
    parsed = parse_import_file(HEVY)
    assert [(s.exercise_name, s.weight_kg, s.reps) for s in parsed.sets] == [
        ("Lat Pulldown (Machine)", Decimal("80"), 15),
        ("Row", Decimal("80"), 14),
    ]
    assert parsed.sets[0].performed_on == date(2025, 10, 14)
    assert parsed.sets[1].comment == "slow"
    assert parsed.skipped_lines == 2


def test_reads_lifta_without_warmups_and_timers() -> None:
    parsed = parse_import_file(LIFTA)
    assert [(s.exercise_name, s.weight_kg, s.reps) for s in parsed.sets] == [
        ("Bench Press", Decimal("20"), 12)
    ]
    assert parsed.sets[0].performed_on == date(2026, 12, 8)
    assert parsed.skipped_lines == 2


def test_still_reads_fitnotes() -> None:
    assert parse_import_file(FITNOTES).sets[0].exercise_name == "Curl"


@pytest.mark.parametrize("content", ["a,b\n1,2\n", HEVY.splitlines()[0] + "\n"])
def test_rejects_a_file_of_no_known_app(content: str) -> None:
    with pytest.raises(InvalidImportFileError):
        parse_import_file(content)


def test_guesses_an_english_name_from_another_app_by_its_words() -> None:
    from types import SimpleNamespace
    from typing import Any, cast

    from app.domain.services.exercise_matching import find_similar_by_words

    library = cast(Any, [SimpleNamespace(id=1, name_en="Barbell Incline Bench Press", synonyms=())])
    assert find_similar_by_words("Barbell Incline Bench Press - Medium", library) is not None
    assert find_similar_by_words("Cable Standing Wrist Curl", library) is None

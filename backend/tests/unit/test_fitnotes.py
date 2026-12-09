from datetime import date
from decimal import Decimal

import pytest

from app.application.services.fitnotes import parse_fitnotes
from app.domain.exceptions import InvalidImportFileError

HEADER = "Date,Exercise,Category,Weight,Weight Unit,Reps,Distance,Distance Unit,Time,Comment\n"


def test_parses_sets_and_converts_pounds() -> None:
    parsed = parse_fitnotes(
        "﻿" + HEADER + "2024-11-05,Curl,Biceps,100,lbs,8,,,,отказ\n"
        "2024-11-05,Running,Cardio,,,,5,km,00:30:00,\n"
    )

    (line,) = parsed.sets
    assert (line.performed_on, line.weight_kg, line.reps) == (
        date(2024, 11, 5),
        Decimal("45.36"),
        8,
    )
    assert line.comment == "отказ"
    assert parsed.skipped_lines == 1


@pytest.mark.parametrize(
    "content",
    [
        "",
        "a,b\n1,2\n",
        HEADER,
        HEADER + "yesterday,Curl,Biceps,10,kgs,8,,,,\n",
        HEADER + "2024-11-05,Curl,Biceps,NaN,kgs,8,,,,\n",
        HEADER + "2024-11-05,Curl,Biceps,10,kgs,-1,,,,\n",
        HEADER + "2024-11-05,,Biceps,10,kgs,8,,,,\n",
        HEADER + "2024-11-05\n",
    ],
)
def test_rejects_other_files(content: str) -> None:
    with pytest.raises(InvalidImportFileError):
        parse_fitnotes(content)

"""Workout files of the apps people come from: FitNotes, Hevy and Lifta.

The format is told by the header of the file, so the user never has to say which app it is.
"""

import csv
import io
from collections.abc import Callable
from datetime import date
from decimal import Decimal, InvalidOperation

from app.application.services.fitnotes import parse_fitnotes
from app.domain.entities.imports import FileSet, ParsedFile
from app.domain.exceptions import InvalidImportFileError

_HEVY = {"title", "start_time", "exercise_title", "set_type", "reps"}
_LIFTA = {"Title", "Date", "Exercise", "Set Type", "Weight", "Reps"}
_KG_PER_POUND = Decimal("0.45359237")
_MAX_WEIGHT = Decimal("2000")
_MAX_REPS = 1000
_MAX_NAME = 120
_MONTHS = {
    name: number
    for number, name in enumerate(
        ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1
    )
}


def _make_set(
    day: date, name: str, weight: Decimal, reps: int, comment: str | None = None
) -> FileSet:
    name = name.strip()
    if not (abs(weight) <= _MAX_WEIGHT and 0 <= reps <= _MAX_REPS and 0 < len(name) <= _MAX_NAME):
        raise InvalidImportFileError
    return FileSet(
        performed_on=day,
        exercise_name=name,
        category="",
        weight_kg=weight.quantize(Decimal("0.01")),
        reps=reps,
        comment=(comment or "").strip() or None,
    )


def _hevy_day(text: str) -> date:
    """`14 Oct 2025, 08:15`; the month names are English whatever the locale."""
    day, month, year = text.split(",")[0].split()
    return date(int(year), _MONTHS[month[:3].lower()], int(day))


def _parse_hevy(rows: list[dict[str, str]], fields: set[str]) -> ParsedFile:
    pounds = "weight_kg" not in fields and "weight_lbs" in fields
    sets, skipped = [], 0
    for row in rows:
        # Warm-ups are not training volume; a line without repetitions is a timer or cardio.
        if row["set_type"] == "warmup" or not row["reps"]:
            skipped += 1
            continue
        weight = Decimal(row["weight_lbs" if pounds else "weight_kg"] or "0")
        sets.append(
            _make_set(
                _hevy_day(row["start_time"]),
                row["exercise_title"],
                weight * _KG_PER_POUND if pounds else weight,
                int(row["reps"]),
                row.get("exercise_notes"),
            )
        )
    return ParsedFile(sets=tuple(sets), skipped_lines=skipped)


def _parse_lifta(rows: list[dict[str, str]], fields: set[str]) -> ParsedFile:
    sets, skipped = [], 0
    for row in rows:
        if "WARM" in row["Set Type"].upper() or not row["Reps"]:
            skipped += 1
            continue
        sets.append(
            _make_set(
                date.fromisoformat(row["Date"][:10]),
                row["Exercise"],
                Decimal(row["Weight"] or "0"),
                int(row["Reps"]),
            )
        )
    return ParsedFile(sets=tuple(sets), skipped_lines=skipped)


def parse_import_file(content: str) -> ParsedFile:
    text = content.removeprefix("﻿")
    reader = csv.DictReader(io.StringIO(text), restval="")
    fields = set(reader.fieldnames or ())
    parser: Callable[[list[dict[str, str]], set[str]], ParsedFile]
    if fields >= _HEVY:
        parser = _parse_hevy
    elif fields >= _LIFTA:
        parser = _parse_lifta
    else:
        return parse_fitnotes(text)
    try:
        parsed = parser(list(reader), fields)
    except (ValueError, KeyError, InvalidOperation, csv.Error) as error:
        raise InvalidImportFileError from error
    if not parsed.sets:
        raise InvalidImportFileError
    return parsed

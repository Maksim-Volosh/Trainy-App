import csv
import io
from datetime import date
from decimal import Decimal, InvalidOperation

from app.domain.entities.imports import FileSet, ParsedFile
from app.domain.exceptions import InvalidImportFileError

_COLUMNS = {"Date", "Exercise", "Category", "Weight", "Weight Unit", "Reps", "Comment"}
_KG_PER_POUND = Decimal("0.45359237")
_MAX_WEIGHT = Decimal("2000")
_MAX_REPS = 1000
_MAX_NAME = 120


def _parse_line(line: dict[str, str]) -> FileSet:
    weight = Decimal(line["Weight"] or "0")
    if line["Weight Unit"].lower().startswith("lb"):
        weight *= _KG_PER_POUND
    reps = int(line["Reps"])
    name = line["Exercise"].strip()
    if not (abs(weight) <= _MAX_WEIGHT and 0 <= reps <= _MAX_REPS and 0 < len(name) <= _MAX_NAME):
        raise InvalidImportFileError
    return FileSet(
        performed_on=date.fromisoformat(line["Date"]),
        exercise_name=name,
        category=line["Category"].strip(),
        weight_kg=weight.quantize(Decimal("0.01")),
        reps=reps,
        comment=line["Comment"].strip() or None,
    )


def parse_fitnotes(content: str) -> ParsedFile:
    reader = csv.DictReader(io.StringIO(content.removeprefix("﻿")), restval="")
    try:
        if not set(reader.fieldnames or ()) >= _COLUMNS:
            raise InvalidImportFileError
        sets: list[FileSet] = []
        skipped = 0
        for line in reader:
            if not line["Reps"]:
                skipped += 1
                continue
            sets.append(_parse_line(line))
    except (ValueError, InvalidOperation, csv.Error) as error:
        raise InvalidImportFileError from error
    if not sets:
        raise InvalidImportFileError
    return ParsedFile(sets=tuple(sets), skipped_lines=skipped)

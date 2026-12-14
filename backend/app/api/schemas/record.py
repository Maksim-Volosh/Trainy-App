from datetime import date

from pydantic import BaseModel

from app.engine.records import Record, RecordColor, RecordKind


class RecordData(BaseModel):
    color: RecordColor
    kinds: list[RecordKind]
    form_returned: bool
    # After a break (blue cup, check mark): why it counts as one.
    break_days: int | None = None
    break_from: date | None = None
    # The best result before the break, for the check mark.
    best_weight: float | None = None
    best_reps: int | None = None


def map_record(record: Record | None) -> RecordData | None:
    if record is None:
        return None
    return RecordData(
        color=record.color,
        kinds=list(record.kinds),
        form_returned=record.form_returned,
        break_days=record.break_days,
        break_from=record.break_from,
        best_weight=None if record.best_weight is None else float(record.best_weight),
        best_reps=record.best_reps,
    )

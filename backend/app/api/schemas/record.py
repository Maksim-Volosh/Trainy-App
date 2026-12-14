from datetime import date

from pydantic import BaseModel

from app.engine.records import Record, RecordColor, RecordKind


class RecordData(BaseModel):
    color: RecordColor
    kinds: list[RecordKind]
    form_returned: bool
    # After a break (blue cup, check mark): why it counts as one.
    break_days: int | None = None
    returned_on: date | None = None
    last_before: date | None = None
    # The best result before the break, for the check mark.
    best_weight: float | None = None
    best_reps: int | None = None
    # What it beat: the best weight, the best repetitions at this weight, the best estimate.
    before_weight: float | None = None
    before_reps: int | None = None
    before_estimate: float | None = None


def map_record(record: Record | None) -> RecordData | None:
    if record is None:
        return None
    return RecordData(
        color=record.color,
        kinds=list(record.kinds),
        form_returned=record.form_returned,
        break_days=record.break_days,
        returned_on=record.returned_on,
        last_before=record.last_before,
        best_weight=None if record.best_weight is None else float(record.best_weight),
        best_reps=record.best_reps,
        before_weight=None if record.before_weight is None else float(record.before_weight),
        before_reps=record.before_reps,
        before_estimate=(
            None if record.before_estimate is None else round(float(record.before_estimate), 1)
        ),
    )

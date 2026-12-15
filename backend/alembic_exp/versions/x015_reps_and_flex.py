"""exercises done by repetitions only, or by repetitions or time; a set knows its reps are seconds

Revision ID: x015
Revises: x014

Library exercises are sorted by rules, anything else the owner finds wrong is changed by hand.
"""

import sqlalchemy as sa

from alembic import op

revision: str = "x015"
down_revision: str | None = "x014"
branch_labels: str | None = None
depends_on: str | None = None

# Only library exercises that were recorded with weight and reps (the usual) are moved.
BASE = "owner_id IS NULL AND record_type = 'weighted'"
BODY = "equipment IN ('bodyweight', 'other')"
BALL = "(name_ru ~* 'фитбол|BOSU|мяч')"

# (record type, condition), the first that matches wins.
RULES: list[tuple[str, str]] = [
    # a hold on a wall or in a squat is only time
    ("time", "name_ru = 'Изометрические приседания пистолетиком под 90 градусов'"),
    # weights stay with the exercises that can be loaded
    ("weighted", "name_ru IN ('Русские скручивания с гантелью', 'Ролик для запястий')"),
    # planks that move, the ball, bridges, the superman: by repetitions or by time
    (
        "flex",
        f"""{BODY} AND (
            (primary_muscles[1] = 'abs' AND (name_ru ~* 'планка' OR {BALL}))
            OR primary_muscles[1] = 'glutes'
            OR name_ru IN ('Супермен', 'Поочередный подъем противоположных рук и ног лежа')
        )""",
    ),
    # the rest of the abs, the legs with no weight, push-ups on the knees: repetitions only
    (
        "reps",
        f"""{BODY} AND (
            primary_muscles[1] = 'abs'
            OR (equipment = 'bodyweight' AND primary_muscles[1] IN ('quadriceps', 'calves'))
            OR name_ru IN ('Отжимания на коленях', 'Скручивания с прямыми руками')
        )""",
    ),
]


def upgrade() -> None:
    op.add_column("sets", sa.Column("timed", sa.Boolean, nullable=False, server_default="false"))
    bind = op.get_bind()
    for record_type, condition in RULES:
        if record_type == "weighted":
            # keep as they are, but stop the next rules from taking them
            bind.execute(
                sa.text(f"UPDATE exercises SET record_type = 'weighted' WHERE {condition}")
            )
            continue
        bind.execute(
            sa.text(
                f"UPDATE exercises SET record_type = :kind "
                f"WHERE {BASE} AND name_ru NOT IN "
                "('Русские скручивания с гантелью', 'Ролик для запястий') "
                f"AND ({condition})"
            ),
            {"kind": record_type},
        )


def downgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "UPDATE exercises SET record_type = 'weighted' WHERE record_type IN ('reps', 'flex')"
        )
    )
    op.drop_column("sets", "timed")

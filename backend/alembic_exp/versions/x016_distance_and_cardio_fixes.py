"""which cardio exercises are written with kilometres, and exercises that were not cardio

Revision ID: x016
Revises: x015
"""

import sqlalchemy as sa

from alembic import op

revision: str = "x016"
down_revision: str | None = "x015"
branch_labels: str | None = None
depends_on: str | None = None

WITH_DISTANCE = [
    "Бег на беговой дорожке",
    "Ходьба на беговой дорожке",
    "Велотренажер",
    "Горизонтальный велотренажер",
    "Упражнение на ручном велотренажере",
    "Гребля на гребном тренажере",
    "Лыжный эргометр",
    "Эллиптический тренажер",
    "Ходьба на эллиптическом тренажере",
]
# Done by repetitions or by time: they only looked like cardio.
TO_FLEX = ["Берпи с прыжками в стороны", "Велосипед лежа"]
# Only the time counts.
TO_TIME = ["Прыжки «звездочка»", "Прыжки на скакалке", "Упражнения с канатами"]


def upgrade() -> None:
    op.add_column(
        "exercises", sa.Column("has_distance", sa.Boolean, nullable=False, server_default="false")
    )
    bind = op.get_bind()
    for kind, names in (("flex", TO_FLEX), ("time", TO_TIME)):
        for name in names:
            bind.execute(
                sa.text(
                    "UPDATE exercises SET record_type = :kind "
                    "WHERE owner_id IS NULL AND name_ru = :name AND record_type = 'cardio'"
                ),
                {"kind": kind, "name": name},
            )
    # A hinge with the own weight and no load at all: repetitions only.
    bind.execute(
        sa.text(
            "UPDATE exercises SET record_type = 'reps' "
            "WHERE owner_id IS NULL AND name_ru = 'Становая тяга с касанием голени' "
            "AND record_type = 'flex'"
        )
    )
    for name in WITH_DISTANCE:
        bind.execute(
            sa.text(
                "UPDATE exercises SET has_distance = true "
                "WHERE owner_id IS NULL AND name_ru = :name AND record_type = 'cardio'"
            ),
            {"name": name},
        )
    # Own cardio exercises made before keep the field they had.
    bind.execute(
        sa.text(
            "UPDATE exercises SET has_distance = true "
            "WHERE owner_id IS NOT NULL AND record_type = 'cardio'"
        )
    )


def downgrade() -> None:
    op.drop_column("exercises", "has_distance")

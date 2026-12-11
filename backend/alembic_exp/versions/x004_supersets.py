"""supersets: the group two paired exercises share

Revision ID: x004
Revises: x003
"""

import sqlalchemy as sa

from alembic import op

revision: str = "x004"
down_revision: str | None = "x003"
branch_labels: str | None = None
depends_on: str | None = None

_TABLES = ("workout_exercises", "program_exercises")


def upgrade() -> None:
    for table in _TABLES:
        op.add_column(table, sa.Column("superset_group", sa.SmallInteger, nullable=True))


def downgrade() -> None:
    for table in _TABLES:
        op.drop_column(table, "superset_group")

"""hardship: why an exercise was eased or cut short

Revision ID: x007
Revises: x006
"""

import sqlalchemy as sa

from alembic import op

revision: str = "x007"
down_revision: str | None = "x006"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.add_column("workout_exercises", sa.Column("hardship", sa.String(16), nullable=True))


def downgrade() -> None:
    op.drop_column("workout_exercises", "hardship")

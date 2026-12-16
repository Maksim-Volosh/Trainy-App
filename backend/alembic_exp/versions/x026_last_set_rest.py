"""more rest before the last set: the choice of the user for one exercise

Revision ID: x026
Revises: x025

Additive and nullable: `main` ignores the column; null follows the profile setting.
"""

import sqlalchemy as sa

from alembic import op

revision: str = "x026"
down_revision: str | None = "x025"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.add_column("exercise_settings", sa.Column("last_set_rest", sa.Boolean(), nullable=True))


def downgrade() -> None:
    op.drop_column("exercise_settings", "last_set_rest")

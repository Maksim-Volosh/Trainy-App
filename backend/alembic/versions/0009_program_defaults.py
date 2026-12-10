"""Program-wide targets, exercises with settings of their own, the way of progression.

Revision ID: 0009
Revises: 0008
"""

import sqlalchemy as sa

from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def _progression() -> sa.Column[str]:
    return sa.Column("progression", sa.String(16), nullable=False, server_default="reps")


def upgrade() -> None:
    op.add_column(
        "programs", sa.Column("scheme", sa.String(16), nullable=False, server_default="straight")
    )
    for name, value in (("sets", "3"), ("reps_low", "8"), ("reps_high", "12")):
        op.add_column(
            "programs", sa.Column(name, sa.Integer(), nullable=False, server_default=value)
        )
    op.add_column("programs", _progression())
    op.add_column("program_exercises", _progression())
    op.add_column(
        "program_exercises",
        sa.Column("custom", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    # What already differs from the new defaults was chosen by hand: keep it.
    op.execute(
        "UPDATE program_exercises SET custom = true "
        "WHERE scheme <> 'straight' OR sets <> 3 OR reps_low <> 8 OR reps_high <> 12"
    )
    op.add_column("workout_exercises", sa.Column("progression", sa.String(16)))


def downgrade() -> None:
    op.drop_column("workout_exercises", "progression")
    op.drop_column("program_exercises", "custom")
    op.drop_column("program_exercises", "progression")
    for name in ("progression", "reps_high", "reps_low", "sets", "scheme"):
        op.drop_column("programs", name)

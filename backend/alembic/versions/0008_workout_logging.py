"""Workout logging, rest messages, user settings and profile.

Revision ID: 0008
Revises: 0007
"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None

_WORKOUT_COLUMNS = (
    "program_day_id",
    "day_name",
    "feeling",
    "felt_easier",
    "note",
    "break_reason",
    "rest_ends_at",
    "rest_seconds",
    "rest_workout_exercise_id",
)
_PLAN_COLUMNS = (
    "scheme",
    "sets",
    "reps_low",
    "reps_high",
    "rest_seconds",
    "replaced_exercise_id",
    "replace_reason",
)


def upgrade() -> None:
    op.add_column("users", sa.Column("settings", postgresql.JSONB()))
    op.add_column("users", sa.Column("profile", postgresql.JSONB()))

    op.add_column("workouts", sa.Column("program_day_id", sa.Integer()))
    op.add_column("workouts", sa.Column("day_name", sa.String(80)))
    op.add_column("workouts", sa.Column("feeling", sa.SmallInteger()))
    op.add_column("workouts", sa.Column("felt_easier", sa.String(16)))
    op.add_column("workouts", sa.Column("note", sa.Text()))
    op.add_column("workouts", sa.Column("break_reason", sa.String(16)))
    op.add_column("workouts", sa.Column("rest_ends_at", sa.DateTime(timezone=True)))
    op.add_column("workouts", sa.Column("rest_seconds", sa.Integer()))
    op.add_column("workouts", sa.Column("rest_workout_exercise_id", sa.Integer()))
    op.create_foreign_key(
        "fk_workouts_program_day_id_program_days",
        "workouts",
        "program_days",
        ["program_day_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "uq_workouts_active",
        "workouts",
        ["user_id"],
        unique=True,
        postgresql_where=sa.text("finished_at IS NULL AND source <> 'import'"),
    )

    op.add_column("workout_exercises", sa.Column("scheme", sa.String(16)))
    op.add_column("workout_exercises", sa.Column("sets", sa.Integer()))
    op.add_column("workout_exercises", sa.Column("reps_low", sa.Integer()))
    op.add_column("workout_exercises", sa.Column("reps_high", sa.Integer()))
    op.add_column("workout_exercises", sa.Column("rest_seconds", sa.Integer()))
    op.add_column("workout_exercises", sa.Column("replaced_exercise_id", sa.Integer()))
    op.add_column("workout_exercises", sa.Column("replace_reason", sa.String(16)))
    op.create_foreign_key(
        "fk_workout_exercises_replaced_exercise_id_exercises",
        "workout_exercises",
        "exercises",
        ["replaced_exercise_id"],
        ["id"],
        deferrable=True,
        initially="DEFERRED",
    )

    op.add_column("sets", sa.Column("client_key", sa.String(40)))
    op.create_unique_constraint(
        "uq_sets_workout_exercise_id", "sets", ["workout_exercise_id", "client_key"]
    )

    op.add_column("suggestions", sa.Column("workout_id", sa.Integer()))
    op.create_foreign_key(
        "fk_suggestions_workout_id_workouts",
        "suggestions",
        "workouts",
        ["workout_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.create_table(
        "rest_messages",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("exercise_name", sa.String(120), nullable=False),
        sa.Column("set_number", sa.Integer(), nullable=False),
        sa.Column("fire_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True)),
        sa.Column("message_id", sa.BigInteger()),
        sa.Column("delete_requested", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_rest_messages_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_rest_messages"),
    )
    op.create_index("ix_rest_messages_user_id", "rest_messages", ["user_id"])


def downgrade() -> None:
    op.drop_table("rest_messages")
    op.drop_constraint("fk_suggestions_workout_id_workouts", "suggestions")
    op.drop_column("suggestions", "workout_id")
    op.drop_constraint("uq_sets_workout_exercise_id", "sets")
    op.drop_column("sets", "client_key")
    op.drop_constraint("fk_workout_exercises_replaced_exercise_id_exercises", "workout_exercises")
    for column in _PLAN_COLUMNS:
        op.drop_column("workout_exercises", column)
    op.drop_index("uq_workouts_active", "workouts")
    op.drop_constraint("fk_workouts_program_day_id_program_days", "workouts")
    for column in _WORKOUT_COLUMNS:
        op.drop_column("workouts", column)
    op.drop_column("users", "profile")
    op.drop_column("users", "settings")

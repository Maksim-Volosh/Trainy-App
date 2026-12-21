"""answers to the bot's survey

Revision ID: x034
Revises: x033

A new table, so that `main` ignores it. What the bot remembers about the survey of a user
lives in `users.coach`, which needs no revision.
"""

import sqlalchemy as sa

from alembic import op

revision: str = "x034"
down_revision: str | None = "x033"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "survey_answers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("touch", sa.String(8), nullable=False),
        sa.Column("question", sa.String(8), nullable=False),
        sa.Column("choice", sa.String(24), nullable=True),
        sa.Column("text", sa.String(1000), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("sent_to_owner_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("user_id", "touch", "question", name="uq_survey_answers_question"),
    )
    op.create_index("ix_survey_answers_user_created", "survey_answers", ["user_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_survey_answers_user_created", table_name="survey_answers")
    op.drop_table("survey_answers")

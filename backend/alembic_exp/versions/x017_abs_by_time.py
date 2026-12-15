"""the abs without weight are done by time

Revision ID: x017
Revises: x016

By the owner: leg raises, scissors, planks with moves and the like are counted in
seconds, not in repetitions. Crunches with weight stay with weight.
"""

import sqlalchemy as sa

from alembic import op

revision: str = "x017"
down_revision: str | None = "x016"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.get_bind().execute(
        sa.text(
            "UPDATE exercises SET record_type = 'time' "
            "WHERE owner_id IS NULL AND primary_muscles[1] = 'abs' "
            "AND record_type IN ('reps', 'flex')"
        )
    )


def downgrade() -> None:
    # Which were repetitions and which a choice is not kept; the usual reading is by reps.
    op.get_bind().execute(
        sa.text(
            "UPDATE exercises SET record_type = 'reps' "
            "WHERE owner_id IS NULL AND primary_muscles[1] = 'abs' AND record_type = 'time' "
            "AND name_ru NOT ILIKE '%планка%' AND name_ru NOT ILIKE 'удержание%'"
        )
    )

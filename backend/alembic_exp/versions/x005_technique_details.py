"""technique details: common mistakes and tips, and fuller steps for the library

Revision ID: x005
Revises: x004
"""

import json
from pathlib import Path

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "x005"
down_revision: str | None = "x004"
branch_labels: str | None = None
depends_on: str | None = None

_DATA = Path(__file__).resolve().parents[1] / "data" / "technique_v2.json"

_exercises = sa.table(
    "exercises",
    sa.column("slug", sa.String()),
    sa.column("technique", postgresql.ARRAY(sa.Text())),
    sa.column("technique_mistakes", postgresql.ARRAY(sa.Text())),
    sa.column("technique_tips", postgresql.ARRAY(sa.Text())),
)


def upgrade() -> None:
    for column in ("technique_mistakes", "technique_tips"):
        op.add_column(
            "exercises",
            sa.Column(
                column,
                postgresql.ARRAY(sa.Text()),
                nullable=False,
                server_default=sa.text("'{}'::text[]"),
            ),
        )
    rows: dict[str, dict[str, list[str]]] = json.loads(_DATA.read_text(encoding="utf-8"))
    for slug, row in rows.items():
        op.execute(
            _exercises.update()
            .where(_exercises.c.slug == slug)
            .values(
                technique=row["steps"],
                technique_mistakes=row["mistakes"],
                technique_tips=row["tips"],
            )
        )


def downgrade() -> None:
    # The short steps of the first library stay as they are: only the new columns go.
    for column in ("technique_tips", "technique_mistakes"):
        op.drop_column("exercises", column)

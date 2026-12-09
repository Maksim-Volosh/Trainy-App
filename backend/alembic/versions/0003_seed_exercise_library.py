"""seed exercise library

Revision ID: 0003
Revises: 0002
"""

import json
from decimal import Decimal
from pathlib import Path

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | None = None
depends_on: str | None = None

# Frozen together with this revision: later changes to the library need a new one.
_DATA = Path(__file__).resolve().parents[1] / "data" / "library_v1.json"

_text_array = postgresql.ARRAY(sa.Text())
_exercises = sa.table(
    "exercises",
    sa.column("slug", sa.String()),
    sa.column("name_ru", sa.String()),
    sa.column("name_en", sa.String()),
    sa.column("synonyms", _text_array),
    sa.column("name_key", sa.Text()),
    sa.column("search_text", sa.Text()),
    sa.column("primary_muscles", _text_array),
    sa.column("secondary_muscles", _text_array),
    sa.column("equipment", sa.String()),
    sa.column("movement_type", sa.String()),
    sa.column("is_compound", sa.Boolean()),
    sa.column("weight_type", sa.String()),
    sa.column("step", sa.Numeric()),
    sa.column("images", _text_array),
    sa.column("technique", _text_array),
)


def _load() -> list[dict[str, object]]:
    rows = json.loads(_DATA.read_text(encoding="utf-8"))
    return [row | {"step": Decimal(row["step"])} for row in rows]


def upgrade() -> None:
    op.bulk_insert(_exercises, _load())


def downgrade() -> None:
    slugs = [row["slug"] for row in _load()]
    op.execute(_exercises.delete().where(_exercises.c.slug.in_(slugs)))

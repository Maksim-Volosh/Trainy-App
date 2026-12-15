"""English names of the library exercises (Hevy style) and columns for English technique

Revision ID: x019
Revises: x018

The names come from alembic_exp/data/library_en_names.json (key: the Russian name). They also
go into the search text, so an exercise is found by its English name too. The columns for the
English technique are filled by later revisions.
"""

import json
import re
from pathlib import Path

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "x019"
down_revision: str | None = "x018"
branch_labels: str | None = None
depends_on: str | None = None

_DATA = Path(__file__).resolve().parent.parent / "data" / "library_en_names.json"


def _normalize(text: str) -> str:
    # The same as normalize_search_text in the app.
    return " ".join(re.findall(r"[^\W_]+", text.lower().replace("ё", "е")))


def upgrade() -> None:
    for column in ("technique_en", "technique_mistakes_en", "technique_tips_en"):
        op.add_column("exercises", sa.Column(column, postgresql.ARRAY(sa.Text()), nullable=True))
    bind = op.get_bind()
    names: dict[str, str] = json.loads(_DATA.read_text(encoding="utf-8"))
    for name_ru, name_en in names.items():
        bind.execute(
            sa.text(
                "UPDATE exercises SET name_en = :en, "
                "search_text = search_text || ' ' || :search "
                "WHERE owner_id IS NULL AND name_ru = :ru AND name_en IS NULL"
            ),
            {"en": name_en, "search": _normalize(name_en), "ru": name_ru},
        )


def downgrade() -> None:
    bind = op.get_bind()
    names: dict[str, str] = json.loads(_DATA.read_text(encoding="utf-8"))
    for name_ru, name_en in names.items():
        bind.execute(
            sa.text(
                "UPDATE exercises SET name_en = NULL, "
                "search_text = replace(search_text, ' ' || :search, '') "
                "WHERE owner_id IS NULL AND name_ru = :ru AND name_en = :en"
            ),
            {"en": name_en, "search": _normalize(name_en), "ru": name_ru},
        )
    for column in ("technique_en", "technique_mistakes_en", "technique_tips_en"):
        op.drop_column("exercises", column)

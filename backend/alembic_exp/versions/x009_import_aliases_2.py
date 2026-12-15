"""import aliases, part two: the names the owner confirmed by hand

Revision ID: x009
Revises: x008
"""

import re

import sqlalchemy as sa

from alembic import op

revision: str = "x009"
down_revision: str | None = "x008"
branch_labels: str | None = None
depends_on: str | None = None

# slug -> names under which other apps export the same exercise.
ALIASES: dict[str, list[str]] = {
    "hammer-row": ["Lever Narrow Grip Seated Row"],
    "cable-row": ["Straight Back Seated Row"],
    "g-fcc26acfbd": ["Behind Back Finger Curl"],
    "g-da5a6635c3": ["Reverse Grip Curl"],
    "lat-pulldown": ["Pulldown"],
}


def _normalize(text: str) -> str:
    return " ".join(re.findall(r"[^\W_]+", text.lower().replace("ё", "е")))


def _search_text(name_ru: str, name_en: str | None, synonyms: list[str]) -> str:
    parts = (name_ru, name_en or "", *synonyms)
    return " ".join(_normalize(part) for part in parts if part)


def _rewrite(change: str) -> None:
    connection = op.get_bind()
    rows = connection.execute(
        sa.text("SELECT slug, name_ru, name_en, synonyms FROM exercises WHERE owner_id IS NULL")
    ).all()
    for slug, name_ru, name_en, synonyms in rows:
        names = ALIASES.get(slug)
        if not names:
            continue
        known = {_normalize(synonym) for synonym in synonyms}
        if change == "add":
            added = [name for name in names if _normalize(name) not in known]
            result = [*synonyms, *added]
        else:
            result = [synonym for synonym in synonyms if synonym not in names]
        connection.execute(
            sa.text(
                "UPDATE exercises SET synonyms = :synonyms, search_text = :text WHERE slug = :slug"
            ),
            {"synonyms": result, "text": _search_text(name_ru, name_en, result), "slug": slug},
        )


def upgrade() -> None:
    _rewrite("add")


def downgrade() -> None:
    _rewrite("remove")

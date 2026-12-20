"""import aliases, part three: names from a Hevy and a Lifta export that were not recognized

Revision ID: x031
Revises: x030
"""

import re

import sqlalchemy as sa

from alembic import op

revision: str = "x031"
down_revision: str | None = "x030"
branch_labels: str | None = None
depends_on: str | None = None

# slug -> names under which other apps export the same exercise.
ALIASES: dict[str, list[str]] = {
    "g-e66676dadf": ["Decline Crunch", "Decline Crunch (Weighted)"],
    "deadlift": ["Trap Bar Deadlift"],
    "g-c5b69d674b": ["Leg Raise Parallel Bars"],
    "g-393354c13e": ["Hip Thrust (Machine)"],
    "skull-crusher": ["JM Press (Barbell)"],
    "g-b0f36fe2da": ["Low Cable Fly Crossovers"],
    "close-pulldown": ["Lat Pulldown - Close Grip (Cable)"],
    "g-0b722e9942": ["Seated Wrist Extension (Barbell)"],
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

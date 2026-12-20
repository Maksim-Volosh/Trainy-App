"""import aliases, part four: the Hevy names that were only guessed, now confirmed

Revision ID: x032
Revises: x031
"""

import re

import sqlalchemy as sa

from alembic import op

revision: str = "x032"
down_revision: str | None = "x031"
branch_labels: str | None = None
depends_on: str | None = None

# slug -> names under which other apps export the same exercise.
ALIASES: dict[str, list[str]] = {
    "cable-row": ["Seated Cable Row - Bar Grip"],
    "cable-lateral-raise": ["Single Arm Lateral Raise (Cable)"],
    "smith-incline-press": ["Incline Bench Press (Smith Machine)"],
    "g-f1e65a51fa": ["Iso-Lateral Chest Press (Machine)"],
    "g-7462a825a8": ["Landmine Row"],
    "incline-db-curl": ["Seated Incline Curl (Dumbbell)"],
    "back-extension": ["Back Extension (Weighted Hyperextension)"],
    "incline-db-row": ["Chest Supported Incline Row (Dumbbell)"],
    "bulgarian-split-squat": ["Bulgarian Split Squat (Dumbbell)"],
    "hammer-row": ["Iso-Lateral High Row (Machine)"],
    "db-lunge": ["Lunge (Dumbbell)"],
    "g-aa0ba19086": ["Calf Press (Machine)"],
    "g-5b37de2e18": ["Hammer Curl (Cable)"],
    "pull-ups": ["Pull Up (Weighted)"],
    "db-curl": ["Spider Curl (Dumbbell)"],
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

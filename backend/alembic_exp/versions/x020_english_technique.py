"""English technique for the part of the library translated so far

Revision ID: x020
Revises: x019

The lines are in alembic_exp/data/library_en_technique.txt: "Russian name|S|M|T|text" where S is
a step, M a common mistake and T a tip. A later revision fills the exercises added to the file
after this one ran (only those that still have no English technique).
"""

from collections import defaultdict
from pathlib import Path

import sqlalchemy as sa

from alembic import op

revision: str = "x020"
down_revision: str | None = "x019"
branch_labels: str | None = None
depends_on: str | None = None

_DATA = Path(__file__).resolve().parent.parent / "data" / "library_en_technique.txt"
_COLUMNS = {"S": "technique_en", "M": "technique_mistakes_en", "T": "technique_tips_en"}


def _read() -> dict[str, dict[str, list[str]]]:
    found: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for line in _DATA.read_text(encoding="utf-8").splitlines():
        if line.strip():
            name, kind, text = line.split("|", 2)
            found[name][_COLUMNS[kind]].append(text.strip())
    return found


def upgrade() -> None:
    bind = op.get_bind()
    for name, columns in _read().items():
        for column, texts in columns.items():
            bind.execute(
                sa.text(
                    f"UPDATE exercises SET {column} = :texts "
                    "WHERE owner_id IS NULL AND name_ru = :name AND "
                    f"{column} IS NULL"
                ),
                {"texts": texts, "name": name},
            )


def downgrade() -> None:
    op.get_bind().execute(
        sa.text(
            "UPDATE exercises SET technique_en = NULL, technique_mistakes_en = NULL, "
            "technique_tips_en = NULL WHERE owner_id IS NULL"
        )
    )

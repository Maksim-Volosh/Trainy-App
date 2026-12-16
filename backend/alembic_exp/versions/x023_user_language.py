"""the language of the user's interface, for the messages of the bot

Revision ID: x023
Revises: x022

Additive and nullable: `main` ignores the column. The app tells the language with every request
(`X-Language`); the bot reads it here and writes in it.
"""

import sqlalchemy as sa

from alembic import op

revision: str = "x023"
down_revision: str | None = "x022"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.add_column("users", sa.Column("language", sa.String(length=5), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "language")

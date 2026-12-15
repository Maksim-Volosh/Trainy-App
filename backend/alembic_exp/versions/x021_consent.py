"""what the user agreed to when entering: the version of the documents, the time, the items

Revision ID: x021
Revises: x020

Additive and nullable: `main` ignores the column.
"""

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from alembic import op

revision: str = "x021"
down_revision: str | None = "x020"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.add_column("users", sa.Column("consent", JSONB, nullable=True))


def downgrade() -> None:
    op.drop_column("users", "consent")

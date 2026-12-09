"""add the adductors muscle group to the library

Revision ID: 0004
Revises: 0003
"""

from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | None = None
depends_on: str | None = None

_UPDATE = "UPDATE exercises SET primary_muscles = '{}' WHERE slug = 'hip-adduction'"


def upgrade() -> None:
    op.execute(_UPDATE.replace("'{}'", "'{adductors}'"))


def downgrade() -> None:
    op.execute(_UPDATE)

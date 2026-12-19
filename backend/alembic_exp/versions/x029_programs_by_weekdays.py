"""every program goes by weekdays: the ones in a loop get the usual days of the week

Revision ID: x029
Revises: x028

Only values `main` knows: the schedule becomes "weekdays", the days get weekday numbers. A day that
already has weekdays keeps them. The downgrade cannot tell which programs were in a loop and
leaves them as they are.
"""

from alembic import op

revision: str = "x029"
down_revision: str | None = "x028"
branch_labels: str | None = None
depends_on: str | None = None

# Mirrors `usual_weekdays` of the app: the migration must not change when the app does.
_USUAL = """
    CASE
        WHEN count(*) OVER (PARTITION BY d.program_id) = 1 THEN ARRAY[1]
        WHEN count(*) OVER (PARTITION BY d.program_id) = 2 THEN ARRAY[1, 4]
        WHEN count(*) OVER (PARTITION BY d.program_id) = 3 THEN ARRAY[1, 3, 5]
        WHEN count(*) OVER (PARTITION BY d.program_id) = 4 THEN ARRAY[1, 2, 4, 5]
        WHEN count(*) OVER (PARTITION BY d.program_id) = 5 THEN ARRAY[1, 2, 3, 4, 5]
        WHEN count(*) OVER (PARTITION BY d.program_id) = 6 THEN ARRAY[1, 2, 3, 4, 5, 6]
        ELSE ARRAY[1, 2, 3, 4, 5, 6, 7]
    END
"""


STATEMENTS = (
    f"""
    WITH ranked AS (
        SELECT d.id,
               row_number() OVER (
                   PARTITION BY d.program_id ORDER BY d.position, d.id
               ) AS number,
               {_USUAL} AS usual
        FROM program_days d
        JOIN programs p ON p.id = d.program_id
        WHERE p.schedule = 'rotation'
    )
    UPDATE program_days d
    SET weekdays = ARRAY[r.usual[((r.number - 1) % cardinality(r.usual))::int + 1]]
    FROM ranked r
    WHERE d.id = r.id AND cardinality(d.weekdays) = 0
    """,
    "UPDATE programs SET schedule = 'weekdays' WHERE schedule = 'rotation'",
)


def upgrade() -> None:
    for statement in STATEMENTS:
        op.execute(statement)


def downgrade() -> None:
    pass

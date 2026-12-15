"""import aliases: names of other apps (Lifta, Hevy) added to library synonyms

Revision ID: x008
Revises: x007
"""

import re

import sqlalchemy as sa

from alembic import op

revision: str = "x008"
down_revision: str | None = "x007"
branch_labels: str | None = None
depends_on: str | None = None

# slug -> names under which other apps export the same exercise.
ALIASES: dict[str, list[str]] = {
    # chest
    "bench-press": ["Bench Press", "Bench Press (Barbell)", "Barbell Bench Press"],
    "incline-bench-press": [
        "Barbell Incline Bench Press",
        "Incline Bench Press (Barbell)",
        "Incline Bench Press",
    ],
    "db-bench-press": ["Dumbbell Bench Press", "Bench Press (Dumbbell)"],
    "incline-db-press": ["Incline Bench Press (Dumbbell)", "Dumbbell Incline Bench Press"],
    "machine-chest-press": ["Chest Press (Machine)", "Lever Chest Press"],
    "pec-deck": ["Lever Seated Fly", "Butterfly (Pec Deck)", "Pec Deck (Machine)"],
    "db-fly": ["Chest Fly (Dumbbell)", "Dumbbell Fly"],
    "cable-crossover": ["Cable Fly Crossovers", "Cable Crossover"],
    "push-ups": ["Push Up", "Push-ups"],
    # back
    "pull-ups": ["Pull Up", "Pull-up"],
    "chin-ups": ["Chin Up"],
    "lat-pulldown": ["Lat Pulldown (Cable)", "Lat Pulldown"],
    "machine-pulldown": ["Lat Pulldown (Machine)", "Lever Lateral Pulldown"],
    "barbell-row": ["Bent Over Row", "Bent Over Row (Barbell)", "Barbell Row"],
    "db-row": ["Dumbbell Row", "One Arm Dumbbell Row"],
    "tbar-row": ["T Bar Row", "T-Bar Row"],
    "cable-row": ["Seated Cable Row", "Seated Row (Cable)"],
    "hammer-row": ["Iso-Lateral Row (Machine)", "Iso Lateral Row", "Seated Row (Machine)"],
    "face-pull": ["Face Pull", "Face Pull (Cable)"],
    "barbell-shrug": ["Shrug (Barbell)", "Barbell Shrug"],
    "db-shrug": ["Shrug (Dumbbell)", "Dumbbell Shrug"],
    "g-17d2337546": ["Cable Lateral Pulldown with Mag Grip"],
    # shoulders
    "ohp": ["Overhead Press (Barbell)", "Overhead Press", "Standing Military Press"],
    "db-shoulder-press": [
        "Shoulder Press (Dumbbell)",
        "Seated Shoulder Press (Dumbbell)",
        "Dumbbell Shoulder Press",
    ],
    "machine-shoulder-press": [
        "Lever Seated Shoulder Press",
        "Shoulder Press (Machine)",
        "Shoulder Press (Machine Plates)",
    ],
    "smith-shoulder-press": ["Smith Seated Shoulder Press", "Shoulder Press (Smith Machine)"],
    "db-lateral-raise": ["Lateral Raise (Dumbbell)", "Dumbbell Lateral Raise"],
    "cable-lateral-raise": ["Lateral Raise (Cable)", "Cable Lateral Raise"],
    "machine-lateral-raise": ["Lateral Raise (Machine)"],
    "rear-db-raise": ["Rear Delt Reverse Fly (Dumbbell)"],
    "rear-machine-fly": ["Rear Delt Reverse Fly (Machine)", "Reverse Fly (Machine)"],
    "front-db-raise": ["Front Raise (Dumbbell)", "Dumbbell Front Raise"],
    "g-3f07b7f6c4": ["Cable Leaning Lateral Raise"],
    "g-e09ef8e38c": ["Cable One Arm Front Raise", "Front Raise (Cable)"],
    # arms
    "barbell-curl": ["Bicep Curl (Barbell)", "Biceps Curl (Barbell)"],
    "ez-curl": ["EZ-bar Biceps Curl", "EZ Bar Biceps Curl", "EZ Bar Curl"],
    "db-curl": ["Alternate Biceps Curl", "Bicep Curl (Dumbbell)", "Dumbbell Curl"],
    "hammer-curl": ["Dumbbell Hammer Curl", "Hammer Curl (Dumbbell)", "Hammer Curl"],
    "preacher-curl": ["Preacher Curl (Barbell)", "Preacher Curl (EZ Bar)"],
    "cable-curl": ["Cable Curl", "Bicep Curl (Cable)"],
    "machine-curl": ["Bicep Curl (Machine)"],
    "g-e752c22c0a": ["Cross Body Hammer Curl"],
    "rope-pushdown": ["Triceps Rope Pushdown", "Triceps Pushdown (Cable - Rope)"],
    "bar-pushdown": [
        "Cable Triceps Pushdown",
        "Cable Pushdown",
        "Triceps Pushdown (Cable - Straight Bar)",
        "Triceps Pushdown",
    ],
    "g-7205e3c5cc": ["Cable Standing One Arm Tricep Pushdown", "Triceps Pushdown (One Arm)"],
    "skull-crusher": ["Skullcrusher (Barbell)", "Skull Crusher (Barbell)", "Skullcrusher"],
    "overhead-rope-extension": ["Triceps Extension (Cable)", "Overhead Triceps Extension (Cable)"],
    "kickback": ["Triceps Kickback (Dumbbell)", "Tricep Kickback"],
    "dips-triceps": [
        "Weighted Tricep Dips",
        "Triceps Dip",
        "Tricep Dips",
        "Triceps Dip (Weighted)",
    ],
    "dips-chest": ["Chest Dip", "Chest Dip (Weighted)"],
    "assisted-dips": ["Triceps Dip (Assisted)"],
    "g-e88bfe27a1": ["Cable Standing Wrist Reverse Curl"],
    # legs
    "squat": ["Squat (Barbell)", "Back Squat", "Barbell Squat"],
    "front-squat": ["Front Squat (Barbell)"],
    "smith-squat": ["Squat (Smith Machine)"],
    "hack-squat": ["Hack Squat (Machine)"],
    "leg-press": ["Leg Press (Machine)", "Leg Press Horizontal (Machine)"],
    "goblet-squat": ["Goblet Squat (Dumbbell)"],
    "bulgarian-split-squat": ["Bulgarian Split Squat"],
    "leg-extension": ["Leg Extension (Machine)"],
    "deadlift": ["Deadlift (Barbell)", "Barbell Deadlift"],
    "romanian-deadlift": ["Romanian Deadlift (Barbell)"],
    "sumo-deadlift": ["Sumo Deadlift (Barbell)"],
    "hip-thrust": ["Hip Thrust (Barbell)", "Barbell Hip Thrust"],
    "lying-leg-curl": ["Lying Leg Curl (Machine)"],
    "seated-leg-curl": ["Seated Leg Curl (Machine)"],
    "hip-abduction": ["Hip Abduction (Machine)"],
    "hip-adduction": ["Hip Adduction (Machine)"],
    "standing-calf-raise": ["Standing Calf Raise (Machine)", "Standing Calf Raise"],
    "seated-calf-raise": ["Seated Calf Raise (Machine)", "Seated Calf Raise"],
    "back-extension": ["Back Extension (Machine)", "Back Extension (Hyperextension)"],
    # core
    "crunch": ["Crunch"],
    "cable-crunch": ["Cable Crunch"],
    "machine-crunch": ["Lever Total Abdominal Crunch", "Crunch (Machine)"],
    "hanging-leg-raise": ["Hanging Leg Raise"],
}
ALIASES = {slug: names for slug, names in ALIASES.items() if names}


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

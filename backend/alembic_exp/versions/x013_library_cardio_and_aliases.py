"""cardio and time exercises of the library, duplicates become aliases

Revision ID: x013
Revises: x012

The 16 hidden cardio exercises are shown and recorded as cardio. Planks and holds are
recorded as time; two holds are added. The 9 hidden duplicates give their names to the
main exercise as synonyms, anything that pointed at them is moved, and they are deleted.
"""

import sqlalchemy as sa

from alembic import op

revision: str = "x013"
down_revision: str | None = "x012"
branch_labels: str | None = None
depends_on: str | None = None

CARDIO = [
    "Бег на беговой дорожке",
    "Берпи с прыжками в стороны",
    "Велосипед лежа",
    "Велотренажер",
    "Горизонтальный велотренажер",
    "Гребля на гребном тренажере",
    "Лыжный эргометр",
    "Прыжки «звездочка»",
    "Прыжки на скакалке",
    "Степпер",
    "Упражнение на ручном велотренажере",
    "Упражнения с канатами",
    "Ходьба на беговой дорожке",
    "Ходьба на степпере",
    "Ходьба на эллиптическом тренажере",
    "Эллиптический тренажер",
]

TIMED = [
    "Планка",
    "Боковая планка",
    "Высокая планка",
    "Обратная планка",
    "Обратная планка на локтях",
    "Планка на коленях",
    "Планка уголком",
    "Удержание лодочки",
    "Удержание гиперэкстензии лежа",
]

# duplicate -> the exercise that keeps its name as a synonym
DUPLICATES = {
    "Подъем гантелей на бицепс стоя": "Подъем гантелей на бицепс",
    "Подъем одной руки в сторону в блочном тренажере": "Подъемы рук в стороны в блочном тренажере",
    "Подъемы гантелей в стороны": "Подъемы гантелей в стороны стоя",
    "Подъемы на носки со штангой сидя": "Подъемы на носки сидя со штангой",
    "Подъемы на носки стоя со штангой": "Подъемы на носки со штангой стоя",
    "Подъемы прямых ног на наклонной скамье": "Подъемы ног на наклонной скамье",
    "Поочередные сгибания на бицепс в тренажере": "Сгибания на бицепс в тренажере",
    "Приведение бедра в блочном тренажере": "Приведение бедра в кроссовере",
    "Прокат ролика стоя": "Прокат ролика",
}

NEW_HOLDS = [
    (
        "dead-hang",
        "Вис на турнике",
        "Dead Hang",
        "lats",
        "bodyweight",
        [
            "Возьмитесь за турник хватом чуть шире плеч.",
            "Повисните на прямых руках, ноги не касаются пола.",
            "Держите плечи слегка опущенными, дышите ровно.",
        ],
        [
            "Плечи подняты к ушам: рукам тяжелее, плечам неудобно.",
            "Раскачивание телом вместо спокойного виса.",
        ],
        [
            "Начните с коротких подходов и добавляйте секунды понемногу.",
            "Если хват сдаёт, используйте лямки или отдыхайте чаще.",
        ],
    ),
    (
        "wall-sit",
        "Стульчик у стены",
        "Wall Sit",
        "quadriceps",
        "bodyweight",
        [
            "Обопритесь спиной о стену и отойдите стопами вперёд.",
            "Опуститесь, пока бёдра не станут параллельны полу, колени над стопами.",
            "Держите спину прижатой к стене и дышите ровно.",
        ],
        ["Колени уезжают вперёд за носки.", "Руки лежат на бёдрах и помогают держать позу."],
        [
            "Начните с 20–30 секунд и добавляйте по 5 секунд.",
            "Дышите ровно, не задерживайте дыхание.",
        ],
    ),
]


def upgrade() -> None:
    bind = op.get_bind()
    library = "owner_id IS NULL"
    for name in CARDIO:
        bind.execute(
            sa.text(
                f"UPDATE exercises SET hidden = false, record_type = 'cardio' "
                f"WHERE {library} AND name_ru = :name"
            ),
            {"name": name},
        )
    for name in TIMED:
        bind.execute(
            sa.text(
                f"UPDATE exercises SET record_type = 'time' WHERE {library} AND name_ru = :name"
            ),
            {"name": name},
        )
    for slug, name, name_en, muscle, equipment, steps, mistakes, tips in NEW_HOLDS:
        bind.execute(
            sa.text(
                """
                INSERT INTO exercises (slug, name_ru, name_en, synonyms, name_key, search_text,
                    primary_muscles, secondary_muscles, equipment, movement_type, is_compound,
                    weight_type, step, images, technique, technique_mistakes, technique_tips,
                    hidden, record_type)
                SELECT CAST(:slug AS varchar), CAST(:name AS varchar), CAST(:name_en AS varchar),
                    ARRAY[CAST(:name_en AS text)], lower(CAST(:name AS text)),
                    lower(CAST(:name AS text)) || ' ' || lower(CAST(:name_en AS text)),
                    ARRAY[CAST(:muscle AS varchar)], '{}', CAST(:equipment AS varchar),
                    'other', false, 'added', 2.5, '{}', :steps, :mistakes, :tips, false, 'time'
                WHERE NOT EXISTS (SELECT 1 FROM exercises WHERE slug = CAST(:slug AS varchar))
                """
            ).bindparams(
                sa.bindparam("steps", type_=sa.ARRAY(sa.Text)),
                sa.bindparam("mistakes", type_=sa.ARRAY(sa.Text)),
                sa.bindparam("tips", type_=sa.ARRAY(sa.Text)),
            ),
            {
                "slug": slug,
                "name": name,
                "name_en": name_en,
                "muscle": muscle,
                "equipment": equipment,
                "steps": steps,
                "mistakes": mistakes,
                "tips": tips,
            },
        )
    for duplicate, main in DUPLICATES.items():
        row = bind.execute(
            sa.text(f"SELECT id FROM exercises WHERE {library} AND name_ru = :name"),
            {"name": duplicate},
        ).first()
        keeper = bind.execute(
            sa.text(f"SELECT id FROM exercises WHERE {library} AND name_ru = :name"),
            {"name": main},
        ).first()
        if row is None or keeper is None:
            continue
        bind.execute(
            sa.text(
                "UPDATE exercises SET synonyms = array_append(synonyms, CAST(:dup AS text)), "
                "search_text = search_text || ' ' || lower(CAST(:dup AS text)) WHERE id = :keeper"
            ),
            {"dup": duplicate, "keeper": keeper[0]},
        )
        params = {"old": row[0], "new": keeper[0]}
        for table, column in (
            ("workout_exercises", "exercise_id"),
            ("workout_exercises", "replaced_exercise_id"),
            ("program_exercises", "exercise_id"),
        ):
            bind.execute(
                sa.text(f"UPDATE {table} SET {column} = :new WHERE {column} = :old"), params
            )
        # settings, limits and suggestions of a hidden exercise go with it (never used)
        bind.execute(sa.text("DELETE FROM exercises WHERE id = :old"), params)


def downgrade() -> None:
    # The deleted duplicates and the added holds stay as they are; only the flags go back.
    bind = op.get_bind()
    for name in CARDIO:
        bind.execute(
            sa.text(
                "UPDATE exercises SET hidden = true, record_type = 'weighted' "
                "WHERE owner_id IS NULL AND name_ru = :name"
            ),
            {"name": name},
        )
    bind.execute(
        sa.text("UPDATE exercises SET record_type = 'weighted' WHERE record_type = 'time'")
    )

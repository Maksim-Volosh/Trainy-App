"""The classifier of the library import: equipment, movement and muscles from a title."""

import importlib.util
import sys
from pathlib import Path
from typing import Any

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "import_library.py"
spec = importlib.util.spec_from_file_location("import_library", SCRIPT)
assert spec is not None and spec.loader is not None
lib = importlib.util.module_from_spec(spec)
sys.modules["import_library"] = lib
spec.loader.exec_module(lib)

LIST = """# Грудь

## Жим штанги лежа

### Техника выполнения

1. Лягте на скамью.

### Частые ошибки

- Отрыв таза.

### Советы

- Сведите лопатки.

## Отжимания с резиновой лентой

### Техника выполнения

1. Встаньте.

# Ноги

## Бег на беговой дорожке

### Техника выполнения

1. Бегите.

## Жим штанги лежа

### Техника выполнения

1. Другой текст.
"""


def entries(tmp_path: Path) -> list[Any]:
    path = tmp_path / "list.md"
    path.write_text(LIST, encoding="utf-8")
    return list(lib.parse(path))


def test_parse_keeps_unique_titles_the_groups_and_the_first_texts(tmp_path: Path) -> None:
    result = entries(tmp_path)

    assert [e.title for e in result] == [
        "Жим штанги лежа",
        "Отжимания с резиновой лентой",
        "Бег на беговой дорожке",
    ]
    assert result[0].groups == ["Грудь", "Ноги"]
    assert result[0].steps == ["Лягте на скамью."]
    assert result[0].tips == ["Сведите лопатки."]


def test_bands_are_skipped_and_cardio_is_hidden(tmp_path: Path) -> None:
    new, hidden, skipped = lib.plan(entries(tmp_path))

    assert [e.title for e in skipped] == ["Отжимания с резиновой лентой"]
    assert [e.title for e in hidden] == ["Бег на беговой дорожке"]
    assert "Жим штанги лежа" not in [e.title for e in new]  # it is a rename of bench-press


@pytest.mark.parametrize(
    ("title", "group", "equipment", "movement", "primary", "weight_type"),
    [
        ("Жим гантелей лежа", "Грудь", "dumbbell", "horizontal_press", ["chest"], "per_dumbbell"),
        ("Жим лежа в машине Смита", "Грудь", "smith", "horizontal_press", ["chest"], "total"),
        ("Тяга верхнего блока", "Спина", "cable", "vertical_pull", ["lats"], "total"),
        (
            "Подъемы на носки стоя в тренажере",
            "Икры",
            "machine",
            "leg_isolation",
            ["calves"],
            "total",
        ),
        ("Скручивания", "Пресс", "bodyweight", "abs", ["abs"], "added"),
        ("Подтягивания с поддержкой", "Спина", "machine", "vertical_pull", ["lats"], "assisted"),
        ("Сгибания запястий со штангой стоя", "Предплечья", "barbell", "other", [], "total"),
    ],
)
def test_properties_follow_the_title(
    title: str,
    group: str,
    equipment: str,
    movement: str,
    primary: list[str],
    weight_type: str,
) -> None:
    props = lib.props_of(lib.Entry(title, [group]))

    assert (props.equipment, props.movement, props.primary, props.weight_type) == (
        equipment,
        movement,
        primary,
        weight_type,
    )

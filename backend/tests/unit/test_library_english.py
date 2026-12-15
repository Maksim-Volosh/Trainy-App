import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "alembic_exp" / "data"


def test_the_english_technique_lines_are_well_formed() -> None:
    names = json.loads((DATA / "library_en_names.json").read_text(encoding="utf-8"))
    lines = (DATA / "library_en_technique.txt").read_text(encoding="utf-8").splitlines()
    assert lines
    for line in filter(str.strip, lines):
        name, kind, text = line.split("|", 2)
        assert kind in {"S", "M", "T"}, line
        assert text.strip() and not any("Ѐ" <= char <= "ӿ" for char in text), line
        assert name, line
    assert all(name.strip() for name in names)


def test_the_english_names_are_not_empty_and_not_russian() -> None:
    names = json.loads((DATA / "library_en_names.json").read_text(encoding="utf-8"))
    for name_ru, name_en in names.items():
        assert name_en.strip(), name_ru
        assert not any("Ѐ" <= char <= "ӿ" for char in name_en), name_ru

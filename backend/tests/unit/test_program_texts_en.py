from app.domain.services.program_catalog import CATALOG
from app.domain.services.program_texts_en import CATALOG_EN, catalog_program, day_name


def test_every_catalog_program_has_english_texts() -> None:
    assert {program.id for program in CATALOG} == set(CATALOG_EN)


def test_english_texts_have_no_russian() -> None:
    for texts in CATALOG_EN.values():
        assert not any("а" <= ch.lower() <= "я" for text in texts for ch in text)
    for program in CATALOG:
        for name, _line in program.days:
            assert not any("а" <= ch.lower() <= "я" for ch in day_name(name, "en"))


def test_russian_stays_for_russian() -> None:
    program = CATALOG[0]
    assert catalog_program(program, "ru") is program
    assert catalog_program(program, "en").name != program.name

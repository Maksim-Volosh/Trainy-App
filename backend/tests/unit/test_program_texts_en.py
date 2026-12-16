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


def test_a_name_of_either_language_compares_as_the_russian_one() -> None:
    from app.domain.services.program_texts_en import russian_name

    assert russian_name("Day B") == "День Б"
    assert russian_name("Full Body, 3 days") == "Full Body, 3 дня"
    assert russian_name("Linear progression 3x5") == "Линейная прогрессия 3×5"
    assert russian_name("Мой день") == "Мой день"

import re

# Words that carry no meaning in a search query.
_STOP_WORDS = frozenset({"на", "с", "со", "в", "к", "по", "от", "из", "для"})


def normalize_search_text(text: str) -> str:
    return " ".join(re.findall(r"[^\W_]+", text.lower().replace("ё", "е")))


def build_search_text(name_ru: str, name_en: str | None, synonyms: list[str]) -> str:
    return " ".join(
        normalize_search_text(part) for part in (name_ru, name_en or "", *synonyms) if part
    )


def split_query(query: str) -> list[str]:
    words = normalize_search_text(query).split()
    return [word for word in words if word not in _STOP_WORDS] or words

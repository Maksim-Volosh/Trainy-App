from app.domain.entities.exercise import ExerciseEntity
from app.domain.services.search_text import normalize_search_text


def find_exact_match(name: str, exercises: list[ExerciseEntity]) -> ExerciseEntity | None:
    """Our names and synonyms win over the English names taken from the source dataset."""
    key = normalize_search_text(name)
    for exercise in exercises:
        if key in map(normalize_search_text, (exercise.name, *exercise.synonyms)):
            return exercise
    for exercise in exercises:
        if exercise.name_en and normalize_search_text(exercise.name_en) == key:
            return exercise
    return None


_FILLERS = {"with", "the", "a", "of", "on", "and", "to", "in", "version", "male", "grip"}
_SYNONYMS = {
    "tricep": "triceps",
    "bicep": "biceps",
    "ez": "ezbar",
    "ezbar": "ezbar",
    "pulldown": "pulldown",
    "pushdown": "pushdown",
    "lat": "lat",
    "fly": "fly",
    "flye": "fly",
    "flyes": "fly",
    "flies": "fly",
    "crunch": "crunch",
}


def _words(name: str) -> frozenset[str]:
    """The meaningful words of an English exercise name, in one spelling."""
    words = []
    for raw in normalize_search_text(name).replace("-", " ").split():
        word = raw[:-1] if raw.endswith("s") and raw not in {"triceps", "biceps"} else raw
        word = _SYNONYMS.get(word, word)
        if word not in _FILLERS:
            words.append(word)
    return frozenset(words)


def find_similar_by_words(
    name: str, exercises: list[ExerciseEntity], threshold: float = 0.5
) -> ExerciseEntity | None:
    """A best guess for an English name from another app: the most words in common."""
    wanted = _words(name)
    if not wanted:
        return None
    best: tuple[float, ExerciseEntity] | None = None
    for exercise in exercises:
        for known in (exercise.name_en, *exercise.synonyms):
            if not known:
                continue
            words = _words(known)
            score = len(wanted & words) / len(wanted | words)
            if score >= threshold and (best is None or score > best[0]):
                best = (score, exercise)
    return best[1] if best else None

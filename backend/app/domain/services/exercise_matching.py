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

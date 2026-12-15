from collections import Counter

from app.application.services.import_files import parse_import_file
from app.domain.entities.exercise import ExerciseEntity
from app.domain.entities.imports import (
    ExerciseMatch,
    ImportEntity,
    ImportPreview,
    MatchConfidence,
)
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.import_repository import IImportRepository
from app.domain.services.exercise_matching import find_exact_match, find_similar_by_words


class PreviewImport:
    def __init__(self, imports: IImportRepository, exercises: IExerciseRepository) -> None:
        self._imports = imports
        self._exercises = exercises

    async def _match(
        self,
        user_id: int,
        name: str,
        sets: int,
        library: list[ExerciseEntity],
        remembered: dict[str, int],
    ) -> ExerciseMatch:
        if remembered.get(name) in {exercise.id for exercise in library}:
            return ExerciseMatch(name, sets, remembered[name], MatchConfidence.EXACT)
        if exact := find_exact_match(name, library):
            return ExerciseMatch(name, sets, exact.id, MatchConfidence.EXACT)
        if similar := await self._exercises.search(user_id, name, None, None):
            return ExerciseMatch(name, sets, similar[0].id, MatchConfidence.GUESS)
        if guess := find_similar_by_words(name, library):
            return ExerciseMatch(name, sets, guess.id, MatchConfidence.GUESS)
        return ExerciseMatch(name, sets, None, MatchConfidence.NONE)

    async def execute(self, stored: ImportEntity) -> ImportPreview:
        parsed = parse_import_file(stored.content)
        library = await self._exercises.search(stored.user_id, "", None, None)
        remembered = await self._imports.get_applied_mappings(stored.user_id)
        counts = Counter(line.exercise_name for line in parsed.sets)
        days = {line.performed_on for line in parsed.sets}
        return ImportPreview(
            id=stored.id,
            filename=stored.filename,
            workouts=len(days),
            sets=len(parsed.sets),
            skipped_lines=parsed.skipped_lines,
            first_day=min(days),
            last_day=max(days),
            matches=tuple(
                [
                    await self._match(stored.user_id, name, count, library, remembered)
                    for name, count in counts.most_common()
                ]
            ),
        )

    async def execute_pending(self, user_id: int) -> ImportPreview | None:
        """The preview of the last uploaded file, if it has not been imported yet."""
        latest = await self._imports.get_latest(user_id)
        if latest is None or latest.mapping is not None:
            return None
        return await self.execute(latest)

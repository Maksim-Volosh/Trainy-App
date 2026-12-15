from collections import Counter
from datetime import date
from decimal import Decimal

from app.application.services.import_files import parse_import_file
from app.domain.entities.exercise import (
    Equipment,
    ExerciseEntity,
    MovementType,
    Muscle,
    NewExerciseEntity,
    WeightType,
)
from app.domain.entities.imports import FileSet, ImportReport
from app.domain.entities.workout import NewImportedSetEntity
from app.domain.exceptions import (
    ExerciseNotFoundError,
    ImportNotFoundError,
    IncompleteMappingError,
)
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.import_repository import IImportRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.domain.interfaces.workout_repository import IWorkoutRepository
from app.domain.services.exercise_defaults import ExerciseDefaults
from app.domain.services.search_text import normalize_search_text

# A starting guess for exercises created from the file; the user can correct it.
_CATEGORY_MUSCLES = {
    "Chest": Muscle.CHEST,
    "Back": Muscle.UPPER_BACK,
    "Shoulders": Muscle.SIDE_DELT,
    "Biceps": Muscle.BICEPS,
    "Triceps": Muscle.TRICEPS,
    "Legs": Muscle.QUADRICEPS,
    "Abs": Muscle.ABS,
}


def _build_sets(
    user_id: int,
    lines: tuple[FileSet, ...],
    chosen: dict[str, ExerciseEntity],
) -> list[NewImportedSetEntity]:
    # The key uses the name from the file, so choosing another exercise on a repeated
    # import does not copy the history.
    positions: Counter[tuple[date, str]] = Counter()
    sets = []
    for line in lines:
        exercise = chosen[line.exercise_name]
        position = positions[line.performed_on, line.exercise_name]
        positions[line.performed_on, line.exercise_name] += 1
        assisted = exercise.weight_type == WeightType.ASSISTED
        weight: Decimal = -abs(line.weight_kg) if assisted else line.weight_kg
        sets.append(
            NewImportedSetEntity(
                performed_on=line.performed_on,
                exercise_id=exercise.id,
                weight=weight,
                reps=line.reps,
                note=line.comment,
                import_key=(
                    f"{user_id}|{line.performed_on}|{position}|{line.weight_kg}|{line.reps}"
                    f"|{line.exercise_name}"
                ),
            )
        )
    return sets


class ApplyImport:
    def __init__(
        self,
        imports: IImportRepository,
        exercises: IExerciseRepository,
        workouts: IWorkoutRepository,
        uow: IUnitOfWork,
        defaults: ExerciseDefaults,
    ) -> None:
        self._imports = imports
        self._exercises = exercises
        self._workouts = workouts
        self._uow = uow
        self._defaults = defaults

    async def _create_own(
        self, user_id: int, name: str, category: str
    ) -> tuple[ExerciseEntity, bool]:
        """Return the own exercise with this name, creating it when there is none."""
        muscle = _CATEGORY_MUSCLES.get(category)
        created = await self._exercises.create_if_absent(
            NewExerciseEntity(
                owner_id=user_id,
                name=name,
                primary_muscles=(muscle,) if muscle else (),
                secondary_muscles=(),
                equipment=Equipment.OTHER,
                movement_type=MovementType.OTHER,
                is_compound=False,
                weight_type=WeightType.TOTAL,
                step=self._defaults.step(Equipment.OTHER),
            )
        )
        if created is not None:
            return created, True
        key = normalize_search_text(name)
        for exercise in await self._exercises.search(user_id, "", None, None):
            if exercise.owner_id == user_id and normalize_search_text(exercise.name) == key:
                return exercise, False
        raise ExerciseNotFoundError

    async def execute(
        self, user_id: int, import_id: int, choices: dict[str, int | None]
    ) -> ImportReport:
        """`choices` maps a name from the file to an exercise, or to None to create one."""
        await self._workouts.lock_user(user_id)
        stored = await self._imports.get(import_id, user_id)
        if stored is None:
            raise ImportNotFoundError
        lines = parse_import_file(stored.content).sets
        categories = {line.exercise_name: line.category for line in lines}
        if not categories.keys() <= choices.keys():
            raise IncompleteMappingError

        chosen: dict[str, ExerciseEntity] = {}
        created = 0
        for name, category in categories.items():
            exercise_id = choices[name]
            if exercise_id is None:
                chosen[name], is_new = await self._create_own(user_id, name, category)
                created += is_new
                continue
            exercise = await self._exercises.get_visible(exercise_id, user_id)
            if exercise is None:
                raise ExerciseNotFoundError
            chosen[name] = exercise

        sets = _build_sets(user_id, lines, chosen)
        existing = await self._workouts.existing_import_keys([new.import_key for new in sets])
        new_sets = [new for new in sets if new.import_key not in existing]
        added_workouts = await self._workouts.add_imported_sets(user_id, new_sets)
        await self._imports.mark_applied(
            import_id, {name: exercise.id for name, exercise in chosen.items()}
        )
        await self._uow.commit()
        return ImportReport(
            added_workouts=added_workouts,
            added_sets=len(new_sets),
            duplicate_sets=len(sets) - len(new_sets),
            created_exercises=created,
        )

from app.domain.exceptions import ExerciseNotFoundError
from app.domain.interfaces.exercise_image_store import IExerciseImageStore
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork

IMAGE_PATH_PREFIX = "/api/exercise-images/"


def image_token(path: str) -> str | None:
    """The token of a picture kept here; None for the pictures of the library."""
    if not path.startswith(IMAGE_PATH_PREFIX) or not path.endswith(".jpg"):
        return None
    return path[len(IMAGE_PATH_PREFIX) : -len(".jpg")]


def forget_images(store: IExerciseImageStore, paths: tuple[str, ...] | list[str]) -> None:
    for path in paths:
        token = image_token(path)
        if token is not None:
            store.delete(token)


class SetExerciseImage:
    """A picture for an own exercise; None removes it."""

    def __init__(
        self, exercises: IExerciseRepository, store: IExerciseImageStore, uow: IUnitOfWork
    ) -> None:
        self._exercises = exercises
        self._store = store
        self._uow = uow

    async def execute(self, user_id: int, exercise_id: int, image: bytes | None) -> None:
        exercise = await self._exercises.get_visible(exercise_id, user_id)
        if exercise is None or exercise.owner_id != user_id:
            raise ExerciseNotFoundError
        images = () if image is None else (f"{IMAGE_PATH_PREFIX}{self._store.save(image)}.jpg",)
        await self._exercises.set_images(exercise_id, images)
        await self._uow.commit()
        forget_images(self._store, exercise.images)

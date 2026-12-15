from app.application.use_cases.exercise_image import forget_images
from app.domain.interfaces.exercise_image_store import IExerciseImageStore
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.domain.interfaces.user_repository import IUserRepository


class DeleteAccount:
    """Everything of the user goes: workouts, programs, own exercises, settings, the account."""

    def __init__(
        self,
        users: IUserRepository,
        exercises: IExerciseRepository,
        images: IExerciseImageStore,
        uow: IUnitOfWork,
    ) -> None:
        self._users = users
        self._exercises = exercises
        self._images = images
        self._uow = uow

    async def execute(self, user_id: int) -> None:
        pictures = await self._exercises.own_images(user_id)
        await self._users.delete(user_id)
        await self._uow.commit()
        forget_images(self._images, pictures)

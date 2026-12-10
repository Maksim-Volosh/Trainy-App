from app.domain.entities.preferences import ProfileEntity, UserSettingsEntity
from app.domain.interfaces.preferences_repository import IPreferencesRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.domain.interfaces.workout_repository import IWorkoutRepository


class ManagePreferences:
    """Reading and saving the settings and the questionnaire."""

    def __init__(
        self,
        preferences: IPreferencesRepository,
        workouts: IWorkoutRepository,
        uow: IUnitOfWork,
    ) -> None:
        self._preferences = preferences
        self._workouts = workouts
        self._uow = uow

    async def settings(self, user_id: int) -> UserSettingsEntity:
        return await self._preferences.get_settings(user_id)

    async def save_settings(self, user_id: int, settings: UserSettingsEntity) -> None:
        await self._preferences.save_settings(user_id, settings)
        await self._uow.commit()

    async def profile(self, user_id: int) -> tuple[ProfileEntity, int]:
        """The answers and for how many exercises the history already gives suggestions."""
        profile = await self._preferences.get_profile(user_id)
        return profile, len(await self._workouts.used_exercise_ids(user_id))

    async def save_profile(self, user_id: int, profile: ProfileEntity) -> None:
        await self._preferences.save_profile(user_id, profile)
        await self._uow.commit()

from dataclasses import replace

from app.domain.entities.preferences import (
    CoachSettingsEntity,
    ProfileEntity,
    UserSettingsEntity,
)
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

    async def coach(self, user_id: int) -> CoachSettingsEntity:
        return await self._preferences.get_coach(user_id)

    async def save_coach(self, user_id: int, coach: CoachSettingsEntity) -> None:
        # The settings form does not know the trial switch: it stays as it was.
        stored = await self._preferences.get_coach(user_id)
        await self._preferences.save_coach(
            user_id, replace(coach, even_targets=stored.even_targets)
        )
        await self._uow.commit()

    async def set_even_targets(self, user_id: int, on: bool) -> None:
        stored = await self._preferences.get_coach(user_id)
        await self._preferences.save_coach(user_id, replace(stored, even_targets=on))
        await self._uow.commit()

    async def profile(self, user_id: int) -> tuple[ProfileEntity, int]:
        """The answers and for how many exercises the history already gives suggestions."""
        profile = await self._preferences.get_profile(user_id)
        return profile, len(await self._workouts.used_exercise_ids(user_id))

    async def save_profile(self, user_id: int, profile: ProfileEntity) -> None:
        await self._preferences.save_profile(user_id, profile)
        await self._uow.commit()

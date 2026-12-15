from abc import ABC, abstractmethod

from app.domain.entities.preferences import (
    CoachSettingsEntity,
    ProfileEntity,
    ReminderState,
    ReminderTarget,
    UserSettingsEntity,
)


class IPreferencesRepository(ABC):
    """Settings and questionnaire of a user; defaults until something is saved."""

    @abstractmethod
    async def get_coach(self, user_id: int) -> CoachSettingsEntity: ...

    @abstractmethod
    async def save_coach(self, user_id: int, coach: CoachSettingsEntity) -> None: ...

    @abstractmethod
    async def get_settings(self, user_id: int) -> UserSettingsEntity: ...

    @abstractmethod
    async def save_settings(self, user_id: int, settings: UserSettingsEntity) -> None: ...

    @abstractmethod
    async def get_profile(self, user_id: int) -> ProfileEntity: ...

    @abstractmethod
    async def save_profile(self, user_id: int, profile: ProfileEntity) -> None: ...

    @abstractmethod
    async def list_reminder_targets(self) -> list[ReminderTarget]:
        """Users who asked for reminders."""

    @abstractmethod
    async def save_reminder_state(self, user_id: int, state: ReminderState) -> None: ...

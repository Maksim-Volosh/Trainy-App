from dataclasses import replace
from datetime import date, timedelta
from enum import StrEnum

from app.domain.interfaces.preferences_repository import IPreferencesRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.domain.services.light_week import monday


class LightWeekChoice(StrEnum):
    THIS_WEEK = "this_week"
    NEXT_WEEK = "next_week"
    OFF = "off"
    LATER = "later"  # the offer was turned down for now


class ManageLightWeek:
    def __init__(self, preferences: IPreferencesRepository, uow: IUnitOfWork) -> None:
        self._preferences = preferences
        self._uow = uow

    async def execute(self, user_id: int, choice: LightWeekChoice, today: date) -> None:
        state = await self._preferences.get_light_week(user_id)
        this_week = monday(today)
        if choice == LightWeekChoice.LATER:
            state = replace(state, declined_on=today)
        else:
            week = {
                LightWeekChoice.THIS_WEEK: this_week,
                LightWeekChoice.NEXT_WEEK: this_week + timedelta(weeks=1),
                LightWeekChoice.OFF: None,
            }[choice]
            state = replace(state, week=week)
        await self._preferences.save_light_week(user_id, state)
        await self._uow.commit()

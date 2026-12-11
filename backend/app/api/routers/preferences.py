from datetime import date

from fastapi import APIRouter, Depends, status

from app.api.dependencies import get_container, get_current_user
from app.api.schemas.preferences import (
    CoachSettingsData,
    ProfileData,
    ProfileResponse,
    SettingsData,
    SettingsResponse,
    map_coach_to_response,
    map_data_to_coach,
    map_data_to_profile,
    map_data_to_user_settings,
    map_profile_to_response,
    map_settings_to_response,
)
from app.core.container import RequestContainer
from app.domain.entities.user import UserEntity

router = APIRouter(tags=["preferences"])


@router.get("/settings", response_model=SettingsResponse)
async def get_settings(
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> SettingsResponse:
    settings = await container.manage_preferences().settings(user.id)
    defaults = container.exercise_defaults()
    return map_settings_to_response(
        settings,
        defaults.rest_seconds(True),
        defaults.rest_seconds(False),
        container.rest_warmup_default(),
    )


@router.put("/settings", status_code=status.HTTP_204_NO_CONTENT)
async def save_settings(
    data: SettingsData,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    await container.manage_preferences().save_settings(user.id, map_data_to_user_settings(data))


@router.get("/coach-settings", response_model=CoachSettingsData)
async def get_coach_settings(
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> CoachSettingsData:
    return map_coach_to_response(await container.manage_preferences().coach(user.id))


@router.put("/coach-settings", status_code=status.HTTP_204_NO_CONTENT)
async def save_coach_settings(
    data: CoachSettingsData,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    await container.manage_preferences().save_coach(user.id, map_data_to_coach(data))


@router.get("/profile", response_model=ProfileResponse)
async def get_profile(
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> ProfileResponse:
    profile, exercises = await container.manage_preferences().profile(user.id)
    return map_profile_to_response(profile, exercises)


@router.put("/profile", status_code=status.HTTP_204_NO_CONTENT)
async def save_profile(
    data: ProfileData,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    await container.manage_preferences().save_profile(user.id, map_data_to_profile(data))


@router.post("/export", status_code=status.HTTP_204_NO_CONTENT)
async def export_data(
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    await container.export_data().execute(user.id, user.telegram_id, date.today())

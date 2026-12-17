import logging
from datetime import UTC, datetime

from fastapi import APIRouter, BackgroundTasks, Depends, Query, status

from app.api.dependencies import get_container, get_current_user
from app.api.schemas.workout import (
    AddExerciseRequest,
    HardshipRequest,
    NewSetRequest,
    OrderRequest,
    ProgressChangeResponse,
    ReasonRequest,
    ReplaceExerciseRequest,
    ReplacementData,
    RestAdjustRequest,
    RestoreExerciseRequest,
    SetValuesData,
    StartWorkoutRequest,
    SupersetRequest,
    WorkoutDetailsRequest,
    WorkoutResponse,
    map_data_to_details,
    map_data_to_values,
    map_to_replacement,
    map_view_to_response,
)
from app.core.container import RequestContainer
from app.domain.entities.user import UserEntity
from app.domain.entities.workout import Hardship
from app.domain.services.progress_message import progress_message

router = APIRouter(tags=["workouts"])
_logger = logging.getLogger(__name__)


async def _respond(container: RequestContainer, user_id: int, workout_id: int) -> WorkoutResponse:
    view = await container.read_workout().one(user_id, workout_id)
    return map_view_to_response(view, container.exercise_image_base_url(), datetime.now(UTC))


@router.get("/workouts/current", response_model=WorkoutResponse | None)
async def get_current_workout(
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> WorkoutResponse | None:
    now = datetime.now(UTC)
    view = await container.read_workout().current(user.id, now)
    if view is None:
        return None
    return map_view_to_response(view, container.exercise_image_base_url(), now)


@router.post("/workouts", response_model=WorkoutResponse)
async def start_workout(
    request: StartWorkoutRequest,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> WorkoutResponse:
    workout_id = await container.start_workout().execute(
        user.id,
        request.day_id,
        request.today,
        request.break_reason,
        datetime.now(UTC),
        request.minutes,
    )
    return await _respond(container, user.id, workout_id)


@router.get("/workouts/{workout_id}", response_model=WorkoutResponse)
async def get_workout(
    workout_id: int,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> WorkoutResponse:
    return await _respond(container, user.id, workout_id)


@router.put("/workouts/{workout_id}", response_model=WorkoutResponse)
async def save_workout_details(
    workout_id: int,
    request: WorkoutDetailsRequest,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> WorkoutResponse:
    await container.change_workout().save_details(user.id, workout_id, map_data_to_details(request))
    return await _respond(container, user.id, workout_id)


@router.post("/workouts/{workout_id}/finish", response_model=WorkoutResponse | None)
async def finish_workout(
    workout_id: int,
    background: BackgroundTasks,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> WorkoutResponse | None:
    kept = await container.finish_workout().execute(user.id, workout_id, datetime.now(UTC))
    if not kept:
        return None
    await _tell_progress(container, background, user, workout_id)
    return await _respond(container, user.id, workout_id)


async def _tell_progress(
    container: RequestContainer, background: BackgroundTasks, user: UserEntity, workout_id: int
) -> None:
    """The bot says which exercises changed their progress; never a reason to fail the finish."""
    try:
        coach = await container.preferences_repository().get_coach(user.id)
        if not coach.progress_messages:
            return
        changes = await container.get_progress_changes().execute(user.id, workout_id)
        text = progress_message(
            [(c.name, c.before.value, c.after.value) for c in changes], container.language
        )
        if text:
            background.add_task(_send, container, user.telegram_id, text)
    except Exception:
        _logger.exception("progress message failed")


async def _send(container: RequestContainer, telegram_id: int, text: str) -> None:
    try:
        await container.messenger.send_reminder(telegram_id, text, "", container.language)
    except Exception:
        _logger.warning("progress message was not sent", exc_info=True)


@router.get("/workouts/{workout_id}/progress-changes", response_model=list[ProgressChangeResponse])
async def get_progress_changes(
    workout_id: int,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> list[ProgressChangeResponse]:
    changes = await container.get_progress_changes().execute(user.id, workout_id)
    return [
        ProgressChangeResponse(
            exercise_id=c.exercise_id, name=c.name, before=c.before, after=c.after
        )
        for c in changes
    ]


@router.delete("/workouts/{workout_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_workout(
    workout_id: int,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    await container.change_workout().delete(user.id, workout_id)


@router.post("/workouts/{workout_id}/exercises", response_model=WorkoutResponse)
async def add_workout_exercise(
    workout_id: int,
    request: AddExerciseRequest,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> WorkoutResponse:
    await container.change_workout().add_exercise(user.id, workout_id, request.exercise_id)
    return await _respond(container, user.id, workout_id)


@router.put("/workouts/{workout_id}/order", response_model=WorkoutResponse)
async def reorder_workout(
    workout_id: int,
    request: OrderRequest,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> WorkoutResponse:
    await container.change_workout().reorder(user.id, workout_id, request.ids)
    return await _respond(container, user.id, workout_id)


@router.patch(
    "/workouts/{workout_id}/exercises/{workout_exercise_id}", response_model=WorkoutResponse
)
async def change_workout_exercise(
    workout_id: int,
    workout_exercise_id: int,
    request: SupersetRequest,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> WorkoutResponse:
    await container.change_workout().set_superset(
        user.id, workout_id, workout_exercise_id, request.superset_with_next
    )
    return await _respond(container, user.id, workout_id)


@router.delete(
    "/workouts/{workout_id}/exercises/{workout_exercise_id}", response_model=WorkoutResponse
)
async def remove_workout_exercise(
    workout_id: int,
    workout_exercise_id: int,
    reason: Hardship | None = None,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> WorkoutResponse:
    await container.change_workout().remove_exercise(
        user.id, workout_id, workout_exercise_id, reason
    )
    return await _respond(container, user.id, workout_id)


@router.put(
    "/workouts/{workout_id}/removed/{exercise_id}/reason",
    response_model=WorkoutResponse,
)
async def name_removed_exercise(
    workout_id: int,
    exercise_id: int,
    request: ReasonRequest,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> WorkoutResponse:
    await container.change_workout().name_removed(user.id, workout_id, exercise_id, request.reason)
    return await _respond(container, user.id, workout_id)


@router.put(
    "/workouts/{workout_id}/exercises/{workout_exercise_id}/hardship",
    response_model=WorkoutResponse,
)
async def ease_workout_exercise(
    workout_id: int,
    workout_exercise_id: int,
    request: HardshipRequest,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> WorkoutResponse:
    await container.change_workout().ease_exercise(
        user.id, workout_id, workout_exercise_id, request.reason, request.sets
    )
    return await _respond(container, user.id, workout_id)


@router.get(
    "/workouts/{workout_id}/exercises/{workout_exercise_id}/replacements",
    response_model=list[ReplacementData],
)
async def get_replacements(
    workout_id: int,
    workout_exercise_id: int,
    equipment: str | None = Query(None),
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> list[ReplacementData]:
    found = await container.change_workout().replacements(
        user.id, workout_id, workout_exercise_id, equipment
    )
    base_url = container.exercise_image_base_url()
    return [map_to_replacement(exercise, done, base_url) for exercise, done in found]


@router.post(
    "/workouts/{workout_id}/exercises/{workout_exercise_id}/replace",
    response_model=WorkoutResponse,
)
async def replace_workout_exercise(
    workout_id: int,
    workout_exercise_id: int,
    request: ReplaceExerciseRequest,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> WorkoutResponse:
    await container.change_workout().replace_exercise(
        user.id, workout_id, workout_exercise_id, request.exercise_id, request.reason
    )
    return await _respond(container, user.id, workout_id)


@router.post(
    "/workouts/{workout_id}/exercises/{workout_exercise_id}/sets", response_model=WorkoutResponse
)
async def add_set(
    workout_id: int,
    workout_exercise_id: int,
    request: NewSetRequest,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> WorkoutResponse:
    await container.log_sets().add(
        user.id,
        workout_id,
        workout_exercise_id,
        map_data_to_values(request),
        request.client_key,
        request.rest,
        datetime.now(UTC),
    )
    return await _respond(container, user.id, workout_id)


@router.put(
    "/workouts/{workout_id}/exercises/{workout_exercise_id}/sets/order",
    response_model=WorkoutResponse,
)
async def reorder_sets(
    workout_id: int,
    workout_exercise_id: int,
    request: OrderRequest,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> WorkoutResponse:
    await container.log_sets().reorder(user.id, workout_id, workout_exercise_id, request.ids)
    return await _respond(container, user.id, workout_id)


@router.put("/workouts/{workout_id}/sets/{set_id}", response_model=WorkoutResponse)
async def update_set(
    workout_id: int,
    set_id: int,
    request: SetValuesData,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> WorkoutResponse:
    await container.log_sets().update(user.id, workout_id, set_id, map_data_to_values(request))
    return await _respond(container, user.id, workout_id)


@router.delete("/workouts/{workout_id}/sets/{set_id}", response_model=WorkoutResponse | None)
async def delete_set(
    workout_id: int,
    set_id: int,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> WorkoutResponse | None:
    kept = await container.log_sets().delete(user.id, workout_id, set_id)
    return await _respond(container, user.id, workout_id) if kept else None


@router.post(
    "/workouts/{workout_id}/exercises/{workout_exercise_id}/rest-more",
    response_model=WorkoutResponse,
)
async def rest_more(
    workout_id: int,
    workout_exercise_id: int,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> WorkoutResponse:
    await container.control_rest().rest_more(
        user.id, workout_id, workout_exercise_id, datetime.now(UTC)
    )
    return await _respond(container, user.id, workout_id)


@router.post("/rest/adjust", status_code=status.HTTP_204_NO_CONTENT)
async def adjust_rest(
    request: RestAdjustRequest,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    await container.control_rest().adjust(user.id, request.delta, datetime.now(UTC))


@router.post("/rest/skip", status_code=status.HTTP_204_NO_CONTENT)
async def skip_rest(
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    await container.control_rest().skip(user.id)


@router.post("/rest/seen", status_code=status.HTTP_204_NO_CONTENT)
async def rest_seen(
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    await container.control_rest().seen(user.id)


@router.post("/workouts/{workout_id}/exercises/restore", response_model=WorkoutResponse)
async def restore_exercise(
    workout_id: int,
    request: RestoreExerciseRequest,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> WorkoutResponse:
    await container.change_workout().restore_exercise(user.id, workout_id, request.exercise_id)
    return await _respond(container, user.id, workout_id)


@router.post(
    "/workouts/{workout_id}/exercises/{workout_exercise_id}/stop", response_model=WorkoutResponse
)
async def stop_workout_exercise(
    workout_id: int,
    workout_exercise_id: int,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> WorkoutResponse:
    await container.change_workout().stop_exercise(user.id, workout_id, workout_exercise_id)
    return await _respond(container, user.id, workout_id)

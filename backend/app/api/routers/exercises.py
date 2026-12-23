from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.dependencies import get_container, get_current_user
from app.api.schemas.exercise import (
    EvenTargetsData,
    ExerciseCreatedResponse,
    ExerciseRequest,
    ExerciseResponse,
    ExerciseSettingsData,
    ExerciseSummaryResponse,
    GraphResponse,
    PlannedSetsRequest,
    map_card_to_response,
    map_data_to_settings,
    map_exercise_to_summary,
    map_graph_to_response,
    map_request_to_entity,
)
from app.api.schemas.why import WhyResponse, map_explanation_to_response
from app.application.use_cases.get_progress import Scope
from app.core.container import RequestContainer
from app.domain.entities.exercise import Equipment, Muscle
from app.domain.entities.user import UserEntity

router = APIRouter(prefix="/exercises", tags=["exercises"])


@router.get("", response_model=list[ExerciseSummaryResponse])
async def search_exercises(
    q: Annotated[str, Query(max_length=100)] = "",
    muscle: Muscle | None = None,
    equipment: Equipment | None = None,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> list[ExerciseSummaryResponse]:
    exercises, done = await container.search_exercises().execute(user.id, q, muscle, equipment)
    base_url = container.exercise_image_base_url()
    return [
        map_exercise_to_summary(exercise, exercise.id in done, base_url) for exercise in exercises
    ]


@router.post("", response_model=ExerciseCreatedResponse, status_code=status.HTTP_201_CREATED)
async def create_exercise(
    request: ExerciseRequest,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> ExerciseCreatedResponse:
    new_exercise = map_request_to_entity(request, user.id, container.exercise_defaults())
    created = await container.create_exercise().execute(new_exercise)
    return ExerciseCreatedResponse(id=created.id)


@router.get("/{exercise_id}", response_model=ExerciseResponse)
async def get_exercise(
    exercise_id: int,
    today: date | None = None,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> ExerciseResponse:
    # The user's calendar date; breaks are counted in whole days.
    card = await container.get_exercise().execute(user.id, exercise_id, today or date.today())
    return map_card_to_response(
        card, container.exercise_defaults(), container.exercise_image_base_url()
    )


@router.get("/{exercise_id}/graph", response_model=GraphResponse)
async def get_exercise_graph(
    exercise_id: int,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> GraphResponse:
    points = await container.get_exercise_graph().execute(user.id, exercise_id)
    return map_graph_to_response(points)


@router.get("/{exercise_id}/why", response_model=WhyResponse)
async def explain_progress(
    exercise_id: int,
    today: date | None = None,
    scope: Scope = "stage",
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> WhyResponse:
    found = await container.explain_progress().execute(
        user.id, exercise_id, today or date.today(), scope
    )
    return map_explanation_to_response(found)


@router.put("/{exercise_id}", status_code=status.HTTP_204_NO_CONTENT)
async def update_exercise(
    exercise_id: int,
    request: ExerciseRequest,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    changes = map_request_to_entity(request, user.id, container.exercise_defaults())
    await container.update_exercise().execute(exercise_id, changes)


@router.delete("/{exercise_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_exercise(
    exercise_id: int,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    await container.delete_exercise().execute(user.id, exercise_id)


@router.put("/{exercise_id}/settings", status_code=status.HTTP_204_NO_CONTENT)
async def save_exercise_settings(
    exercise_id: int,
    data: ExerciseSettingsData,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    await container.save_exercise_settings().execute(
        user.id, exercise_id, map_data_to_settings(data)
    )


@router.put("/{exercise_id}/planned-sets", status_code=status.HTTP_204_NO_CONTENT)
async def change_planned_sets(
    exercise_id: int,
    request: PlannedSetsRequest,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    await container.change_planned_sets().execute(user.id, exercise_id, request.sets, request.reps)


@router.put("/{exercise_id}/even-targets", status_code=status.HTTP_204_NO_CONTENT)
async def set_even_targets(
    exercise_id: int,
    data: EvenTargetsData,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    """Back to the former targets for one exercise, or even targets again."""
    await container.save_exercise_settings().set_even_targets(user.id, exercise_id, data.on)


@router.put("/{exercise_id}/range-kept", status_code=status.HTTP_204_NO_CONTENT)
async def keep_range(
    exercise_id: int,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    await container.save_exercise_settings().keep_range(user.id, exercise_id)

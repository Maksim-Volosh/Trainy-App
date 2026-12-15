from decimal import Decimal

from fastapi import APIRouter, Depends

from app.api.dependencies import get_container, get_current_user
from app.api.schemas.body_weight import BodyWeightData, BodyWeightRequest, map_entity_to_data
from app.api.schemas.user import ErrorResponse
from app.core.container import RequestContainer
from app.domain.entities.user import UserEntity

router = APIRouter(tags=["body weight"])


@router.get("/me/weights", response_model=list[BodyWeightData])
async def list_weights(
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> list[BodyWeightData]:
    items = await container.list_body_weights().execute(user.id)
    return [map_entity_to_data(item) for item in items]


@router.post("/me/weights", response_model=list[BodyWeightData])
async def add_weight(
    data: BodyWeightRequest,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> list[BodyWeightData]:
    items = await container.record_body_weight().execute(
        user.id, data.today, Decimal(str(data.kg)).quantize(Decimal("0.1")), data.weighed_on
    )
    return [map_entity_to_data(item) for item in items]


@router.delete(
    "/me/weights/{weighing_id}",
    response_model=list[BodyWeightData],
    responses={404: {"model": ErrorResponse}},
)
async def delete_weight(
    weighing_id: int,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> list[BodyWeightData]:
    items = await container.delete_body_weight().execute(user.id, weighing_id)
    return [map_entity_to_data(item) for item in items]

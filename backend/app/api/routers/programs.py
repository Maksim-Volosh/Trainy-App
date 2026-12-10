from fastapi import APIRouter, Depends, status

from app.api.dependencies import get_container, get_current_user
from app.api.schemas.program import (
    ProgramDefaultsResponse,
    ProgramRequest,
    ProgramResponse,
    ProgramSummaryResponse,
    map_config_to_defaults,
    map_program_to_response,
    map_request_to_draft,
    map_summary_to_response,
)
from app.core.container import RequestContainer
from app.domain.entities.user import UserEntity

router = APIRouter(prefix="/programs", tags=["programs"])


@router.get("", response_model=list[ProgramSummaryResponse])
async def list_programs(
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> list[ProgramSummaryResponse]:
    programs = await container.manage_programs().list_all(user.id)
    return [map_summary_to_response(program) for program in programs]


@router.get("/defaults", response_model=ProgramDefaultsResponse)
async def get_defaults(
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> ProgramDefaultsResponse:
    return map_config_to_defaults(container.engine_config())


@router.post("", response_model=ProgramResponse, status_code=status.HTTP_201_CREATED)
async def create_program(
    request: ProgramRequest,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> ProgramResponse:
    program_id = await container.save_program().execute(
        user.id, None, map_request_to_draft(request)
    )
    return map_program_to_response(await container.manage_programs().get(user.id, program_id))


@router.get("/{program_id}", response_model=ProgramResponse)
async def get_program(
    program_id: int,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> ProgramResponse:
    return map_program_to_response(await container.manage_programs().get(user.id, program_id))


@router.put("/{program_id}", response_model=ProgramResponse)
async def replace_program(
    program_id: int,
    request: ProgramRequest,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> ProgramResponse:
    await container.save_program().execute(user.id, program_id, map_request_to_draft(request))
    return map_program_to_response(await container.manage_programs().get(user.id, program_id))


@router.post("/{program_id}/activate", status_code=status.HTTP_204_NO_CONTENT)
async def activate_program(
    program_id: int,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    await container.manage_programs().activate(user.id, program_id)


@router.delete("/{program_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_program(
    program_id: int,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    await container.manage_programs().delete(user.id, program_id)

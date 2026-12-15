from fastapi import APIRouter, Depends, Query, status

from app.api.dependencies import get_container, get_current_user
from app.api.schemas.analysis import (
    AnalysisResponse,
    ImprovementResponse,
    ImprovePreviewResponse,
    ImproveRequest,
    map_lengths_to_response,
    map_request_to_choices,
    map_result_to_response,
    map_suggestions_to_response,
)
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
from app.api.schemas.template import (
    CatalogProgramResponse,
    TemplatePreviewResponse,
    map_catalog_item_to_response,
    map_preview_to_response,
)
from app.core.container import RequestContainer
from app.domain.entities.user import UserEntity

router = APIRouter(prefix="/programs", tags=["programs"])
templates_router = APIRouter(prefix="/templates", tags=["programs"])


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


@templates_router.get("/preview", response_model=TemplatePreviewResponse)
async def preview_template(
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> TemplatePreviewResponse:
    return map_preview_to_response(await container.program_from_template().preview(user.id))


@templates_router.get("/catalog", response_model=list[CatalogProgramResponse])
async def get_catalog(
    days_per_week: int | None = Query(default=None, ge=1, le=7),
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> list[CatalogProgramResponse]:
    items = await container.program_from_template().catalog(user.id, days_per_week)
    return [map_catalog_item_to_response(item) for item in items]


@router.post(
    "/from-catalog/{catalog_id}",
    response_model=ProgramResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_from_catalog(
    catalog_id: str,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> ProgramResponse:
    program_id = await container.program_from_template().take_catalog(user.id, catalog_id)
    return map_program_to_response(await container.manage_programs().get(user.id, program_id))


@router.post("/from-template", response_model=ProgramResponse, status_code=status.HTTP_201_CREATED)
async def create_from_template(
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> ProgramResponse:
    program_id = await container.program_from_template().take(user.id)
    return map_program_to_response(await container.manage_programs().get(user.id, program_id))


@router.get("/{program_id}/analysis", response_model=AnalysisResponse)
async def analyze_program(
    program_id: int,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> AnalysisResponse:
    return map_result_to_response(await container.analyze_program().execute(user.id, program_id))


@router.get("/{program_id}/improvement", response_model=ImprovementResponse)
async def get_improvement(
    program_id: int,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> ImprovementResponse:
    return map_suggestions_to_response(
        await container.improve_program().suggestions(user.id, program_id)
    )


@router.post("/{program_id}/improvement/preview", response_model=ImprovePreviewResponse)
async def preview_improvement(
    program_id: int,
    request: ImproveRequest,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> ImprovePreviewResponse:
    lengths = await container.improve_program().preview(
        user.id, program_id, map_request_to_choices(request), request.time
    )
    return map_lengths_to_response(lengths)


@router.post(
    "/{program_id}/improvement",
    response_model=ProgramResponse,
    status_code=status.HTTP_201_CREATED,
)
async def apply_improvement(
    program_id: int,
    request: ImproveRequest,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> ProgramResponse:
    new_id = await container.improve_program().apply(
        user.id, program_id, map_request_to_choices(request), request.time
    )
    return map_program_to_response(await container.manage_programs().get(user.id, new_id))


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

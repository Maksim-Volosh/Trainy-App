from fastapi import APIRouter, Depends, status

from app.api.dependencies import get_container, get_current_user
from app.api.schemas.imports import (
    ApplyImportRequest,
    ImportPreviewResponse,
    ImportReportResponse,
    ImportRequest,
    map_preview_to_response,
    map_report_to_response,
)
from app.core.container import RequestContainer
from app.domain.entities.imports import NewImportEntity
from app.domain.entities.user import UserEntity

router = APIRouter(prefix="/imports", tags=["imports"])


@router.post("", response_model=ImportPreviewResponse, status_code=status.HTTP_201_CREATED)
async def upload_import(
    request: ImportRequest,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> ImportPreviewResponse:
    new_import = NewImportEntity(user.id, request.filename, request.content)
    return map_preview_to_response(await container.upload_import().execute(new_import))


@router.get("/pending", response_model=ImportPreviewResponse | None)
async def get_pending_import(
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> ImportPreviewResponse | None:
    preview = await container.preview_import().execute_pending(user.id)
    return None if preview is None else map_preview_to_response(preview)


@router.post("/{import_id}/apply", response_model=ImportReportResponse)
async def apply_import(
    import_id: int,
    request: ApplyImportRequest,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> ImportReportResponse:
    choices = {choice.name: choice.exercise_id for choice in request.choices}
    report = await container.apply_import().execute(user.id, import_id, choices)
    return map_report_to_response(report)

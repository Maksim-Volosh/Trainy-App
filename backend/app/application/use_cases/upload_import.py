from app.application.use_cases.preview_import import PreviewImport
from app.domain.entities.imports import ImportPreview, NewImportEntity
from app.domain.interfaces.import_repository import IImportRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork


class UploadImport:
    def __init__(
        self, imports: IImportRepository, preview: PreviewImport, uow: IUnitOfWork
    ) -> None:
        self._imports = imports
        self._preview = preview
        self._uow = uow

    async def execute(self, new_import: NewImportEntity) -> ImportPreview:
        stored = await self._imports.create(new_import)
        # A file that cannot be parsed raises here and is not kept.
        preview = await self._preview.execute(stored)
        await self._uow.commit()
        return preview

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.imports import ImportEntity, NewImportEntity
from app.domain.interfaces.import_repository import IImportRepository
from app.infrastructure.models import ImportModel


def map_model_to_entity(model: ImportModel) -> ImportEntity:
    return ImportEntity(
        id=model.id,
        user_id=model.user_id,
        filename=model.filename,
        content=model.content,
        mapping=model.mapping,
    )


class ImportRepository(IImportRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, new_import: NewImportEntity) -> ImportEntity:
        model = ImportModel(
            user_id=new_import.user_id,
            filename=new_import.filename,
            content=new_import.content,
        )
        self._session.add(model)
        await self._session.flush()
        return map_model_to_entity(model)

    async def get(self, import_id: int, user_id: int) -> ImportEntity | None:
        statement = select(ImportModel).where(
            ImportModel.id == import_id, ImportModel.user_id == user_id
        )
        model = await self._session.scalar(statement)
        return None if model is None else map_model_to_entity(model)

    async def get_latest(self, user_id: int) -> ImportEntity | None:
        statement = (
            select(ImportModel)
            .where(ImportModel.user_id == user_id)
            .order_by(ImportModel.id.desc())
            .limit(1)
        )
        model = await self._session.scalar(statement)
        return None if model is None else map_model_to_entity(model)

    async def get_applied_mappings(self, user_id: int) -> dict[str, int]:
        statement = (
            select(ImportModel.mapping)
            .where(ImportModel.user_id == user_id, ImportModel.mapping.is_not(None))
            .order_by(ImportModel.id)
        )
        mappings: dict[str, int] = {}
        for mapping in await self._session.scalars(statement):
            mappings.update(mapping or {})
        return mappings

    async def mark_applied(self, import_id: int, mapping: dict[str, int]) -> None:
        statement = update(ImportModel).where(ImportModel.id == import_id).values(mapping=mapping)
        await self._session.execute(statement)

import asyncio
from logging.config import fileConfig

from sqlalchemy import Connection
from sqlalchemy.ext.asyncio import create_async_engine

from alembic import context
from app.core.config import Settings
from app.infrastructure import models  # noqa: F401  # registers the tables
from app.infrastructure.db import Base

if context.config.config_file_name:
    fileConfig(context.config.config_file_name)


def include_name(name: str | None, type_: str, parent_names: object) -> bool:
    # The version table of the second history (alembic_exp) is not a model.
    return not (type_ == "table" and name == "alembic_version_exp")


def run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection, target_metadata=Base.metadata, include_name=include_name
    )
    with context.begin_transaction():
        context.run_migrations()


async def run() -> None:
    engine = create_async_engine(Settings().database_url)
    async with engine.connect() as connection:
        await connection.run_sync(run_migrations)
    await engine.dispose()


asyncio.run(run())

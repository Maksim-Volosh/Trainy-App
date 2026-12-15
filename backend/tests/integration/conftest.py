import asyncio
import os
from collections.abc import AsyncIterator, Callable, Iterator
from pathlib import Path

import asyncpg
import pytest
from alembic.config import Config
from httpx import ASGITransport, AsyncClient

from alembic import command
from app.core.config import Settings
from app.core.container import Container
from app.main import create_app
from tests.init_data import sign_init_data

BACKEND = Path(__file__).resolve().parents[2]
ALLOWED_ID = 42
OTHER_ID = 43

InitDataFactory = Callable[..., str]


def _load_test_env() -> None:
    env_file = BACKEND / ".env.test"
    if not env_file.exists():
        pytest.skip("backend/.env.test is missing: copy .env.test.example")
    for line in env_file.read_text().splitlines():
        if line and not line.startswith("#"):
            key, value = line.split("=", 1)
            os.environ[key] = value


@pytest.fixture(scope="session")
def settings() -> Iterator[Settings]:
    _load_test_env()
    os.environ["ALLOWED_TELEGRAM_IDS"] = f"{ALLOWED_ID},{OTHER_ID}"
    os.environ["ADMIN_TELEGRAM_IDS"] = str(ALLOWED_ID)
    settings = Settings()
    if not settings.postgres_db.endswith("_test_db"):
        pytest.exit("Refusing to run tests against a database not ending in _test_db", 1)
    yield settings


@pytest.fixture(scope="session")
def migrated_database(settings: Settings) -> Iterator[None]:
    async def run(query: str, database: str, *args: str) -> object:
        connection = await asyncpg.connect(
            host=settings.postgres_host,
            port=settings.postgres_port,
            user=settings.postgres_user,
            password=settings.postgres_password.get_secret_value(),
            database=database,
        )
        try:
            return await connection.fetchval(query, *args)
        finally:
            await connection.close()

    def empty() -> None:
        for query in ("DROP SCHEMA public CASCADE", "CREATE SCHEMA public"):
            asyncio.run(run(query, settings.postgres_db))

    query = "SELECT 1 FROM pg_database WHERE datname = $1"
    if not asyncio.run(run(query, "postgres", settings.postgres_db)):
        asyncio.run(run(f'CREATE DATABASE "{settings.postgres_db}"', "postgres"))
    shared = Config(str(BACKEND / "alembic.ini"))
    own = Config(str(BACKEND / "alembic_exp.ini"))
    empty()
    # The round trip also proves that every revision has a working downgrade.
    command.upgrade(shared, "head")
    command.upgrade(own, "head")
    command.downgrade(own, "base")
    command.downgrade(shared, "base")
    command.upgrade(shared, "head")
    command.upgrade(own, "head")
    command.check(shared)
    command.check(own)
    yield
    # The tests of `main` use the same database and know nothing of the second history.
    empty()


@pytest.fixture
async def database(
    settings: Settings, migrated_database: None
) -> AsyncIterator[asyncpg.Connection]:
    connection = await asyncpg.connect(
        host=settings.postgres_host,
        port=settings.postgres_port,
        user=settings.postgres_user,
        password=settings.postgres_password.get_secret_value(),
        database=settings.postgres_db,
    )
    # Cascades to custom exercises and settings; the seeded library stays.
    await connection.execute("DELETE FROM users")
    yield connection
    await connection.close()


@pytest.fixture
async def client(settings: Settings, database: asyncpg.Connection) -> AsyncIterator[AsyncClient]:
    app = create_app()
    app.state.container = Container(settings)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
    await app.state.container.close()


@pytest.fixture
def make_init_data(settings: Settings) -> InitDataFactory:
    # The signature algorithm itself is checked against openssl in the unit tests.
    def make(telegram_id: int, first_name: str = "Макс") -> str:
        token = settings.bot_token.get_secret_value()
        return sign_init_data(token, telegram_id, first_name)

    return make

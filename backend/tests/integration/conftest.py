import hashlib
import hmac
import json
import os
import time
from collections.abc import AsyncIterator, Callable, Iterator
from pathlib import Path
from urllib.parse import urlencode

import asyncpg
import pytest
from alembic.config import Config
from httpx import ASGITransport, AsyncClient

from alembic import command
from app.core.config import Settings
from app.core.container import Container
from app.main import create_app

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
    settings = Settings()
    if not settings.postgres_db.endswith("_test_db"):
        pytest.exit("Refusing to run tests against a database not ending in _test_db", 1)
    yield settings


@pytest.fixture(scope="session")
def migrated_database(settings: Settings) -> None:
    import asyncio

    async def create_database() -> None:
        connection = await asyncpg.connect(
            host=settings.postgres_host,
            port=settings.postgres_port,
            user=settings.postgres_user,
            password=settings.postgres_password.get_secret_value(),
            database="postgres",
        )
        try:
            query = "SELECT 1 FROM pg_database WHERE datname = $1"
            if not await connection.fetchval(query, settings.postgres_db):
                await connection.execute(f'CREATE DATABASE "{settings.postgres_db}"')
        finally:
            await connection.close()

    asyncio.run(create_database())
    config = Config(str(BACKEND / "alembic.ini"))
    # The round trip also proves that every revision has a working downgrade.
    command.upgrade(config, "head")
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    command.check(config)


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
        fields = {
            "auth_date": str(int(time.time())),
            "user": json.dumps({"id": telegram_id, "first_name": first_name}),
        }
        token = settings.bot_token.get_secret_value().encode()
        secret = hmac.new(b"WebAppData", token, hashlib.sha256).digest()
        check_string = "\n".join(f"{key}={value}" for key, value in sorted(fields.items()))
        fields["hash"] = hmac.new(secret, check_string.encode(), hashlib.sha256).hexdigest()
        return urlencode(fields)

    return make

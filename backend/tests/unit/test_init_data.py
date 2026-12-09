"""Hashes below were computed with openssl, not with the code under test:

secret = HMAC_SHA256(key="WebAppData", message=BOT_TOKEN)
hash   = HMAC_SHA256(key=secret, message="auth_date=...\nuser=...")
"""

from urllib.parse import urlencode

import pytest

from app.application.services.init_data import InitDataVerifier
from app.domain.entities.user import NewUserEntity
from app.domain.exceptions import InvalidInitDataError

BOT_TOKEN = "123456:test-token"
AUTH_DATE = "1700000000"
USER = '{"id":42,"first_name":"Макс"}'
HASH = "1148fde64c3d9bea5dbcfd9cf62fd83c16fd8760e924c2d8d96bace68a1f5789"
FOREVER = 10**10


def build(**fields: str) -> str:
    return urlencode({"auth_date": AUTH_DATE, "user": USER, "hash": HASH} | fields)


def test_valid_init_data() -> None:
    user = InitDataVerifier(BOT_TOKEN, FOREVER).verify(build())

    assert user == NewUserEntity(telegram_id=42, first_name="Макс")


def test_expired_init_data() -> None:
    with pytest.raises(InvalidInitDataError):
        InitDataVerifier(BOT_TOKEN, ttl_seconds=60).verify(build())


def test_other_bot_token() -> None:
    with pytest.raises(InvalidInitDataError):
        InitDataVerifier("654321:other-token", FOREVER).verify(build())


@pytest.mark.parametrize(
    "init_data",
    [
        "",
        "garbage",
        "a=1&b",
        "hash=",
        "hash=привет",
        build(user='{"id":43,"first_name":"Eve"}'),
        build(hash="0" * 64),
        urlencode({"auth_date": AUTH_DATE, "user": USER}),
    ],
)
def test_invalid_init_data(init_data: str) -> None:
    with pytest.raises(InvalidInitDataError):
        InitDataVerifier(BOT_TOKEN, FOREVER).verify(init_data)

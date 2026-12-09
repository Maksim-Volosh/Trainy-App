import hashlib
import hmac
import json
import time
from urllib.parse import parse_qsl

from app.domain.entities.user import NewUserEntity
from app.domain.exceptions import InvalidInitDataError


class InitDataVerifier:
    """Checks Telegram Mini App initData as described in the Telegram documentation."""

    def __init__(self, bot_token: str, ttl_seconds: int) -> None:
        self._secret = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
        self._ttl_seconds = ttl_seconds

    def verify(self, init_data: str) -> NewUserEntity:
        try:
            pairs = dict(parse_qsl(init_data, keep_blank_values=True, strict_parsing=True))
            received_hash = pairs.pop("hash")
            check_string = "\n".join(f"{key}={value}" for key, value in sorted(pairs.items()))
            expected_hash = hmac.new(self._secret, check_string.encode(), hashlib.sha256)
            if not hmac.compare_digest(expected_hash.hexdigest().encode(), received_hash.encode()):
                raise InvalidInitDataError
            if time.time() - int(pairs["auth_date"]) > self._ttl_seconds:
                raise InvalidInitDataError
            user = json.loads(pairs["user"])
            return NewUserEntity(telegram_id=int(user["id"]), first_name=str(user["first_name"]))
        except (ValueError, KeyError, TypeError) as error:
            raise InvalidInitDataError from error

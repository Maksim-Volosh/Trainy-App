"""A signed Telegram initData, for the tests and the rollback check."""

import hashlib
import hmac
import json
import time
from urllib.parse import urlencode


def sign_init_data(bot_token: str, telegram_id: int, first_name: str) -> str:
    fields = {
        "auth_date": str(int(time.time())),
        "user": json.dumps({"id": telegram_id, "first_name": first_name}),
    }
    secret = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    check_string = "\n".join(f"{key}={value}" for key, value in sorted(fields.items()))
    fields["hash"] = hmac.new(secret, check_string.encode(), hashlib.sha256).hexdigest()
    return urlencode(fields)

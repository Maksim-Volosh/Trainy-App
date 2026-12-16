from dataclasses import dataclass


@dataclass(frozen=True)
class NewUserEntity:
    telegram_id: int
    first_name: str


@dataclass(frozen=True)
class UserEntity:
    id: int
    telegram_id: int
    first_name: str
    # The version of the documents the user agreed to; None if they have not yet.
    consent_version: str | None = None
    # "ru" or "en", as the app last told; None until it does.
    language: str | None = None

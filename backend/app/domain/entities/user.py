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

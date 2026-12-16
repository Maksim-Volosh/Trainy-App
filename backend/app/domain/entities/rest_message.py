from dataclasses import dataclass


@dataclass(frozen=True)
class RestMessageEntity:
    id: int
    telegram_id: int
    exercise_name: str
    set_number: int
    message_id: int | None  # None until sent
    language: str  # of the user's interface

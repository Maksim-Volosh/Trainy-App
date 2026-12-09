from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class NewSuggestionEntity:
    """A shown suggestion, kept to tune the engine; what was done is filled in later."""

    user_id: int
    exercise_id: int
    engine_version: str
    facts: dict[str, Any]
    decision: dict[str, Any]
    key: str  # equal for the same facts and decision

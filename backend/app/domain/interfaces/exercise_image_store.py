from abc import ABC, abstractmethod


class IExerciseImageStore(ABC):
    """Pictures of the user's own exercises, kept for good and opened by an unguessable name."""

    @abstractmethod
    def save(self, image: bytes) -> str:
        """Store a JPEG and return its unguessable token."""

    @abstractmethod
    def read(self, token: str) -> bytes | None: ...

    @abstractmethod
    def delete(self, token: str) -> None: ...

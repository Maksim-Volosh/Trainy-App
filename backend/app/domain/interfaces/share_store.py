from abc import ABC, abstractmethod


class IShareStore(ABC):
    """Pictures to share to a story: Telegram fetches them by a public address."""

    @abstractmethod
    def save(self, image: bytes) -> str:
        """Store a PNG and return its unguessable token."""

    @abstractmethod
    def read(self, token: str) -> bytes | None:
        """The picture, or None when the token is unknown or has expired."""

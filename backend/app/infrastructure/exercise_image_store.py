import secrets
from pathlib import Path

from app.domain.interfaces.exercise_image_store import IExerciseImageStore

_TOKEN_LENGTH = 43  # 32 random bytes in URL-safe base64


class FileExerciseImageStore(IExerciseImageStore):
    def __init__(self, directory: Path) -> None:
        self._directory = directory

    def _path(self, token: str) -> Path | None:
        # The token goes into a path: only what this store itself could have made.
        valid = len(token) == _TOKEN_LENGTH and all(c.isalnum() or c in "-_" for c in token)
        return self._directory / f"{token}.jpg" if valid else None

    def save(self, image: bytes) -> str:
        self._directory.mkdir(parents=True, exist_ok=True)
        token = secrets.token_urlsafe(32)
        (self._directory / f"{token}.jpg").write_bytes(image)
        return token

    def read(self, token: str) -> bytes | None:
        path = self._path(token)
        return path.read_bytes() if path is not None and path.is_file() else None

    def delete(self, token: str) -> None:
        path = self._path(token)
        if path is not None:
            path.unlink(missing_ok=True)

import secrets
import time
from pathlib import Path

from app.domain.interfaces.share_store import IShareStore

_TOKEN_LENGTH = 43  # 32 random bytes in URL-safe base64


class FileShareStore(IShareStore):
    def __init__(self, directory: Path, ttl_seconds: int) -> None:
        self._directory = directory
        self._ttl = ttl_seconds

    def _path(self, token: str) -> Path | None:
        # The token goes into a path: only what this store itself could have made.
        valid = len(token) == _TOKEN_LENGTH and all(c.isalnum() or c in "-_" for c in token)
        return self._directory / f"{token}.png" if valid else None

    def _sweep(self) -> None:
        limit = time.time() - self._ttl
        for old in self._directory.glob("*.png"):
            if old.stat().st_mtime < limit:
                old.unlink(missing_ok=True)

    def save(self, image: bytes) -> str:
        self._directory.mkdir(parents=True, exist_ok=True)
        self._sweep()
        token = secrets.token_urlsafe(32)
        (self._directory / f"{token}.png").write_bytes(image)
        return token

    def read(self, token: str) -> bytes | None:
        path = self._path(token)
        if path is None or not path.is_file() or path.stat().st_mtime < time.time() - self._ttl:
            return None
        return path.read_bytes()

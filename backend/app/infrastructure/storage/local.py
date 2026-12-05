import asyncio
from pathlib import Path


class InvalidStorageKeyError(ValueError):
    """Raised when a storage key would escape the configured storage root."""


class LocalStorage:
    """Local filesystem storage used for development."""

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root).resolve()

    def _path_for_key(self, key: str) -> Path:
        path = (self.root / key).resolve()
        try:
            path.relative_to(self.root)
        except ValueError:
            raise InvalidStorageKeyError("Storage key escapes the configured root") from None
        return path

    async def put(self, key: str, content: bytes) -> str:
        path = self._path_for_key(key)

        def write_file() -> None:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)

        await asyncio.to_thread(write_file)
        return key

    async def delete(self, key: str) -> None:
        path = self._path_for_key(key)
        await asyncio.to_thread(path.unlink, missing_ok=True)

    async def get(self, key: str) -> bytes:
        """Read an object while enforcing the same storage-root boundary as writes."""

        path = self._path_for_key(key)
        return await asyncio.to_thread(path.read_bytes)

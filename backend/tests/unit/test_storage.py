import asyncio

import pytest

from app.infrastructure.storage.local import InvalidStorageKeyError, LocalStorage


def test_local_storage_round_trip_and_path_escape_protection(tmp_path) -> None:
    storage = LocalStorage(tmp_path)

    async def exercise() -> None:
        await storage.put("workspace/document.txt", b"hello")
        assert (tmp_path / "workspace" / "document.txt").read_bytes() == b"hello"
        await storage.delete("workspace/document.txt")
        assert not (tmp_path / "workspace" / "document.txt").exists()

    asyncio.run(exercise())

    async def escape() -> None:
        await storage.put("../outside.txt", b"not allowed")

    with pytest.raises(InvalidStorageKeyError):
        asyncio.run(escape())

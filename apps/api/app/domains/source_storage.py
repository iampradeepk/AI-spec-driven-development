import asyncio
from pathlib import Path
from typing import Protocol
from uuid import UUID


class SourceStorage(Protocol):
    async def save(self, feature_id: UUID, source_id: UUID, filename: str, data: bytes) -> str: ...

    async def read(self, storage_key: str) -> bytes: ...


class LocalSourceStorage:
    def __init__(self, root: str):
        self.root = Path(root).resolve()

    async def save(self, feature_id: UUID, source_id: UUID, filename: str, data: bytes) -> str:
        safe_name = Path(filename).name
        relative = Path(str(feature_id)) / str(source_id) / safe_name
        destination = (self.root / relative).resolve()
        if self.root not in destination.parents:
            raise ValueError("Invalid storage path")
        await asyncio.to_thread(destination.parent.mkdir, parents=True, exist_ok=True)
        await asyncio.to_thread(destination.write_bytes, data)
        return relative.as_posix()

    async def read(self, storage_key: str) -> bytes:
        source_path = (self.root / storage_key).resolve()
        if self.root not in source_path.parents:
            raise ValueError("Invalid storage path")
        return await asyncio.to_thread(source_path.read_bytes)

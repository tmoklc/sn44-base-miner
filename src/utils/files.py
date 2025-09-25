from __future__ import annotations

import asyncio
import hashlib
import os
from pathlib import Path


_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_DEFAULT_STORAGE = _PROJECT_ROOT / "data"
STORAGE_DIR = Path(os.getenv("BASE_MINER_STORAGE", str(_DEFAULT_STORAGE))).absolute()
STORAGE_DIR.mkdir(parents=True, exist_ok=True)


async def save_bytes_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    loop = asyncio.get_event_loop()
    await loop.run_in_executor(None, tmp.write_bytes, data)
    tmp.replace(path)


async def read_bytes(path: Path) -> bytes:
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, path.read_bytes)


async def file_sha256(path: Path) -> str:
    loop = asyncio.get_event_loop()

    def _hash() -> str:
        h = hashlib.sha256()
        with path.open("rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
        return h.hexdigest()

    return await loop.run_in_executor(None, _hash)



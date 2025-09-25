from __future__ import annotations

import asyncio
import os
from pathlib import Path

import httpx
from fastapi import FastAPI, APIRouter, Response
from uvicorn import Config, Server

from utils.crypto import AESGCMKey, encrypt_file_aes_gcm


TEST_VIDEO_URL = "https://scoredata.me/chunks/1e6641dd6c344a3795878840f8009b.mp4"
STATE_DIR = Path(os.getenv("TMPDIR", "/tmp")) / "base_miner_func"
STATE_DIR.mkdir(parents=True, exist_ok=True)


class LocalEncryptedServer:
    def __init__(self, enc_path: Path):
        self.enc_path = enc_path
        self._app = FastAPI()
        router = APIRouter()

        @router.get("/enc")
        def get_file():
            return Response(content=self.enc_path.read_bytes(), media_type="application/octet-stream")

        self._app.include_router(router)
        self._server: Server | None = None
        self.url = "http://127.0.0.1:8901/enc"

    async def __aenter__(self):
        self._server = Server(Config(self._app, host="0.0.0.0", port=8901, log_level="warning"))
        asyncio.get_event_loop().create_task(self._server.serve())
        await asyncio.sleep(0.2)
        return self

    async def __aexit__(self, *exc):
        if self._server:
            await self._server.shutdown()


async def _run() -> None:
    os.environ.setdefault("BASE_MINER_TEST_MODE", "1")

    async with httpx.AsyncClient() as client:
        r = await client.get(TEST_VIDEO_URL)
        r.raise_for_status()
        orig = STATE_DIR / "video.mp4"
        orig.write_bytes(r.content)

    key = AESGCMKey.generate()
    nonce = os.urandom(12)
    (STATE_DIR / "key.b64").write_text(key.to_b64())
    (STATE_DIR / "nonce.b64").write_text(__import__("base64").urlsafe_b64encode(nonce).decode())

    enc = STATE_DIR / "video.enc"
    await encrypt_file_aes_gcm(orig, enc, key, nonce)

    async with LocalEncryptedServer(enc) as srv:
        service_url = os.getenv("BASE_MINER_URL", "http://localhost:8102")
        download_url = os.getenv("TEST_DOWNLOAD_URL", "http://host.docker.internal:8901/enc")
        async with httpx.AsyncClient(base_url=service_url, timeout=1200.0) as c:
            cid = 222
            r1 = await c.post("/download", json={"challenge_id": cid, "url": download_url})
            assert r1.status_code == 200, r1.text
            assert r1.json().get("downloaded") is True


def test_download():
    asyncio.run(_run())


if __name__ == "__main__":
    asyncio.run(_run())


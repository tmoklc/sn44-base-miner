from __future__ import annotations

import asyncio
import base64
import os
import sys
from pathlib import Path
import httpx
from fastapi import FastAPI, APIRouter, Response
from uvicorn import Config, Server
from utils.crypto import AESGCMKey, encrypt_file_aes_gcm  


TEST_VIDEO_URL = "https://scoredata.me/chunks/1e6641dd6c344a3795878840f8009b.mp4"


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


async def main() -> int:
    tmp_dir = Path(os.getenv("TMPDIR", "/tmp")) / "base_miner_flow"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    try:
        async with httpx.AsyncClient() as client:
            r = await client.get(TEST_VIDEO_URL)
            r.raise_for_status()
            orig = tmp_dir / "video.mp4"
            orig.write_bytes(r.content)

        key = AESGCMKey.generate()
        nonce = os.urandom(12)
        enc = tmp_dir / "video.enc"
        await encrypt_file_aes_gcm(orig, enc, key, nonce)

        async with LocalEncryptedServer(enc) as srv:
            service_url = os.getenv("BASE_MINER_URL", "http://localhost:8102")
            download_url = os.getenv("TEST_DOWNLOAD_URL", "http://host.docker.internal:8901/enc")
            async with httpx.AsyncClient(base_url=service_url, timeout=1200.0) as c:
                cid = 123
                r1 = await c.post("/download", json={"challenge_id": cid, "url": download_url})
                if r1.status_code != 200 or not r1.json().get("downloaded"):
                    print("/download failed:", r1.status_code, r1.text)
                    return 1

                r2 = await c.post(
                    "/challenge/soccer",
                    json={
                        "challenge_id": cid,
                        "key_b64": key.to_b64(),
                        "nonce_b64": base64.urlsafe_b64encode(nonce).decode(),
                    },
                )
                if r2.status_code != 200:
                    print("/challenge/soccer failed:", r2.status_code, r2.text)
                    return 1
                body = r2.json()
                frames = len((body.get("results") or {}).get("frames", []))
                print(f"OK: challenge_id={body.get('challenge_id')} frames={frames}")
                return 0
    finally:
        try:
            for p in tmp_dir.glob("*"):
                p.unlink(missing_ok=True)
            tmp_dir.rmdir()
        except Exception:
            pass


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))


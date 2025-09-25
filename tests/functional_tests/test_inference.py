from __future__ import annotations

import asyncio
import base64
import os
from pathlib import Path

import httpx


STATE_DIR = Path(os.getenv("TMPDIR", "/tmp")) / "base_miner_func"


async def _run() -> None:
    os.environ.setdefault("BASE_MINER_TEST_MODE", "1")
    service_url = os.getenv("BASE_MINER_URL", "http://localhost:8102")
    async with httpx.AsyncClient(base_url=service_url, timeout=1200.0) as c:
        cid = 222
        key_b64 = (STATE_DIR / "key.b64").read_text().strip()
        nonce_b64 = (STATE_DIR / "nonce.b64").read_text().strip()
        r2 = await c.post(
            "/challenge/soccer",
            json={
                "challenge_id": cid,
                "key_b64": key_b64,
                "nonce_b64": nonce_b64,
            },
        )
        assert r2.status_code == 200, r2.text
        body = r2.json()
        assert body.get("challenge_id") == cid
        assert isinstance((body.get("results") or {}).get("frames", []), list)


def test_inference():
    asyncio.run(_run())


if __name__ == "__main__":
    asyncio.run(_run())


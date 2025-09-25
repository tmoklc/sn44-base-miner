from __future__ import annotations

import asyncio
import httpx

from main import create_app


async def _run() -> None:
    app = create_app()
    async with httpx.AsyncClient(app=app, base_url="http://test") as c:
        r = await c.get("/health")
        assert r.status_code == 200
        assert r.json().get("ok") is True


def test_health():
    asyncio.run(_run())



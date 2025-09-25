from __future__ import annotations

import logging
import os
from fastapi import FastAPI, HTTPException
from fastapi import APIRouter
from pydantic import BaseModel, Field
from utils.files import STORAGE_DIR, save_bytes_atomic
from utils.crypto import decrypt_file_aes_gcm, AESGCMKey
from utils.downloader import download_to_bytes
from utils.settings import get_settings
from inference import BaseMinerModel
from logging_setup import setup_logging
from utils.video_processor import VideoProcessor


logger = logging.getLogger("base-miner")


class DownloadPayload(BaseModel):
    challenge_id: int = Field(..., description="Unique numeric challenge identifier")
    url: str = Field(..., description="URL where encrypted media can be downloaded")


class DecryptPayload(BaseModel):
    challenge_id: int
    # Base64 urlsafe key material for AES-GCM (32 bytes) and 12-byte nonce
    key_b64: str
    nonce_b64: str


class ResultsResponse(BaseModel):
    challenge_id: int
    results: dict


def create_app() -> FastAPI:
    setup_logging()
    app = FastAPI(title="ScoreVision Base Miner", version="0.1.0")
    log_level = os.getenv("LOG_LEVEL", "INFO").upper()
    logging.getLogger().setLevel(log_level)
    logger.setLevel(log_level)
    settings = get_settings()

    model = BaseMinerModel(
        player_model_path=settings.player_model_path,
        pitch_model_path=settings.pitch_model_path,
        ball_model_path=settings.ball_model_path,
        device=settings.device,
    )

    router = APIRouter()

    @router.get("/health")
    async def health():
        return {"ok": True}

    @router.post("/download")
    async def download_file(payload: DownloadPayload):
        try:
            logger.info("[download] received challenge_id=%s url=%s", payload.challenge_id, payload.url)
            challenge_dir = STORAGE_DIR / str(payload.challenge_id)
            challenge_dir.mkdir(parents=True, exist_ok=True)
            raw_path = challenge_dir / "encrypted.bin"

            # Download bytes and store
            logger.info("[download] downloading to %s", raw_path)
            data = await download_to_bytes(payload.url)
            await save_bytes_atomic(raw_path, data)
            logger.info("[download] saved %d bytes", len(data))
            return {"challenge_id": payload.challenge_id, "downloaded": True}
        except Exception as e:
            logger.exception("challenge download failed")
            raise HTTPException(status_code=500, detail=str(e))

    @router.post("/challenge/soccer")
    async def process_soccer_challenge(payload: DecryptPayload) -> ResultsResponse:
        try:
            challenge_dir = STORAGE_DIR / str(payload.challenge_id)
            enc_path = challenge_dir / "encrypted.bin"
            if not enc_path.exists():
                raise HTTPException(status_code=404, detail="No encrypted file for challenge")

            dec_path = challenge_dir / "decrypted.mp4"
            await decrypt_file_aes_gcm(enc_path, dec_path, AESGCMKey.from_b64(payload.key_b64), AESGCMKey.nonce_from_b64(payload.nonce_b64))

            # Process video to results
            logger.info("[challenge] decrypt OK; starting inference for %s", payload.challenge_id)
            results = await model.process_video(str(dec_path), device=settings.device)
            logger.info("[challenge] inference complete; frames=%d", len(results.get("frames", [])))

            # cleanup (best-effort)
            try:
                enc_path.unlink(missing_ok=True)
                dec_path.unlink(missing_ok=True)
                try:
                    challenge_dir.rmdir()
                except Exception:
                    pass
            except Exception:
                logger.warning("cleanup failed for challenge %s", payload.challenge_id)

            return ResultsResponse(challenge_id=payload.challenge_id, results=results)
        except HTTPException:
            raise
        except Exception as e:
            logger.exception("decrypt/hash failed")
            raise HTTPException(status_code=500, detail=str(e))

    app.include_router(router)
    return app


app = create_app()



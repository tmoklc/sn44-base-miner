from __future__ import annotations

from pathlib import Path
from typing import Dict, Optional
import logging
import torch
from ultralytics import YOLO


logger = logging.getLogger("model-manager")

def _is_mps_available() -> bool:
    try:
        return torch.backends.mps.is_built() and torch.backends.mps.is_available()
    except Exception:
        return False


def select_device(preferred: str | None = None) -> str:
    if preferred in {"cuda", "mps", "cpu"}:
        if preferred == "cuda" and torch.cuda.is_available():
            return "cuda"
        if preferred == "mps" and _is_mps_available():
            return "mps"
        return "cpu"
    if torch.cuda.is_available():
        return "cuda"
    if _is_mps_available():
        return "mps"
    return "cpu"


class ModelManager:
    def __init__(self, player_model_path: str, pitch_model_path: str, ball_model_path: str, device: Optional[str] = None):
        self.device = select_device(device)
        logger.info(f'Using device: {self.device}')
        self.paths = {
            "player": Path(player_model_path),
            "pitch": Path(pitch_model_path),
            "ball": Path(ball_model_path),
        }
        self.models: Dict[str, YOLO] = {}

    def _load(self, name: str) -> YOLO:
        if name in self.models:
            return self.models[name]
        p = self.paths[name]
        if not p.exists():
            raise FileNotFoundError(f"Model path not found: {p}")
        m = YOLO(str(p)).to(device=self.device)
        self.models[name] = m
        return m

    def get(self, name: str) -> YOLO:
        return self._load(name)

    def warm(self) -> None:
        for k in list(self.paths.keys()):
            self._load(k)
        logger.info("All models loaded")



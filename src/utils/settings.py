from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass
class MinerSettings:
    storage_dir: Path
    test_mode: bool
    player_model_path: str
    pitch_model_path: str
    ball_model_path: str
    device: str


def get_settings() -> MinerSettings:
    project_root = Path(__file__).resolve().parents[2]
    storage_dir = (project_root / "data").absolute()
    test_mode = os.getenv("BASE_MINER_TEST_MODE", "0") == "1"
    device = os.getenv("BASE_MINER_DEVICE", "auto")

    models_root = str(project_root / "models")
    player_model = os.getenv("BASE_MINER_PLAYER_MODEL", "baseline/football-player-detection.pt")
    pitch_model = os.getenv("BASE_MINER_PITCH_MODEL", "baseline/football-pitch-detection.pt")
    ball_model = os.getenv("BASE_MINER_BALL_MODEL", "baseline/football-ball-detection.pt")

    return MinerSettings(
        storage_dir=storage_dir,
        test_mode=test_mode,
        player_model_path=os.path.join(models_root, player_model),
        pitch_model_path=os.path.join(models_root, pitch_model),
        ball_model_path=os.path.join(models_root, ball_model),
        device=device,
    )



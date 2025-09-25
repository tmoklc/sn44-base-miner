from __future__ import annotations

import asyncio
import time
from typing import AsyncGenerator, Tuple

import cv2
import numpy as np
import supervision as sv


class VideoProcessor:
    def __init__(self, device: str = "cpu", timeout_cpu: float = 10800.0, timeout_cuda: float = 900.0, timeout_mps: float = 1800.0):
        self.device = device
        self.timeout = timeout_cpu
        if device == "cuda":
            self.timeout = timeout_cuda
        elif device == "mps":
            self.timeout = timeout_mps

    async def stream_frames(self, video_path: str) -> AsyncGenerator[Tuple[int, np.ndarray], None]:
        start = time.time()
        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            raise ValueError(f"Could not open video file: {video_path}")
        i = 0
        try:
            while True:
                if time.time() - start > self.timeout:
                    break
                ret, frame = await asyncio.get_event_loop().run_in_executor(None, cap.read)
                if not ret:
                    break
                yield i, frame
                i += 1
                await asyncio.sleep(0)
        finally:
            cap.release()

    @staticmethod
    async def ensure_video_readable(video_path: str, timeout: float = 5.0) -> bool:
        async def _check():
            cap = cv2.VideoCapture(str(video_path))
            if not cap.isOpened():
                return False
            ret, _ = cap.read()
            cap.release()
            return ret

        try:
            return await asyncio.wait_for(_check(), timeout)
        except Exception:
            return False



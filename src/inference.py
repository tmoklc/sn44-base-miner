from __future__ import annotations

import logging
import time
from typing import Dict, List
import supervision as sv
from utils.model_manager import ModelManager
from utils.video_processor import VideoProcessor

logger = logging.getLogger("base-miner-infer")


class BaseMinerModel:
    def __init__(self, player_model_path: str, pitch_model_path: str, ball_model_path: str, device: str = "auto"):
        self.model_manager = ModelManager(player_model_path, pitch_model_path, ball_model_path, device=device)
        self.model_manager.warm()
        self.tracker = sv.ByteTrack()

    def reset_tracker(self) -> None:
        self.tracker.reset()

    def process_frame(self, frame_number: int, frame) -> Dict:
        pitch_result = self.model_manager.get("pitch")(frame, verbose=False)[0]
        keypoints = sv.KeyPoints.from_ultralytics(pitch_result)

        player_result = self.model_manager.get("player")(frame, imgsz=1280, verbose=False)[0]
        detections = sv.Detections.from_ultralytics(player_result)
        detections = self.tracker.update_with_detections(detections)

        ball_result = self.model_manager.get("ball")(frame, imgsz=1280, verbose=False)[0]
        ball_detections = sv.Detections.from_ultralytics(ball_result)

        player_objects = [
            {"id": None, "bbox": bbox.tolist(), "class_id": int(class_id)}
            for bbox, class_id in zip(detections.xyxy, detections.class_id)
        ] if detections else []

        ball_objects = [
            {"id": None, "bbox": bbox.tolist(), "class_id": int(class_id)}
            for bbox, class_id in zip(ball_detections.xyxy, ball_detections.class_id)
        ] if ball_detections else []

        return {
            "frame_number": frame_number,
            "keypoints": keypoints.xy.reshape(-1, 2).tolist() if keypoints and getattr(keypoints, "xy", None) is not None else [],
            "objects": player_objects + ball_objects,
        }

    async def process_video(self, video_path: str, device: str = "auto") -> Dict:
        vp = VideoProcessor(device=device)
        ok = await vp.ensure_video_readable(video_path)
        if not ok:
            raise ValueError("Video not readable")

        self.reset_tracker()
        frames: List[Dict] = []
        t0 = time.time()
        last_log_t = t0
        async for i, frame in vp.stream_frames(video_path):
            frames.append(self.process_frame(i, frame))
            if i > 0 and i % 50 == 0:
                now = time.time()
                elapsed = max(now - last_log_t, 1e-6)
                fps = 50.0 / elapsed
                total_elapsed = now - t0
                logger.info(f"Processed {i} frames | {fps:.2f} FPS last 50 | {total_elapsed:.1f}s total")
                last_log_t = now
        dt = time.time() - t0
        return {"frames": frames, "processing_time": dt}



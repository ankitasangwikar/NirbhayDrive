"""NIRBHAY DRIVE - reusable processing entry point for a FastAPI (or any Python) backend.

    from nirbhay_drive.service import process_road_video
    export = process_road_video("road.mp4", "outputs/")       # -> VideoAnalysisExport (Pydantic)

The call is CPU/GPU-bound and blocking (~7 frames/s on CPU): in FastAPI run it in a worker thread
(`await run_in_threadpool(process_road_video, ...)`) or a background task, never directly in an async handler.
"""
from __future__ import annotations

from pathlib import Path
from typing import Callable, Optional

from .pipeline import PipelineConfig, VehicleTrackingPipeline
from .schemas import VideoAnalysisExport


def process_road_video(
    video_path: str | Path,
    output_dir: str | Path = "outputs",
    *,
    video_id: Optional[str] = None,
    lane_calibration: Optional[str] = None,
    rules_path: Optional[str] = None,
    lanes: str = "auto",
    conf: float = 0.35,
    device: Optional[str] = None,
    max_frames: Optional[int] = None,
    evidence: bool = True,
    progress: Callable[[int, int], None] | None = None,
) -> VideoAnalysisExport:
    """Run detection + tracking + lane/violation analysis on one MP4/AVI video.

    Writes the annotated video, tracks/events CSV+JSON, evidence images and the validated
    `<stem>_annotated_records.json` into `output_dir`, and returns that export as a Pydantic model.
    Raises ValueError / FileNotFoundError / RuntimeError for bad inputs or configs.
    """
    src = Path(video_path)
    out = Path(output_dir) / f"{src.stem}_annotated{src.suffix.lower()}"
    pipe = VehicleTrackingPipeline(PipelineConfig(
        conf=conf, device=device, max_frames=max_frames, lane_mode=lanes,
        lane_calibration=lane_calibration, rules_path=rules_path, evidence=evidence,
        video_id=video_id or src.stem,
    ))
    result = pipe.process_video(src, out, progress)
    return VideoAnalysisExport.model_validate_json(Path(result.records_json).read_text())

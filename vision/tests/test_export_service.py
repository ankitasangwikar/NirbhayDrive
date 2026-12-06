"""Pydantic export schema + reusable service function (real YOLO11n/ByteTrack inference on the sample clip)."""
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from nirbhay_drive.schemas import BoundingBox, VehicleFrameRecord, VideoAnalysisExport  # noqa: E402
from nirbhay_drive.service import process_road_video  # noqa: E402

VISION = Path(__file__).resolve().parent.parent
CLIP = VISION / "samples" / "highway_clip.avi"

BASE = dict(video_id="v", vehicle_id=1, vehicle_type="car", timestamp_sec=0.0, timestamp="00:00.000", frame_number=0,
            bounding_box={"x1": 1, "y1": 2, "x2": 3, "y2": 4}, lane_id=1, previous_lane_id=None, lane_departure=False,
            violation_type=None, detection_confidence=0.5)


def test_record_schema_validates_and_rejects_bad_data():
    r = VehicleFrameRecord(**BASE)
    assert r.verification_status == "pending_review" and r.violation_confidence is None
    for bad in ({"detection_confidence": 1.5}, {"vehicle_type": "plane"}, {"verification_status": "ok"},
                {"violation_type": "LANE_DEPARTURE"},                       # missing violation_confidence
                {"lane_departure": True},                                   # departure while in a lane
                {"bounding_box": {"x1": 5, "y1": 2, "x2": 3, "y2": 4}}):
        with pytest.raises(ValidationError):
            VehicleFrameRecord(**{**BASE, **bad})
    with pytest.raises(ValidationError):
        BoundingBox(x1=-1, y1=0, x2=1, y2=1)


def test_process_road_video_real_inference(tmp_path):
    export = process_road_video(CLIP, tmp_path, video_id="cam-01", max_frames=40)
    assert isinstance(export, VideoAnalysisExport)
    assert export.video_id == "cam-01" and export.summary.frames_processed == 40
    assert export.summary.records == len(export.records) > 0
    assert {r.vehicle_type for r in export.records} <= {"car", "motorcycle", "bus", "truck"}
    assert all(r.verification_status == "pending_review" for r in export.records)
    assert all(0 <= r.frame_number < 40 for r in export.records)
    # file on disk round-trips through the schema
    path = tmp_path / "highway_clip_annotated_records.json"
    assert VideoAnalysisExport.model_validate_json(path.read_text()).summary.records == export.summary.records
    assert (tmp_path / "highway_clip_annotated.avi").stat().st_size > 0


def test_process_road_video_bad_input(tmp_path):
    with pytest.raises(FileNotFoundError):
        process_road_video(tmp_path / "missing.mp4", tmp_path)
    with pytest.raises(ValueError):
        process_road_video(CLIP, tmp_path, lane_calibration=str(VISION / "config" / "lane_rules.json"))


def test_fastapi_integration(tmp_path):
    """The README's FastAPI example, run for real (blocking work in a thread pool)."""
    from fastapi import FastAPI, HTTPException
    from fastapi.concurrency import run_in_threadpool
    from fastapi.testclient import TestClient

    app = FastAPI()

    @app.post("/api/videos/{video_id}/analyze", response_model=VideoAnalysisExport)
    async def analyze(video_id: str, max_frames: int | None = None):
        try:
            return await run_in_threadpool(process_road_video, CLIP, tmp_path, video_id=video_id, max_frames=max_frames)
        except (ValueError, FileNotFoundError) as e:
            raise HTTPException(status_code=400, detail=str(e))

    res = TestClient(app).post("/api/videos/cam-7/analyze", params={"max_frames": 20})
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["video_id"] == "cam-7" and body["summary"]["frames_processed"] == 20
    assert body["records"][0]["verification_status"] == "pending_review"

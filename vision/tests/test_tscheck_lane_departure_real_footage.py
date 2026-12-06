"""Lane departure + violation fields populated on real footage (full highway_720p.mp4 + manual calibration).

Slow (~90-180s on CPU): runs the full 538-frame clip with real YOLO11n + ByteTrack inference and the
'lane 2 closed' demo calibration, then checks the validated export for vehicle_id 34 at frame 514.
"""
import json
import subprocess
import sys
from pathlib import Path

VISION_DIR = Path(__file__).resolve().parent.parent
SAMPLES = VISION_DIR / "samples"


def test_vehicle_34_frame_514_lane_departure(tmp_path):
    cmd = [sys.executable, "run.py", str(SAMPLES / "highway_720p.mp4"),
           "--lane-calibration", str(SAMPLES / "highway_lane2_closed_demo.json"),
           "--out-dir", str(tmp_path)]
    res = subprocess.run(cmd, cwd=VISION_DIR, capture_output=True, text=True, timeout=280)
    assert res.returncode == 0, res.stderr

    records_path = tmp_path / "highway_720p_annotated_records.json"
    assert records_path.is_file()

    sys.path.insert(0, str(VISION_DIR))
    from nirbhay_drive.schemas import VideoAnalysisExport  # noqa: E402
    export = VideoAnalysisExport.model_validate_json(records_path.read_text())

    target = [r for r in export.records if r.vehicle_id == 34 and r.frame_number == 514]
    assert len(target) == 1, f"expected exactly one record for vehicle_id=34 frame=514, got {len(target)}"
    rec = target[0]

    assert rec.lane_id is None
    assert rec.previous_lane_id == 1
    assert rec.lane_departure is True
    assert rec.violation_type == "LANE_DEPARTURE"
    assert rec.violation_confidence is not None and 0 <= rec.violation_confidence <= 1

    assert rec.evidence_frame_path is not None
    evidence_path = Path(rec.evidence_frame_path)
    if not evidence_path.is_absolute():
        evidence_path = tmp_path / evidence_path
    assert evidence_path.suffix.lower() == ".jpg"
    assert evidence_path.is_file(), f"evidence JPEG missing at {evidence_path}"

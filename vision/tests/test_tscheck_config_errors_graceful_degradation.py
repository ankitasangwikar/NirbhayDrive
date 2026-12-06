"""Code-review fixes: a bad --lane-calibration leaves no broken output; a zero-frame clip degrades gracefully."""
import json
import subprocess
import sys
from pathlib import Path

VISION_DIR = Path(__file__).resolve().parent.parent
SAMPLES = VISION_DIR / "samples"


def run_cli(args, timeout=60):
    cmd = [sys.executable, "run.py", *args]
    return subprocess.run(cmd, cwd=VISION_DIR, capture_output=True, text=True, timeout=timeout)


def _make_zero_frame_avi(path: Path):
    import cv2
    w = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"XVID"), 25.0, (640, 480))
    w.release()
    assert path.is_file() and path.stat().st_size > 0


def test_bad_lane_calibration_single_point_polygon_exits_1_with_no_output(tmp_path):
    bad_calibration = tmp_path / "bad_calibration.json"
    bad_calibration.write_text(json.dumps({
        "frame_size": [1280, 720],
        "lanes": [{"id": 1, "polygon": [[100, 100]]}],  # only 1 point - invalid polygon
    }))
    out_dir = tmp_path / "out"
    res = run_cli([str(SAMPLES / "highway_clip.avi"), "--lane-calibration", str(bad_calibration),
                   "--out-dir", str(out_dir), "--max-frames", "5"])
    assert res.returncode == 1, f"expected exit 1, got {res.returncode}; stdout={res.stdout} stderr={res.stderr}"
    assert "polygon" in (res.stdout + res.stderr).lower()
    assert not out_dir.exists(), f"output directory {out_dir} should not have been created on a config error"


def test_zero_frame_clip_processes_with_exit_0_and_zero_lanes_warning(tmp_path):
    clip = tmp_path / "zero_frame.avi"
    _make_zero_frame_avi(clip)
    out_dir = tmp_path / "out"
    res = run_cli([str(clip), "--out-dir", str(out_dir)])
    assert res.returncode == 0, f"expected exit 0 on a zero-frame clip, got {res.returncode}; stderr={res.stderr}"
    assert "lanes=0" in res.stdout
    assert "WARNING" in res.stdout or "warning" in res.stdout.lower()

    records_path = out_dir / "zero_frame_annotated_records.json"
    assert records_path.is_file()
    sys.path.insert(0, str(VISION_DIR))
    from nirbhay_drive.schemas import VideoAnalysisExport  # noqa: E402
    export = VideoAnalysisExport.model_validate_json(records_path.read_text())
    assert export.summary.frames_processed == 0
    assert export.records == []

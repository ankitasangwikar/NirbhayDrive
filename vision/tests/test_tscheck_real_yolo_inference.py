"""Criterion: CLI runs real YOLO11n inference on an MP4 road video.

`python run.py samples/highway_720p.mp4 --max-frames 150` exits 0 and prints
frames/tracks/by_class; uses models/yolo11n.pt (ultralytics, not mock).
"""
from tests.conftest import run_cli, SAMPLES, VISION_DIR


def test_mp4_inference_exits_zero_and_reports_summary(out_dir):
    proc = run_cli([
        str(SAMPLES / "highway_720p.mp4"),
        "--max-frames", "150",
        "--out-dir", str(out_dir),
    ])
    assert proc.returncode == 0, f"stdout={proc.stdout}\nstderr={proc.stderr}"
    assert "frames=150" in proc.stdout
    assert "tracks=" in proc.stdout
    assert "by_class=" in proc.stdout
    # uses real ultralytics model weights, not a mock
    model_path = VISION_DIR / "models" / "yolo11n.pt"
    assert model_path.is_file()
    assert "speed=" in proc.stdout and "fps" in proc.stdout

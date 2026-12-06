"""Criterion: AVI input supported.

`python run.py samples/highway_clip.avi` exits 0 and writes
outputs/highway_clip_annotated.avi + csv + json.
"""
from tests.conftest import run_cli, SAMPLES


def test_avi_input_produces_avi_outputs(out_dir):
    proc = run_cli([
        str(SAMPLES / "highway_clip.avi"),
        "--max-frames", "60",
        "--out-dir", str(out_dir),
    ])
    assert proc.returncode == 0, f"stdout={proc.stdout}\nstderr={proc.stderr}"

    video = out_dir / "highway_clip_annotated.avi"
    csv_path = out_dir / "highway_clip_annotated_tracks.csv"
    json_path = out_dir / "highway_clip_annotated_tracks.json"
    assert video.is_file(), "annotated AVI not written"
    assert csv_path.is_file(), "AVI tracks csv not written"
    assert json_path.is_file(), "AVI tracks json not written"
    assert video.stat().st_size > 0

"""Criterion: CSV and JSON logs.

outputs/<stem>_annotated_tracks.csv and .json exist; JSON has summary, config
(conf 0.35, tracker bytetrack.yaml) and tracks matching CSV row count.
"""
import csv
import json

from tests.conftest import run_cli, SAMPLES


def test_csv_and_json_logs_match(out_dir):
    proc = run_cli([
        str(SAMPLES / "highway_720p.mp4"),
        "--max-frames", "150",
        "--out-dir", str(out_dir),
    ])
    assert proc.returncode == 0, f"stdout={proc.stdout}\nstderr={proc.stderr}"

    csv_path = out_dir / "highway_720p_annotated_tracks.csv"
    json_path = out_dir / "highway_720p_annotated_tracks.json"
    assert csv_path.is_file()
    assert json_path.is_file()

    with csv_path.open() as f:
        csv_rows = list(csv.DictReader(f))

    data = json.loads(json_path.read_text())
    assert "summary" in data
    assert "config" in data
    assert "tracks" in data

    assert data["config"]["conf"] == 0.35
    assert data["config"]["tracker"] == "bytetrack.yaml"

    assert len(data["tracks"]) == len(csv_rows), (
        f"json tracks ({len(data['tracks'])}) != csv rows ({len(csv_rows)})"
    )

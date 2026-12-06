"""Criterion: Only vehicles detected (car, motorcycle, bus, truck).

Every vehicle_class in outputs/highway_720p_annotated_tracks.csv is one of
car/motorcycle/bus/truck; at least 1 car.
"""
import csv

from tests.conftest import run_cli, SAMPLES

ALLOWED = {"car", "motorcycle", "bus", "truck"}


def test_only_vehicle_classes_detected_with_at_least_one_car(out_dir):
    proc = run_cli([
        str(SAMPLES / "highway_720p.mp4"),
        "--max-frames", "150",
        "--out-dir", str(out_dir),
    ])
    assert proc.returncode == 0, f"stdout={proc.stdout}\nstderr={proc.stderr}"

    csv_path = out_dir / "highway_720p_annotated_tracks.csv"
    assert csv_path.is_file(), f"missing {csv_path}"

    with csv_path.open() as f:
        rows = list(csv.DictReader(f))
    assert rows, "no tracks found in csv"

    classes_seen = {r["vehicle_class"] for r in rows}
    assert classes_seen <= ALLOWED, f"unexpected classes: {classes_seen - ALLOWED}"
    assert "car" in classes_seen, f"expected at least 1 car, got {classes_seen}"

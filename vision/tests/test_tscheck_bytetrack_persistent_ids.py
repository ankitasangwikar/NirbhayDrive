"""Criterion: ByteTrack persistent IDs.

track_ids unique integers; several tracks have frames_seen > 30 (same ID kept
across many frames). Use a longer run (300 frames) so persistent tracks have
room to accumulate >30 frames_seen.
"""
import csv

from tests.conftest import run_cli, SAMPLES


def test_bytetrack_ids_unique_and_persistent(out_dir):
    proc = run_cli([
        str(SAMPLES / "highway_720p.mp4"),
        "--max-frames", "300",
        "--out-dir", str(out_dir),
    ])
    assert proc.returncode == 0, f"stdout={proc.stdout}\nstderr={proc.stderr}"

    csv_path = out_dir / "highway_720p_annotated_tracks.csv"
    with csv_path.open() as f:
        rows = list(csv.DictReader(f))
    assert rows, "no tracks found"

    ids = [int(r["track_id"]) for r in rows]
    assert len(ids) == len(set(ids)), f"track_ids not unique: {ids}"
    assert all(isinstance(i, int) for i in ids)

    long_tracks = [r for r in rows if int(r["frames_seen"]) > 30]
    assert long_tracks, f"expected some tracks with frames_seen > 30, got frames_seen values={[r['frames_seen'] for r in rows]}"

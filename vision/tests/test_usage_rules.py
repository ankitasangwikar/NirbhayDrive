"""Rule-level tests for nirbhay_drive.usage (heavy vehicles, wrong direction, regions, evidence de-duplication)."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from nirbhay_drive.events import Observation, ViolationAnalyzer  # noqa: E402
from nirbhay_drive.lanes import Lane, LaneMap  # noqa: E402
from nirbhay_drive.usage import EvidenceWriter, load_rules, DEFAULT_RULES_PATH  # noqa: E402

FPS = 25.0
SIZE = (1280, 720)
LANES = LaneMap([Lane(1, np.array([[300, 100], [500, 100], [500, 720], [300, 720]], np.int32)),
                 Lane(2, np.array([[500, 100], [700, 100], [700, 720], [500, 720]], np.int32))], "manual", SIZE)


def rules_file(tmp_path, data):
    p = tmp_path / "rules.json"
    p.write_text(json.dumps(data))
    return load_rules(p, SIZE)


def box(cx, bottom, w=80, h=60):
    return (cx - w // 2, bottom - h, cx + w // 2, bottom)


def lane_of(cx):
    return 1 if 300 <= cx < 500 else (2 if 500 <= cx <= 700 else None)


def feed(analyzer, tracks, n_frames):
    """tracks: {tid: (cls, fn(frame)->(cx, bottom))}; lane is confirmed = raw lane."""
    for i in range(n_frames):
        obs = []
        for tid, (cls, fn) in tracks.items():
            pos = fn(i)
            if pos is None:
                continue
            cx, b = pos
            obs.append(Observation(tid, cls, box(cx, b), lane_of(cx), lane_of(cx), None))
        analyzer.update(i, obs)
    return [e["event_type"] for e in analyzer.events]


def test_default_config_file_loads():
    r = load_rules(None, SIZE)
    assert r.source == str(DEFAULT_RULES_PATH)
    assert r.heavy["classes"] == ["truck", "bus"] and r.wrong["enabled"] is True


def test_heavy_vehicle_restricted_lane_confirmed_and_cars_ignored(tmp_path):
    r = rules_file(tmp_path, {"heavy_vehicles": {"restricted_lanes": [2], "confirm_seconds": 1.0}})
    a = ViolationAnalyzer(LANES, FPS, SIZE, rules=r)
    ev = feed(a, {1: ("truck", lambda i: (600, 300)), 2: ("car", lambda i: (600, 500)),
                  3: ("bus", lambda i: (400, 300))}, 30)
    assert ev == ["HEAVY_VEHICLE_RESTRICTED_LANE"]
    assert a.events[0]["track_id"] == 1 and a.events[0]["current_lane"] == 2
    a = ViolationAnalyzer(LANES, FPS, SIZE, rules=r)  # brief visit (< 1 s) is not a violation
    assert feed(a, {1: ("truck", lambda i: (600, 300) if i < 15 else (400, 300))}, 40) == []


def test_wrong_direction_learned_from_traffic(tmp_path):
    r = rules_file(tmp_path, {})
    a = ViolationAnalyzer(LANES, FPS, SIZE, rules=r)
    tracks = {}
    for k in range(4):  # four vehicles moving down (toward camera) in lane 1, staggered
        tracks[10 + k] = ("car", (lambda k: lambda i: (400, 150 + 4 * (i - 30 * k)) if 30 * k <= i < 30 * k + 60 else None)(k))
    tracks[99] = ("car", lambda i: (420, 700 - 4 * (i - 150)) if 150 <= i < 260 else None)  # moving up later
    ev = feed(a, tracks, 260)
    assert ev.count("WRONG_DIRECTION") == 1
    wrong = next(e for e in a.events if e["event_type"] == "WRONG_DIRECTION")
    assert wrong["track_id"] == 99 and wrong["current_lane"] == 1
    assert a.usage.lane_direction(1) == 1  # toward camera


def test_no_wrong_direction_before_direction_is_known(tmp_path):
    a = ViolationAnalyzer(LANES, FPS, SIZE, rules=rules_file(tmp_path, {}))
    assert feed(a, {1: ("car", lambda i: (400, 700 - 4 * i))}, 100) == []


def test_prohibited_region_with_class_filter_and_confirmation(tmp_path):
    r = rules_file(tmp_path, {"frame_size": [640, 360], "region_confirm_frames": 5,
                              "prohibited_regions": [{"id": "zone", "polygon": [[250, 150], [350, 150], [350, 250], [250, 250]],
                                                      "classes": ["truck"]}]})
    assert r.regions[0].polygon.tolist()[0] == [500, 300]  # scaled to 1280x720
    a = ViolationAnalyzer(LANES, FPS, SIZE, rules=r)
    ev = feed(a, {1: ("truck", lambda i: (600, 400)), 2: ("car", lambda i: (600, 420)),
                  3: ("truck", lambda i: (600, 400) if i < 3 else (400, 400))}, 20)
    assert ev == ["PROHIBITED_REGION"] and a.events[0]["track_id"] == 1


def test_bad_rules_rejected(tmp_path):
    with pytest.raises(ValueError):
        rules_file(tmp_path, {"prohibited_regions": [{"id": "x", "polygon": [[1, 2]]}]})
    with pytest.raises(ValueError):
        rules_file(tmp_path, {"wrong_direction": {"fixed_directions": {"1": "sideways"}}})
    with pytest.raises(FileNotFoundError):
        load_rules(tmp_path / "missing.json", SIZE)


def _event(tid, etype, frame):
    return {"event_type": etype, "track_id": tid, "vehicle_class": "car", "previous_lane": 1, "current_lane": 2,
            "frame": frame, "timestamp": "00:00.000", "confirmed_frame": frame}


def test_evidence_written_once_and_reid_duplicates_skipped(tmp_path):
    w = EvidenceWriter(tmp_path / "evidence", "vid", FPS, {"enabled": True})
    frame = np.zeros((720, 1280, 3), np.uint8)
    b = (400, 300, 480, 360)
    assert w.save(frame, _event(1, "LANE_DEPARTURE", 10), b, "LANE DEPARTURE", {1})
    assert w.save(frame, _event(1, "LANE_DEPARTURE", 40), b, "LANE DEPARTURE", {1}) is None   # same vehicle again
    assert w.save(frame, _event(5, "LANE_DEPARTURE", 20), b, "LANE DEPARTURE", {5}) is None   # re-ID, #1 gone
    assert w.save(frame, _event(6, "LANE_DEPARTURE", 20), b, "LANE DEPARTURE", {1, 6})        # #1 still visible
    assert w.save(frame, _event(1, "WRONG_DIRECTION", 50), b, "WRONG DIRECTION", {1})         # other type
    files = sorted(p.name for p in (tmp_path / "evidence" / "vid").glob("*.jpg"))
    assert files == ["lane_departure_id1_f000010.jpg", "lane_departure_id6_f000020.jpg", "wrong_direction_id1_f000050.jpg"]
    assert w.skipped_duplicates == 2
    import cv2
    img = cv2.imread(str(tmp_path / "evidence" / "vid" / files[0]))
    assert img.shape[0] == 720 and img.shape[1] == 1280 + 360  # full frame + close-up panel

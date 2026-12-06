"""Rule-level tests for nirbhay_drive.events (no video needed; geometry from the real highway calibration)."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from nirbhay_drive.events import Observation, ProhibitedLine, ViolationAnalyzer  # noqa: E402
from nirbhay_drive.lanes import Lane, LaneMap  # noqa: E402

FPS = 25.0
SIZE = (1280, 720)
# two straight vertical lanes: lane 1 x 300-500, lane 2 x 500-700, y 200-720
LANES = LaneMap([Lane(1, np.array([[300, 200], [500, 200], [500, 720], [300, 720]], np.int32)),
                 Lane(2, np.array([[500, 200], [700, 200], [700, 720], [500, 720]], np.int32))], "manual", SIZE)


def box(cx, bottom, w=80, h=60):
    return (cx - w // 2, bottom - h, cx + w // 2, bottom)


def lane_of(cx):
    return 1 if 300 <= cx < 500 else (2 if 500 <= cx <= 700 else None)


def run(frames, analyzer, change_at=None, change=None):
    """frames: list of list[(tid, cx, bottom, confirmed_lane)]"""
    for i, objs in enumerate(frames):
        obs = []
        for tid, cx, bottom, conf_lane in objs:
            ch = change if (change_at == i and tid == 1) else None
            obs.append(Observation(tid, "car", box(cx, bottom), lane_of(cx), conf_lane, ch))
        analyzer.update(i, obs)
    return analyzer.events


def types(events):
    return [e["event_type"] for e in events]


def test_normal_lane_change_is_not_a_violation():
    a = ViolationAnalyzer(LANES, FPS, SIZE)
    frames = [[(1, 400, 400 + 4 * i, 1)] for i in range(20)] + [[(1, 600, 480 + 4 * i, 1 if i < 4 else 2)] for i in range(5)]
    ev = run(frames, a, change_at=24, change={"frame": 20, "from_lane": 1, "to_lane": 2})
    assert types(ev) == ["LANE_CHANGE"]
    assert ev[0]["previous_lane"] == 1 and ev[0]["current_lane"] == 2 and ev[0]["frame"] == 20


def test_moving_cut_in_close_is_unsafe_but_stopped_queue_is_not():
    # vehicle 2 already in lane 2 just ahead (bottom 70px higher, box h 60 -> clear gap ~0.47 lengths)
    def scenario(speed):
        frames = []
        for i in range(25):
            y = 300 + speed * i
            me = (1, 400 if i < 20 else 600, y, 1 if i < 24 else 2)
            other = (2, 600, y - 70, 2)
            frames.append([me, other])
        return run(frames, ViolationAnalyzer(LANES, FPS, SIZE), 24, {"frame": 20, "from_lane": 1, "to_lane": 2})
    moving = scenario(speed=4)   # 4 px/frame = 100 px/s ~ 1.7 vehicle lengths/s
    assert "UNSAFE_LANE_CHANGE" in types(moving)
    unsafe = next(e for e in moving if e["event_type"] == "UNSAFE_LANE_CHANGE")
    assert unsafe["track_id"] == 1 and unsafe["previous_lane"] == 1 and unsafe["current_lane"] == 2
    stopped = scenario(speed=0)
    assert "UNSAFE_LANE_CHANGE" not in types(stopped)


def test_short_history_track_is_not_judged():
    a = ViolationAnalyzer(LANES, FPS, SIZE, prohibited_pairs=[(1, 2)])
    frames = [[(1, 400, 400, 1)] for _ in range(3)] + [[(1, 600, 400, 1 if i < 4 else 2)] for i in range(5)]
    ev = run(frames, a, change_at=7, change={"frame": 3, "from_lane": 1, "to_lane": 2})
    assert types(ev) == ["LANE_CHANGE"]


def test_prohibited_boundary_change_flagged():
    a = ViolationAnalyzer(LANES, FPS, SIZE, prohibited_pairs=[(1, 2)])
    frames = [[(1, 400, 400, 1)] for _ in range(15)] + [[(1, 600, 400, 1 if i < 4 else 2)] for i in range(5)]
    ev = run(frames, a, change_at=19, change={"frame": 15, "from_lane": 1, "to_lane": 2})
    assert types(ev) == ["LANE_CHANGE", "PROHIBITED_CROSSING"]


def test_departure_needs_temporal_confirmation():
    a = ViolationAnalyzer(LANES, FPS, SIZE)  # 0.5 s -> 12 frames
    brief = [[(1, 400, 400, 1)] for _ in range(10)] + [[(1, 800, 400, 1)] for _ in range(5)] + [[(1, 400, 400, 1)] for _ in range(5)]
    assert run(brief, a) == []
    a = ViolationAnalyzer(LANES, FPS, SIZE)
    long = [[(1, 400, 400, 1)] for _ in range(10)] + [[(1, 800, 400, 1)] for _ in range(15)]
    ev = run(long, a)
    assert types(ev) == ["LANE_DEPARTURE"]
    assert ev[0]["previous_lane"] == 1 and ev[0]["current_lane"] is None and ev[0]["frame"] == 10


def test_departure_ignored_when_leaving_camera_view():
    a = ViolationAnalyzer(LANES, FPS, SIZE)
    frames = [[(1, 400, 400, 1)] for _ in range(10)] + [[(1, 400, 150, 1)] for _ in range(20)]  # above lane area
    assert run(frames, a) == []


def test_prohibited_line_jitter_suppressed_and_real_crossing_flagged():
    line = ProhibitedLine("solid", np.array([[500.0, 200.0], [500.0, 720.0]]))
    a = ViolationAnalyzer(LANES, FPS, SIZE, prohibited_lines=[line])
    jitter = [[(1, 495 if i % 2 else 505, 400, 1)] for i in range(30)]  # within hysteresis band
    assert run(jitter, a) == []
    a = ViolationAnalyzer(LANES, FPS, SIZE, prohibited_lines=[line])
    cross = [[(1, 450, 400, 1)] for _ in range(10)] + [[(1, 560, 400, 1)] for _ in range(6)]
    ev = run(cross, a)
    assert types(ev) == ["PROHIBITED_CROSSING"] and ev[0]["frame"] == 10

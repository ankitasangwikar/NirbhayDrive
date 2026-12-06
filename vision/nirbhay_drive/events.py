"""NIRBHAY DRIVE - lane departure and unsafe lane-change analysis.

Works on ByteTrack IDs + lane geometry. Every rule uses temporal confirmation:

  LANE_CHANGE          (info)      confirmed lane change (from TrackRecord.update_lane, N frames in new lane)
  UNSAFE_LANE_CHANGE   (violation) confirmed change that cuts in close to a vehicle already in the target lane
  PROHIBITED_CROSSING  (violation) confirmed change across a prohibited lane boundary, or the vehicle's
                                   road point staying on the other side of a prohibited line for N frames
  LANE_DEPARTURE       (violation) vehicle that had a lane is outside all lanes for N frames while
                                   still inside the lane area (not just leaving the camera view)

Normal lane changes are recorded as LANE_CHANGE only - they are never flagged as violations by themselves.

Prohibited items live in the lane calibration JSON (scaled with "frame_size"):
  "prohibited_boundaries": [[1, 2]]                      # no crossing between lanes 1 and 2
  "prohibited_lines": [{"id": "solid-1", "points": [[x, y], [x, y], ...]}]
"""
from __future__ import annotations

import json
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import cv2
import numpy as np

from .lanes import LaneMap
from .usage import LaneRules, LaneUsageChecker

VIOLATION_TYPES = ("UNSAFE_LANE_CHANGE", "PROHIBITED_CROSSING", "LANE_DEPARTURE",
                   "HEAVY_VEHICLE_RESTRICTED_LANE", "WRONG_DIRECTION", "PROHIBITED_REGION")
TAG_TEXT = {"UNSAFE_LANE_CHANGE": "UNSAFE CUT-IN", "PROHIBITED_CROSSING": "PROHIBITED CROSSING",
            "LANE_DEPARTURE": "LANE DEPARTURE", "HEAVY_VEHICLE_RESTRICTED_LANE": "HEAVY VEHICLE IN RESTRICTED LANE",
            "WRONG_DIRECTION": "WRONG DIRECTION", "PROHIBITED_REGION": "PROHIBITED REGION"}
VIOLATION_COLOR = (0, 0, 255)


@dataclass
class ProhibitedLine:
    line_id: str
    points: np.ndarray  # (N, 2) float

    def side(self, pt: tuple[float, float], margin: float = 0.0) -> Optional[int]:
        """+1 / -1 side of the nearest segment; None if the point projects beyond the line's ends
        or lies within `margin` px of the line (hysteresis band against box jitter)."""
        best = None
        for (ax, ay), (bx, by) in zip(self.points[:-1], self.points[1:]):
            dx, dy = bx - ax, by - ay
            L2 = dx * dx + dy * dy
            if L2 == 0:
                continue
            t = ((pt[0] - ax) * dx + (pt[1] - ay) * dy) / L2
            if not 0.0 <= t <= 1.0:
                continue
            cross = dx * (pt[1] - ay) - dy * (pt[0] - ax)
            dist = abs(cross) / np.sqrt(L2)
            if best is None or dist < best[0]:
                best = (dist, 1 if cross > 0 else -1)
        return None if best is None or best[0] <= margin else best[1]

    def to_dict(self) -> dict:
        return {"id": self.line_id, "points": self.points.round().astype(int).tolist()}


@dataclass
class AnalyzerConfig:
    departure_seconds: float = 0.5      # outside all lanes this long -> LANE_DEPARTURE
    crossing_min_frames: int = 5        # frames on the other side of a prohibited line
    cutin_gap_ratio: float = 0.5        # clear gap to nearest vehicle in the target lane, in vehicle lengths
    cutin_min_speed: float = 1.0        # vehicle lengths / s; cut-ins in stopped traffic are not flagged
    min_lane_history: int = 10          # frames in the previous lane before a change is judged (new tracks skip)
    line_margin_frac: float = 0.10      # hysteresis band around prohibited lines, fraction of box width
    max_box_lane_ratio: float = 2.0     # boxes wider than this many lane widths are merged/unreliable
    tag_hold_seconds: float = 2.0       # how long the red tag stays on the vehicle
    edge_margin_px: int = 3             # boxes touching the frame edge are truncated -> unreliable position


def load_prohibited(path: Optional[str], frame_size: tuple[int, int]) -> tuple[list[ProhibitedLine], list[tuple[int, int]]]:
    if not path:
        return [], []
    data = json.loads(Path(path).read_text())  # existence/JSON validity already checked by load_calibration
    src = data.get("frame_size")
    scale = np.array([frame_size[0] / src[0], frame_size[1] / src[1]]) if src else np.array([1.0, 1.0])
    lines = []
    for i, item in enumerate(data.get("prohibited_lines") or [], start=1):
        pts = np.asarray(item.get("points"), dtype=np.float64) if isinstance(item, dict) else None
        if pts is None or pts.ndim != 2 or pts.shape[1] != 2 or len(pts) < 2:
            raise ValueError(f"prohibited_lines[{i}]: needs 'points' with at least 2 [x, y] points")
        lines.append(ProhibitedLine(str(item.get("id", f"line-{i}")), pts * scale))
    pairs = []
    for p in data.get("prohibited_boundaries") or []:
        if not (isinstance(p, (list, tuple)) and len(p) == 2):
            raise ValueError("prohibited_boundaries entries must be [lane_a, lane_b]")
        pairs.append((int(min(p)), int(max(p))))
    return lines, pairs


def _fmt_ts(sec: float) -> str:
    m, s = divmod(sec, 60)
    return f"{int(m):02d}:{s:06.3f}"


@dataclass
class Observation:
    track_id: int
    vehicle_class: str
    box: tuple[int, int, int, int]
    lane: Optional[int]               # raw lane this frame
    confirmed_lane: Optional[int]     # TrackRecord.current_lane after update
    change: Optional[dict]            # confirmed lane change this frame, if any
    label: str = ""                   # text drawn on the box


@dataclass
class _TrackState:
    out_count: int = 0
    in_count: int = 0
    departed: bool = False
    line_side: dict = field(default_factory=dict)   # line_id -> [confirmed_side, pending_side, count]
    lane: Optional[int] = None                      # confirmed lane seen by the analyzer
    lane_frames: int = 0                            # frames observed in that lane
    history: deque = field(default_factory=lambda: deque(maxlen=10))  # (frame, x, y, box_h)


class ViolationAnalyzer:
    def __init__(self, lane_map: LaneMap, fps: float, frame_size: tuple[int, int],
                 prohibited_lines: list[ProhibitedLine] | None = None,
                 prohibited_pairs: list[tuple[int, int]] | None = None,
                 config: AnalyzerConfig | None = None, rules: "LaneRules | None" = None):
        self.lane_map, self.fps, self.frame_size = lane_map, fps, frame_size
        self.lines = prohibited_lines or []
        self.pairs = prohibited_pairs or []
        self.cfg = config or AnalyzerConfig()
        self.departure_frames = max(2, round(self.cfg.departure_seconds * fps))
        self.hold_frames = max(1, round(self.cfg.tag_hold_seconds * fps))
        self.events: list[dict] = []
        self._state: dict[int, _TrackState] = {}
        self._tags: dict[int, tuple[str, int]] = {}  # track_id -> (event_type, until_frame)
        ys = np.concatenate([l.polygon[:, 1] for l in lane_map.lanes]) if lane_map.lanes else np.array([0, 0])
        self._lane_y = (int(ys.min()), int(ys.max()))
        self.usage = LaneUsageChecker(self, rules) if rules is not None else None

    # ------------------------------------------------------------------ helpers
    @staticmethod
    def road_point(box) -> tuple[float, float]:
        x1, y1, x2, y2 = box
        return (x1 + x2) / 2, y2 - 0.05 * (y2 - y1)  # same point LaneMap.assign uses

    def _reliable(self, obs: "Observation") -> bool:
        """Box fully in view and not a merged multi-vehicle box -> its road point can be trusted."""
        x1, y1, x2, y2 = obs.box
        w, h = self.frame_size
        m = self.cfg.edge_margin_px
        if x1 <= m or y1 <= m or x2 >= w - 1 - m or y2 >= h - 1 - m:
            return False
        lane_w = self._lane_width(obs.lane, self.road_point(obs.box)[1]) if obs.lane is not None else None
        return not (lane_w and (x2 - x1) > self.cfg.max_box_lane_ratio * lane_w)

    def _lane_width(self, lane_id: int, y: float) -> Optional[float]:
        for lane in self.lane_map.lanes:
            if lane.lane_id == lane_id:
                xs = []
                p = lane.polygon.astype(float)
                for (ax, ay), (bx, by) in zip(p, np.roll(p, -1, axis=0)):
                    if (ay - y) * (by - y) <= 0 and ay != by:
                        xs.append(ax + (y - ay) * (bx - ax) / (by - ay))
                return (max(xs) - min(xs)) if len(xs) >= 2 else None
        return None

    def _in_lane_area(self, box) -> bool:
        _, py = self.road_point(box)
        return self._lane_y[0] + 5 <= py <= self._lane_y[1]

    def _speed(self, st: "_TrackState") -> float:
        """Recent along-road (image-vertical) speed in vehicle lengths per second; sideways motion of the
        lane change itself is excluded so a cut-in inside a stopped queue is not mistaken for moving traffic."""
        if len(st.history) < 2:
            return 0.0
        f0, x0, y0, _ = st.history[0]
        f1, x1, y1, h1 = st.history[-1]
        if f1 == f0 or h1 <= 0:
            return 0.0
        return abs(y1 - y0) / h1 / ((f1 - f0) / self.fps)

    def _crosses_prohibited(self, a: int, b: int) -> Optional[tuple[int, int]]:
        lo, hi = min(a, b), max(a, b)
        for p in self.pairs:
            if lo <= p[0] and p[1] <= hi:
                return p
        return None

    def _emit(self, etype: str, obs: Observation, prev_lane, cur_lane, frame: int, confirmed: int, details: str) -> None:
        ts = frame / self.fps
        self.events.append({
            "event_id": len(self.events) + 1,
            "event_type": etype,
            "is_violation": etype in VIOLATION_TYPES,
            "track_id": obs.track_id,
            "vehicle_class": obs.vehicle_class,
            "previous_lane": prev_lane,
            "current_lane": cur_lane,
            "frame": frame,
            "timestamp_sec": round(ts, 3),
            "timestamp": _fmt_ts(ts),
            "confirmed_frame": confirmed,
            "details": details,
        })
        if etype in VIOLATION_TYPES:
            self._tags[obs.track_id] = (etype, confirmed + self.hold_frames)

    # ------------------------------------------------------------------ per frame
    def update(self, frame_idx: int, observations: list[Observation]) -> None:
        reliable = {}
        for obs in observations:
            st = self._state.setdefault(obs.track_id, _TrackState())
            ok = reliable[obs.track_id] = self._reliable(obs)
            if ok:
                x, y = self.road_point(obs.box)
                st.history.append((frame_idx, x, y, obs.box[3] - obs.box[1]))
        for obs in observations:
            st = self._state[obs.track_id]
            ok = reliable[obs.track_id]
            ch = obs.change
            if ch:
                a, b = ch["from_lane"], ch["to_lane"]
                history = st.lane_frames
                self._emit("LANE_CHANGE", obs, a, b, ch["frame"], frame_idx,
                           f"lane {a} -> {b} after {history} frames in lane {a}")
                # judge only well-observed changes: reliable box and an established previous lane
                if ok and history >= self.cfg.min_lane_history:
                    pair = self._crosses_prohibited(a, b)
                    if pair:
                        self._emit("PROHIBITED_CROSSING", obs, a, b, ch["frame"], frame_idx,
                                   f"crossed prohibited boundary between lanes {pair[0]} and {pair[1]}")
                    self._check_cut_in(obs, observations, reliable, a, b, ch["frame"], frame_idx)
            if obs.confirmed_lane != st.lane:
                st.lane, st.lane_frames = obs.confirmed_lane, 0
            if obs.lane is not None and obs.lane == st.lane:
                st.lane_frames += 1
            if self.lane_map.lanes:
                self._check_departure(obs, st, frame_idx, ok)
            if ok:
                self._check_lines(obs, st, frame_idx)
            if self.usage:
                self.usage.check(obs, ok, frame_idx)

    def _check_cut_in(self, obs, observations, reliable, a, b, start, frame_idx) -> None:
        """Clear gap along the lane between the changer and the nearest vehicle already in lane b.
        In image space: bottom-to-bottom distance minus the nearer vehicle's footprint (~0.7 box height),
        normalised by that vehicle's box height (one vehicle length at that depth)."""
        best = None
        for o in observations:
            if (o.track_id == obs.track_id or o.lane != b or o.confirmed_lane != b or o.change
                    or not reliable.get(o.track_id)):
                continue
            near, far = (obs, o) if obs.box[3] >= o.box[3] else (o, obs)
            h_near = near.box[3] - near.box[1]
            if h_near <= 0:
                continue
            gap = (near.box[3] - far.box[3]) / h_near - 0.7
            if best is None or gap < best[0]:
                best = (gap, o)
        if not best or best[0] >= self.cfg.cutin_gap_ratio:
            return
        gap, o = best
        speed = max(self._speed(self._state[obs.track_id]), self._speed(self._state[o.track_id]))
        if speed < self.cfg.cutin_min_speed:
            return  # stop-and-go queue: close but not dangerous
        where = "ahead of" if obs.box[3] < o.box[3] else "behind"
        self._emit("UNSAFE_LANE_CHANGE", obs, a, b, start, frame_idx,
                   f"cut in with {max(gap, 0):.2f} vehicle lengths clear to #{o.track_id} ({o.vehicle_class}), "
                   f"{where} it, speed {speed:.1f} veh-lengths/s")

    def _check_departure(self, obs, st: _TrackState, frame_idx, reliable: bool) -> None:
        if obs.lane is not None:
            st.in_count += 1
            st.out_count = 0
            if st.departed and st.in_count >= self.departure_frames:
                st.departed = False  # back in a lane long enough: re-arm
            return
        if obs.confirmed_lane is None or not reliable or not self._in_lane_area(obs.box):
            st.out_count = 0
            return
        st.in_count = 0
        st.out_count += 1
        if st.out_count >= self.departure_frames and not st.departed:
            st.departed = True
            self._emit("LANE_DEPARTURE", obs, obs.confirmed_lane, None, frame_idx - self.departure_frames + 1,
                       frame_idx, f"outside all lanes for {self.departure_frames} frames")

    def _check_lines(self, obs, st: _TrackState, frame_idx) -> None:
        pt = self.road_point(obs.box)
        n = self.cfg.crossing_min_frames
        margin = max(4.0, self.cfg.line_margin_frac * (obs.box[2] - obs.box[0]))
        for line in self.lines:
            side = line.side(pt, margin)
            if side is None:
                continue
            s = st.line_side.get(line.line_id)
            if s is None:
                st.line_side[line.line_id] = [side, None, 0]
                continue
            if side == s[0]:
                s[1], s[2] = None, 0
                continue
            if side == s[1]:
                s[2] += 1
            else:
                s[1], s[2] = side, 1
            if s[2] >= n:
                s[0], s[1], s[2] = side, None, 0
                self._emit("PROHIBITED_CROSSING", obs, obs.confirmed_lane, obs.lane, frame_idx - n + 1, frame_idx,
                           f"crossed prohibited line '{line.line_id}'")

    # ------------------------------------------------------------------ drawing
    def tag_for(self, track_id: int, frame_idx: int) -> Optional[str]:
        t = self._tags.get(track_id)
        return TAG_TEXT[t[0]] if t and frame_idx <= t[1] else None

    def draw_static(self, frame: np.ndarray) -> None:
        if self.usage:
            self.usage.draw(frame)
        for line in self.lines:
            pts = line.points.round().astype(np.int32).reshape(-1, 1, 2)
            cv2.polylines(frame, [pts], False, VIOLATION_COLOR, 3, cv2.LINE_AA)
            # small tag near the lower end of the line (lines usually converge at the top)
            lo = line.points[np.argsort(line.points[:, 1])[-2:]]
            x, y = (lo[0] * 0.25 + lo[1] * 0.75) if len(lo) == 2 else lo[-1]
            x = int(np.clip(x, 5, frame.shape[1] - 90))
            y = int(np.clip(y - 40, 15, frame.shape[0] - 5))
            cv2.putText(frame, "NO CROSS", (x + 6, y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, VIOLATION_COLOR, 2, cv2.LINE_AA)

    def summary(self) -> dict:
        by_type: dict[str, int] = {}
        for e in self.events:
            by_type[e["event_type"]] = by_type.get(e["event_type"], 0) + 1
        return {"events_by_type": by_type, "violations_total": sum(e["is_violation"] for e in self.events),
                "prohibited_lines": [l.to_dict() for l in self.lines],
                "prohibited_boundaries": [list(p) for p in self.pairs],
                **({"lane_usage": self.usage.summary()} if self.usage else {})}

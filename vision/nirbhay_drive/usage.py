"""NIRBHAY DRIVE - configurable improper lane usage rules (config/lane_rules.json).

One rule set applies to every video. Event types (all violations, all temporally confirmed):
  HEAVY_VEHICLE_RESTRICTED_LANE  heavy vehicle (truck/bus by default) held in a restricted lane
  WRONG_DIRECTION                vehicle moving against the direction learned from the lane's traffic
  PROHIBITED_REGION              vehicle road point inside a prohibited region (gore area, works zone ...)

Rules file (every key optional):
{
  "frame_size": [1280, 720],                       # coordinate space of region polygons (scaled per video)
  "heavy_vehicles": {"classes": ["truck", "bus"], "restricted_lanes": [2, 3], "confirm_seconds": 1.0},
  "wrong_direction": {"enabled": true, "learn_min_tracks": 3, "majority": 0.8, "window_seconds": 1.0,
                      "min_speed": 0.5, "confirm_seconds": 0.5, "fixed_directions": {}},
  "prohibited_regions": [{"id": "gore", "polygon": [[x, y], ...], "classes": null}],
  "region_confirm_frames": 5,
  "evidence": {"enabled": true, "crop_scale": 2.5, "dedupe_seconds": 2.0, "dedupe_iou": 0.3}
}
"""
from __future__ import annotations

import copy
import json
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Optional

import cv2
import numpy as np

if TYPE_CHECKING:  # pragma: no cover
    from .events import Observation, ViolationAnalyzer

DEFAULT_RULES_PATH = Path(__file__).resolve().parent.parent / "config" / "lane_rules.json"
TOWARD, AWAY = 1, -1  # image-y increasing = toward the camera
DIR_TEXT = {TOWARD: "toward_camera", AWAY: "away_from_camera"}
_DIR_PARSE = {"toward_camera": TOWARD, "toward": TOWARD, "down": TOWARD,
              "away_from_camera": AWAY, "away": AWAY, "up": AWAY}

DEFAULT_RULES: dict = {
    "heavy_vehicles": {"classes": ["truck", "bus"], "restricted_lanes": [], "confirm_seconds": 1.0},
    "wrong_direction": {"enabled": True, "learn_min_tracks": 3, "majority": 0.8, "window_seconds": 1.0,
                        "min_speed": 0.5, "confirm_seconds": 0.5, "fixed_directions": {}},
    "prohibited_regions": [],
    "region_confirm_frames": 5,
    "evidence": {"enabled": True, "crop_scale": 2.5, "dedupe_seconds": 2.0, "dedupe_iou": 0.3},
}


@dataclass
class Region:
    region_id: str
    polygon: np.ndarray            # (N, 2) int32, video pixels
    classes: Optional[set[str]]    # None -> all vehicle classes

    def contains(self, pt: tuple[float, float]) -> bool:
        return cv2.pointPolygonTest(self.polygon.reshape(-1, 1, 2), (float(pt[0]), float(pt[1])), False) >= 0

    def to_dict(self) -> dict:
        return {"id": self.region_id, "polygon": self.polygon.tolist(),
                "classes": sorted(self.classes) if self.classes else None}


@dataclass
class LaneRules:
    raw: dict
    source: str
    regions: list[Region] = field(default_factory=list)

    @property
    def heavy(self) -> dict:
        return self.raw["heavy_vehicles"]

    @property
    def wrong(self) -> dict:
        return self.raw["wrong_direction"]

    @property
    def evidence(self) -> dict:
        return self.raw["evidence"]


def _merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in over.items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def load_rules(path: Optional[str | Path], frame_size: tuple[int, int]) -> LaneRules:
    """path None -> config/lane_rules.json if present, else built-in defaults. Raises ValueError on bad files."""
    explicit = path is not None
    p = Path(path) if explicit else DEFAULT_RULES_PATH
    if not p.is_file():
        if explicit:
            raise FileNotFoundError(f"Lane rules file not found: {p}")
        return LaneRules(copy.deepcopy(DEFAULT_RULES), "built-in defaults")
    try:
        data = json.loads(p.read_text())
    except json.JSONDecodeError as e:
        raise ValueError(f"Lane rules file is not valid JSON: {e}") from e
    if not isinstance(data, dict):
        raise ValueError("Lane rules file must be a JSON object")
    raw = _merge(DEFAULT_RULES, {k: v for k, v in data.items() if not k.startswith("_")})

    hv = raw["heavy_vehicles"]
    if not all(isinstance(x, int) for x in hv.get("restricted_lanes", [])):
        raise ValueError("heavy_vehicles.restricted_lanes must be a list of lane ids")
    for k, v in (raw["wrong_direction"].get("fixed_directions") or {}).items():
        if str(v).lower() not in _DIR_PARSE:
            raise ValueError(f"wrong_direction.fixed_directions[{k}] must be 'toward_camera' or 'away_from_camera'")

    src = raw.get("frame_size")
    scale = np.array([frame_size[0] / src[0], frame_size[1] / src[1]]) if src else np.array([1.0, 1.0])
    regions = []
    for i, r in enumerate(raw.get("prohibited_regions") or [], start=1):
        try:
            pts = np.asarray(r["polygon"], dtype=np.float64)
        except (KeyError, TypeError, ValueError) as e:
            raise ValueError(f"prohibited_regions[{i}]: needs a 'polygon' of [x, y] points") from e
        if pts.ndim != 2 or pts.shape[1] != 2 or len(pts) < 3:
            raise ValueError(f"prohibited_regions[{i}]: polygon needs at least 3 [x, y] points")
        cls = r.get("classes")
        regions.append(Region(str(r.get("id", f"region-{i}")), np.round(pts * scale).astype(np.int32),
                              set(cls) if cls else None))
    return LaneRules(raw, str(p), regions)


@dataclass
class _UsageState:
    heavy_count: int = 0
    heavy_flagged: set = field(default_factory=set)          # lanes already reported
    region_count: dict = field(default_factory=dict)          # region_id -> consecutive frames inside
    region_out: dict = field(default_factory=dict)            # region_id -> consecutive frames outside
    region_flagged: set = field(default_factory=set)
    track: deque = field(default_factory=lambda: deque(maxlen=300))  # (frame, y, h, lane) reliable samples
    voted: set = field(default_factory=set)                   # lanes this track voted a direction in
    wrong_count: int = 0
    wrong_flagged: bool = False


class LaneUsageChecker:
    """Called by ViolationAnalyzer once per observation; emits events through the analyzer."""

    def __init__(self, analyzer: "ViolationAnalyzer", rules: LaneRules):
        self.a, self.rules = analyzer, rules
        fps = analyzer.fps
        self.heavy_classes = set(rules.heavy.get("classes") or [])
        self.restricted = set(rules.heavy.get("restricted_lanes") or [])
        self.heavy_frames = max(1, round(float(rules.heavy.get("confirm_seconds", 1.0)) * fps))
        self.region_frames = max(1, int(rules.raw.get("region_confirm_frames", 5)))
        w = rules.wrong
        self.wrong_enabled = bool(w.get("enabled", True))
        self.window = max(2, round(float(w.get("window_seconds", 1.0)) * fps))
        self.wrong_frames = max(1, round(float(w.get("confirm_seconds", 0.5)) * fps))
        self.min_speed = float(w.get("min_speed", 0.5))
        self.learn_min = int(w.get("learn_min_tracks", 3))
        self.majority = float(w.get("majority", 0.8))
        self.fixed = {int(k): _DIR_PARSE[str(v).lower()] for k, v in (w.get("fixed_directions") or {}).items()}
        self.votes: dict[int, dict[int, int]] = {}  # lane -> {TOWARD: n, AWAY: n}
        self._state: dict[int, _UsageState] = {}

    # ---------------------------------------------------------------- direction learning
    def lane_direction(self, lane: int) -> Optional[int]:
        if lane in self.fixed:
            return self.fixed[lane]
        v = self.votes.get(lane)
        if not v:
            return None
        total = v.get(TOWARD, 0) + v.get(AWAY, 0)
        if total < self.learn_min:
            return None
        for d in (TOWARD, AWAY):
            if v.get(d, 0) / total >= self.majority:
                return d
        return None

    def _motion(self, st: _UsageState, frame_idx: int) -> Optional[int]:
        """Direction over the last `window` frames, if the vehicle clearly moves along the road."""
        if len(st.track) < 2:
            return None
        f1, y1, h1, _ = st.track[-1]
        old = next((s for s in st.track if f1 - s[0] <= self.window), None)
        if old is None or f1 != frame_idx:
            return None
        f0, y0, _, _ = old
        if f1 - f0 < self.window * 0.8 or h1 <= 0:
            return None
        lengths = (y1 - y0) / h1
        speed = abs(lengths) / ((f1 - f0) / self.a.fps)
        if speed < self.min_speed or abs(lengths) < 0.3:
            return None
        return TOWARD if lengths > 0 else AWAY

    # ---------------------------------------------------------------- per observation
    def check(self, obs: "Observation", reliable: bool, frame_idx: int) -> None:
        st = self._state.setdefault(obs.track_id, _UsageState())
        pt = self.a.road_point(obs.box)
        if reliable:
            st.track.append((frame_idx, pt[1], obs.box[3] - obs.box[1], obs.lane))
        in_lane = obs.lane is not None and obs.lane == obs.confirmed_lane
        self._check_heavy(obs, st, reliable and in_lane, frame_idx)
        self._check_regions(obs, st, pt, reliable, frame_idx)
        if self.wrong_enabled and reliable and in_lane:
            self._check_direction(obs, st, frame_idx)
        elif self.wrong_enabled:
            st.wrong_count = 0

    def _check_heavy(self, obs, st, ok, frame_idx) -> None:
        if not self.restricted or obs.vehicle_class not in self.heavy_classes:
            return
        if ok and obs.lane in self.restricted:
            st.heavy_count += 1
            if st.heavy_count >= self.heavy_frames and obs.lane not in st.heavy_flagged:
                st.heavy_flagged.add(obs.lane)
                self.a._emit("HEAVY_VEHICLE_RESTRICTED_LANE", obs, obs.confirmed_lane, obs.lane,
                             frame_idx - self.heavy_frames + 1, frame_idx,
                             f"{obs.vehicle_class} in restricted lane {obs.lane} for {self.heavy_frames} frames")
        else:
            st.heavy_count = 0

    def _check_regions(self, obs, st, pt, reliable, frame_idx) -> None:
        for r in self.rules.regions:
            if r.classes and obs.vehicle_class not in r.classes:
                continue
            if reliable and r.contains(pt):
                st.region_out[r.region_id] = 0
                n = st.region_count[r.region_id] = st.region_count.get(r.region_id, 0) + 1
                if n >= self.region_frames and r.region_id not in st.region_flagged:
                    st.region_flagged.add(r.region_id)
                    self.a._emit("PROHIBITED_REGION", obs, obs.confirmed_lane, obs.lane,
                                 frame_idx - self.region_frames + 1, frame_idx,
                                 f"inside prohibited region '{r.region_id}' for {self.region_frames} frames")
            else:
                st.region_count[r.region_id] = 0
                out = st.region_out[r.region_id] = st.region_out.get(r.region_id, 0) + 1
                if out >= self.region_frames:
                    st.region_flagged.discard(r.region_id)  # left the region properly: re-arm

    def _check_direction(self, obs, st, frame_idx) -> None:
        d = self._motion(st, frame_idx)
        if d is None:
            return
        lane = obs.lane
        expected = self.lane_direction(lane)
        if expected is not None and d != expected:
            st.wrong_count += 1
            if st.wrong_count >= self.wrong_frames and not st.wrong_flagged:
                st.wrong_flagged = True
                self.a._emit("WRONG_DIRECTION", obs, obs.confirmed_lane, lane, frame_idx - self.wrong_frames + 1,
                             frame_idx, f"moving {DIR_TEXT[d]} in lane {lane}, traffic flows {DIR_TEXT[expected]}")
            return
        st.wrong_count = 0
        if lane not in st.voted and lane not in self.fixed:  # one vote per track per lane
            st.voted.add(lane)
            v = self.votes.setdefault(lane, {TOWARD: 0, AWAY: 0})
            v[d] += 1

    # ---------------------------------------------------------------- drawing / summary
    def draw(self, frame: np.ndarray) -> None:
        for r in self.rules.regions:
            overlay = frame.copy()
            cv2.fillPoly(overlay, [r.polygon.reshape(-1, 1, 2)], (0, 0, 200))
            cv2.addWeighted(overlay, 0.25, frame, 0.75, 0, dst=frame)
            cv2.polylines(frame, [r.polygon.reshape(-1, 1, 2)], True, (0, 0, 255), 2, cv2.LINE_AA)
            x, y = r.polygon.min(axis=0)
            cv2.putText(frame, f"NO ENTRY: {r.region_id}", (int(x) + 4, int(y) + 16), cv2.FONT_HERSHEY_SIMPLEX,
                        0.45, (0, 0, 255), 2, cv2.LINE_AA)
        for lane in self.a.lane_map.lanes:  # learned direction arrows + heavy-vehicle restriction marks
            p = lane.polygon
            low = p[p[:, 1] >= np.percentile(p[:, 1], 50)]
            cx = int(np.clip(low[:, 0].mean(), 30, frame.shape[1] - 60))
            cy = int(np.clip(low[:, 1].max() - 80, 40, frame.shape[0] - 60))
            d = self.lane_direction(lane.lane_id)
            if d is not None:
                a, b = ((cx, cy - 22), (cx, cy + 22)) if d == TOWARD else ((cx, cy + 22), (cx, cy - 22))
                cv2.arrowedLine(frame, a, b, (255, 255, 255), 4, cv2.LINE_AA, tipLength=0.4)
            if lane.lane_id in self.restricted:
                cv2.putText(frame, "NO HGV", (cx + 12, cy + 6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2,
                            cv2.LINE_AA)

    def summary(self) -> dict:
        dirs = {}
        for lane in sorted({l.lane_id for l in self.a.lane_map.lanes}):
            d = self.lane_direction(lane)
            dirs[str(lane)] = {"direction": DIR_TEXT.get(d, "unknown") if d else "unknown",
                               "source": "fixed" if lane in self.fixed else "learned",
                               "votes": {DIR_TEXT[k]: v for k, v in self.votes.get(lane, {}).items()}}
        return {"rules_source": self.rules.source, "lane_directions": dirs,
                "heavy_vehicles": {"classes": sorted(self.heavy_classes), "restricted_lanes": sorted(self.restricted)},
                "prohibited_regions": [r.to_dict() for r in self.rules.regions]}


class EvidenceWriter:
    """Saves one evidence image per (vehicle, violation type); also skips near-duplicates from ID switches."""

    def __init__(self, out_dir: Path, video_stem: str, fps: float, cfg: dict):
        self.dir = out_dir / video_stem
        self.fps = fps
        self.enabled = bool(cfg.get("enabled", True))
        self.crop_scale = float(cfg.get("crop_scale", 2.5))
        self.dedupe_frames = round(float(cfg.get("dedupe_seconds", 2.0)) * fps)
        self.dedupe_iou = float(cfg.get("dedupe_iou", 0.3))
        self._seen: set[tuple[int, str]] = set()
        self._recent: list[tuple[str, int, tuple, int]] = []  # (type, frame, box, track_id)
        self.saved: list[str] = []
        self.skipped_duplicates = 0
        if self.enabled:
            self.dir.mkdir(parents=True, exist_ok=True)
            for old in self.dir.glob("*.jpg"):  # fresh evidence for this run
                old.unlink()

    @staticmethod
    def _iou(a, b) -> float:
        ix = max(0, min(a[2], b[2]) - max(a[0], b[0]))
        iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
        inter = ix * iy
        ua = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
        return inter / ua if ua > 0 else 0.0

    def save(self, frame: np.ndarray, event: dict, box: tuple[int, int, int, int], label: str,
             active_ids: Optional[set[int]] = None) -> Optional[str]:
        """active_ids: tracks visible in this frame. A recent same-type evidence at the same place counts as a
        duplicate only if its vehicle is no longer visible (ByteTrack re-ID of the same vehicle)."""
        if not self.enabled:
            return None
        key = (event["track_id"], event["event_type"])
        f = event["confirmed_frame"]
        active = active_ids or set()
        if key in self._seen or any(t == event["event_type"] and f - fr <= self.dedupe_frames and tid not in active
                                    and self._iou(b, box) >= self.dedupe_iou for t, fr, b, tid in self._recent):
            self.skipped_duplicates += 1
            return None
        self._seen.add(key)
        self._recent.append((event["event_type"], f, box, event["track_id"]))

        img = frame.copy()
        h, w = img.shape[:2]
        x1, y1, x2, y2 = box
        cv2.rectangle(img, (x1 - 5, y1 - 5), (x2 + 5, y2 + 5), (0, 0, 255), 3, cv2.LINE_AA)
        lane_txt = (f"lane {event['previous_lane'] if event['previous_lane'] is not None else '-'} -> "
                    f"{event['current_lane'] if event['current_lane'] is not None else '-'}")
        lines = [f"VIOLATION: {label}",
                 f"vehicle #{event['track_id']} ({event['vehicle_class']})   {lane_txt}",
                 f"time {event['timestamp']} (frame {event['frame']}, confirmed {f})   bbox {x1},{y1},{x2},{y2}"]
        cv2.rectangle(img, (0, 0), (w, 92), (20, 20, 20), -1)
        for i, t in enumerate(lines):
            cv2.putText(img, t, (12, 26 + i * 28), cv2.FONT_HERSHEY_SIMPLEX, 0.65 if i else 0.75,
                        (0, 0, 255) if i == 0 else (255, 255, 255), 2, cv2.LINE_AA)

        # close-up crop around the vehicle (from the annotated frame so lane boundaries stay visible)
        bw, bh = x2 - x1, y2 - y1
        side = int(max(bw, bh) * self.crop_scale / 2)
        cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
        cx1, cy1 = max(0, cx - side), max(0, cy - side)
        cx2, cy2 = min(w, cx + side), min(h, cy + side)
        crop = frame[cy1:cy2, cx1:cx2].copy()
        cv2.rectangle(crop, (x1 - cx1, y1 - cy1), (x2 - cx1, y2 - cy1), (0, 0, 255), 2, cv2.LINE_AA)
        panel_w = h // 2
        scale = min(panel_w / max(1, crop.shape[1]), (h - 40) / max(1, crop.shape[0]))
        crop = cv2.resize(crop, (max(1, int(crop.shape[1] * scale)), max(1, int(crop.shape[0] * scale))),
                          interpolation=cv2.INTER_CUBIC)
        panel = np.full((h, panel_w, 3), 30, np.uint8)
        py = 40 + (h - 40 - crop.shape[0]) // 2
        px = (panel_w - crop.shape[1]) // 2
        panel[py:py + crop.shape[0], px:px + crop.shape[1]] = crop
        cv2.putText(panel, f"CLOSE-UP #{event['track_id']}", (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.65,
                    (255, 255, 255), 2, cv2.LINE_AA)
        out = np.hstack([img, panel])

        name = f"{event['event_type'].lower()}_id{event['track_id']}_f{f:06d}.jpg"
        path = self.dir / name
        cv2.imwrite(str(path), out, [cv2.IMWRITE_JPEG_QUALITY, 90])
        self.saved.append(str(path))
        return str(path)

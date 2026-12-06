"""NIRBHAY DRIVE - OpenCV road lane identification.

Two sources of lanes:
  * manual calibration: a JSON file of lane polygons (overrides auto detection)
  * auto detection: learned once from the first few seconds of video using
    grayscale -> Gaussian blur -> Canny -> ROI mask -> probabilistic Hough lines,
    computed on a median background frame (moving vehicles removed).
Lanes stay fixed for the rest of the video (fixed traffic camera assumption).

Calibration JSON format (coordinates in pixels of `frame_size`, scaled if the video differs):
{
  "frame_size": [1280, 720],
  "lanes": [ {"id": 1, "polygon": [[x, y], [x, y], [x, y], [x, y]]}, ... ],
  "roi":   [[x, y], ...]          # optional, auto mode only: restrict detection area
}
A file with only "roi" keeps auto detection but uses that ROI.
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import cv2
import numpy as np


@dataclass
class Lane:
    lane_id: int
    polygon: np.ndarray  # (N, 2) int32

    def to_dict(self) -> dict:
        return {"id": self.lane_id, "polygon": self.polygon.astype(int).tolist()}


@dataclass
class LaneMap:
    lanes: list[Lane]
    source: str  # "manual" | "auto" | "none"
    frame_size: tuple[int, int]
    boundaries: list[tuple[tuple[int, int], tuple[int, int]]] = field(default_factory=list)  # auto: line segments
    _overlay: Optional[np.ndarray] = field(default=None, repr=False)
    _mask: Optional[np.ndarray] = field(default=None, repr=False)

    def assign(self, box: tuple[int, int, int, int]) -> Optional[int]:
        """Lane of a vehicle = lane polygon containing its bottom-centre (road contact point)."""
        x1, y1, x2, y2 = box
        pt = (float((x1 + x2) / 2), float(y2 - 0.05 * (y2 - y1)))
        for lane in self.lanes:
            if cv2.pointPolygonTest(lane.polygon.reshape(-1, 1, 2), pt, False) >= 0:
                return lane.lane_id
        return None

    def _build_overlay(self) -> None:
        w, h = self.frame_size
        self._overlay = np.zeros((h, w, 3), np.uint8)
        for lane in self.lanes:
            cv2.fillPoly(self._overlay, [lane.polygon.reshape(-1, 1, 2)], lane_color(lane.lane_id))
        self._mask = self._overlay.any(axis=2)

    def draw(self, frame: np.ndarray) -> None:
        if not self.lanes:
            return
        if self._overlay is None:
            self._build_overlay()
        m = self._mask
        frame[m] = (frame[m] * 0.78 + self._overlay[m] * 0.22).astype(np.uint8)
        th = max(2, frame.shape[0] // 360)
        for lane in self.lanes:
            cv2.polylines(frame, [lane.polygon.reshape(-1, 1, 2)], True, lane_color(lane.lane_id), th, cv2.LINE_AA)
        for lane in self.lanes:
            # label near the bottom of the lane, inside the frame
            p = lane.polygon
            ys = p[:, 1]
            low = p[ys >= np.percentile(ys, 50)]
            cx = int(np.clip(low[:, 0].mean(), 30, frame.shape[1] - 60))
            cy = int(np.clip(low[:, 1].max() - 25, 30, frame.shape[0] - 10))
            text = f"LANE {lane.lane_id}"
            (tw, tht), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)
            cv2.rectangle(frame, (cx - tw // 2 - 6, cy - tht - 8), (cx + tw // 2 + 6, cy + 6), (20, 20, 20), -1)
            cv2.putText(frame, text, (cx - tw // 2, cy), cv2.FONT_HERSHEY_SIMPLEX, 0.7, lane_color(lane.lane_id), 2, cv2.LINE_AA)

    def to_calibration(self) -> dict:
        return {"frame_size": list(self.frame_size), "source": self.source, "lanes": [l.to_dict() for l in self.lanes]}


_LANE_PALETTE = [(0, 215, 255), (255, 170, 0), (80, 220, 80), (255, 80, 200), (0, 140, 255), (220, 220, 60), (180, 120, 255), (60, 200, 200)]


def lane_color(lane_id: int) -> tuple[int, int, int]:
    return _LANE_PALETTE[(lane_id - 1) % len(_LANE_PALETTE)]


# ---------------------------------------------------------------- manual calibration
def _scale_points(pts: np.ndarray, src: tuple[int, int] | None, dst: tuple[int, int]) -> np.ndarray:
    if not src or tuple(src) == tuple(dst):
        return pts
    sx, sy = dst[0] / src[0], dst[1] / src[1]
    return np.round(pts * np.array([sx, sy])).astype(np.int32)


def load_calibration(path: str | Path, frame_size: tuple[int, int]) -> tuple[list[Lane], Optional[np.ndarray]]:
    """Returns (lanes, roi). Raises ValueError on malformed files."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Lane calibration file not found: {path}")
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError as e:
        raise ValueError(f"Lane calibration is not valid JSON: {e}") from e
    src = data.get("frame_size")
    if src is not None and (len(src) != 2 or min(src) <= 0):
        raise ValueError("frame_size must be [width, height]")

    def poly(raw, what: str) -> np.ndarray:
        try:
            arr = np.asarray(raw, dtype=np.float64)
        except (TypeError, ValueError) as e:
            raise ValueError(f"{what}: polygon must be a list of [x, y] points") from e
        if arr.ndim != 2 or arr.shape[1] != 2 or len(arr) < 3:
            raise ValueError(f"{what}: polygon needs at least 3 [x, y] points")
        return _scale_points(np.round(arr).astype(np.int32), src, frame_size)

    lanes: list[Lane] = []
    ids: set[int] = set()
    for i, item in enumerate(data.get("lanes") or [], start=1):
        lid = int(item.get("id", i))
        if lid in ids:
            raise ValueError(f"Duplicate lane id {lid} in calibration")
        ids.add(lid)
        lanes.append(Lane(lid, poly(item.get("polygon"), f"lane {lid}")))
    roi = poly(data["roi"], "roi") if data.get("roi") is not None else None
    if not lanes and roi is None and not (data.get("prohibited_lines") or data.get("prohibited_boundaries")):
        raise ValueError("Calibration must contain 'lanes', 'roi', 'prohibited_lines' or 'prohibited_boundaries'")
    return lanes, roi


# ---------------------------------------------------------------- auto detection
@dataclass
class LaneDetectorConfig:
    learn_seconds: float = 3.0
    sample_frames: int = 25          # frames sampled from the learning window for the median background
    blur_kernel: int = 5
    canny_low: int = 50
    canny_high: int = 150
    hough_threshold: int = 40
    min_line_length_frac: float = 0.04   # of frame height
    max_line_gap_frac: float = 0.12      # of frame height (bridges dashed markings)
    min_abs_slope: float = 0.35          # |dy/dx|; rejects near-horizontal edges
    marking_brightness: float = 45.0     # line must be this much brighter than the road median
    marking_percentile: float = 85.0     # percentile of pixels along the line (dashed lines are mostly gaps)
    min_support_frac: float = 0.30       # summed segment length per boundary vs ROI height
    min_lane_width_frac: float = 0.06    # lane width at bottom of ROI vs frame width
    max_lane_edge_density: float = 0.06  # interior edge density: rejects medians / verges


def default_roi(w: int, h: int) -> np.ndarray:
    """Lower part of the frame, narrowing towards the horizon."""
    return np.array([[0, h], [0, int(0.62 * h)], [int(0.33 * w), int(0.33 * h)],
                     [int(0.67 * w), int(0.33 * h)], [w, int(0.62 * h)], [w, h]], np.int32)


class AutoLaneDetector:
    def __init__(self, config: LaneDetectorConfig | None = None):
        self.cfg = config or LaneDetectorConfig()

    # --- step 1: background of the learning window (removes moving vehicles)
    def background(self, video_path: str | Path) -> np.ndarray:
        cap = cv2.VideoCapture(str(video_path))
        fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 0
        window = max(1, int(fps * self.cfg.learn_seconds))
        if total:
            window = min(window, total)
        step = max(1, window // self.cfg.sample_frames)
        frames = []
        for i in range(window):
            ok, frame = cap.read()
            if not ok:
                break
            if i % step == 0:
                frames.append(frame)
        cap.release()
        if not frames:
            raise RuntimeError(f"Could not read frames for lane learning from {video_path}")
        return np.median(np.stack(frames), axis=0).astype(np.uint8)

    # --- step 2: classic pipeline on one image
    def detect(self, image: np.ndarray, roi: Optional[np.ndarray] = None) -> LaneMap:
        c = self.cfg
        h, w = image.shape[:2]
        roi = default_roi(w, h) if roi is None else roi
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        k = c.blur_kernel | 1
        blur = cv2.GaussianBlur(gray, (k, k), 0)
        edges = cv2.Canny(blur, c.canny_low, c.canny_high)
        roi_mask = np.zeros((h, w), np.uint8)
        cv2.fillPoly(roi_mask, [roi.reshape(-1, 1, 2)], 255)
        masked = cv2.bitwise_and(edges, roi_mask)
        segs = cv2.HoughLinesP(masked, 1, np.pi / 180, c.hough_threshold,
                               minLineLength=int(c.min_line_length_frac * h),
                               maxLineGap=int(c.max_line_gap_frac * h))
        y_top = int(roi[:, 1].min())
        y_bot = h
        road_level = float(np.median(blur[roi_mask > 0]))

        # keep bright, steep segments; represent each as x = a*y + b
        cands = []  # (x_at_bottom, x_at_top, length, a, b)
        for x1, y1, x2, y2 in (segs.reshape(-1, 4) if segs is not None else []):
            dx, dy = x2 - x1, y2 - y1
            if dy == 0 or abs(dy) < c.min_abs_slope * abs(dx):
                continue
            n = max(2, int(np.hypot(dx, dy)))
            xs = np.linspace(x1, x2, n).astype(int).clip(0, w - 1)
            ys = np.linspace(y1, y2, n).astype(int).clip(0, h - 1)
            if float(np.percentile(blur[ys, xs], c.marking_percentile)) < road_level + c.marking_brightness:
                continue  # not a painted marking (shadows, barriers, grass)
            a = dx / dy
            b = x1 - a * y1
            cands.append((a * y_bot + b, a * y_top + b, float(np.hypot(dx, dy)), a, b))

        boundaries = self._cluster(cands, w, y_bot - y_top)
        y_top = self._lane_top(boundaries, y_top, h)
        lanes = self._lanes_from_boundaries(boundaries, edges, roi_mask, w, h, y_top, y_bot)
        segs_out = [((int(a * y_top + b), y_top), (int(a * y_bot + b), y_bot)) for a, b in boundaries]
        return LaneMap(lanes=lanes, source="auto", frame_size=(w, h), boundaries=segs_out)

    def _cluster(self, cands, w: int, roi_h: int) -> list[tuple[float, float]]:
        """Group segments belonging to the same marking; return fitted (a, b) per boundary, left to right."""
        if not cands:
            return []
        cands.sort(key=lambda t: t[0])
        tol_bot, tol_top = 0.035 * w, 0.03 * w
        groups: list[list] = []
        for cand in cands:
            for g in groups:
                gb = np.average([t[0] for t in g], weights=[t[2] for t in g])
                gt = np.average([t[1] for t in g], weights=[t[2] for t in g])
                if abs(cand[0] - gb) < tol_bot and abs(cand[1] - gt) < tol_top:
                    g.append(cand)
                    break
            else:
                groups.append([cand])
        out = []
        for g in groups:
            if sum(t[2] for t in g) < self.cfg.min_support_frac * roi_h:
                continue
            wts = [t[2] for t in g]
            out.append((float(np.average([t[3] for t in g], weights=wts)), float(np.average([t[4] for t in g], weights=wts))))
        return sorted(out, key=lambda ab: ab[0] * 10_000 + ab[1])  # x at a far-below y -> left to right

    @staticmethod
    def _lane_top(bounds, roi_top: int, h: int) -> int:
        """Lanes start a little below the vanishing point (median crossing of the boundaries), never above the ROI."""
        ys = []
        for i, (a1, b1) in enumerate(bounds):
            for a2, b2 in bounds[i + 1:]:
                if abs(a1 - a2) > 1e-6:
                    ys.append((b2 - b1) / (a1 - a2))
        ys = [y for y in ys if -h < y < h]
        if not ys:
            return roi_top
        return int(min(max(roi_top, float(np.median(ys)) + 0.06 * h), 0.8 * h))

    def _lanes_from_boundaries(self, bounds, edges, roi_mask, w, h, y_top, y_bot) -> list[Lane]:
        c = self.cfg
        # order by x at the bottom of the ROI
        bounds = sorted(bounds, key=lambda ab: ab[0] * y_bot + ab[1])
        lanes: list[Lane] = []
        for (a1, b1), (a2, b2) in zip(bounds, bounds[1:]):
            xb1, xb2 = a1 * y_bot + b1, a2 * y_bot + b2
            xt1, xt2 = a1 * y_top + b1, a2 * y_top + b2
            if xb2 - xb1 < c.min_lane_width_frac * w or xt2 <= xt1:
                continue
            poly = np.array([[xt1, y_top], [xt2, y_top], [xb2, y_bot], [xb1, y_bot]], np.int32)
            # interior edge density (shrunk polygon so the boundary markings themselves don't count)
            m = np.zeros((h, w), np.uint8)
            cv2.fillPoly(m, [poly.reshape(-1, 1, 2)], 255)
            m = cv2.erode(m, np.ones((15, 15), np.uint8))
            m = cv2.bitwise_and(m, roi_mask)
            area = int((m > 0).sum())
            if area == 0:
                continue
            density = float((edges[m > 0] > 0).mean())
            if density > c.max_lane_edge_density:
                continue  # textured area (median, verge), not a driving lane
            lanes.append(Lane(len(lanes) + 1, poly))
        return lanes

    def learn(self, video_path: str | Path, roi: Optional[np.ndarray] = None) -> LaneMap:
        return self.detect(self.background(video_path), roi)


def build_lane_map(video_path: str | Path, frame_size: tuple[int, int], mode: str = "auto",
                   calibration: Optional[str] = None, learn_seconds: float = 3.0) -> LaneMap:
    """mode: 'auto' (learn, unless calibration gives lanes) or 'off'."""
    if mode == "off":
        return LaneMap([], "none", frame_size)
    roi = None
    if calibration:
        lanes, roi = load_calibration(calibration, frame_size)
        if lanes:
            return LaneMap(lanes, "manual", frame_size)
    try:
        return AutoLaneDetector(LaneDetectorConfig(learn_seconds=learn_seconds)).learn(video_path, roi)
    except RuntimeError as e:  # e.g. clip too short / unreadable learning window: continue without lanes
        logging.getLogger(__name__).warning("Auto lane detection skipped: %s", e)
        return LaneMap([], "auto", frame_size)

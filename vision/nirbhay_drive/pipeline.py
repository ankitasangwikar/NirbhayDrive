"""NIRBHAY DRIVE - core vehicle detection + tracking pipeline.

Real YOLO11n inference (Ultralytics) with ByteTrack persistent IDs, processed
frame by frame with OpenCV. Writes an annotated video plus a per-track log.
"""
from __future__ import annotations

import csv
import json
import time
from collections import Counter
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Callable, Optional

import cv2
import numpy as np
from ultralytics import YOLO

from .lanes import LaneMap, build_lane_map
from .events import AnalyzerConfig, Observation, ViolationAnalyzer, VIOLATION_COLOR, TAG_TEXT, load_prohibited
from .usage import EvidenceWriter, load_rules
from .export import build_export, write_export

# COCO class ids used by YOLO11 -> vehicle label
VEHICLE_CLASSES: dict[int, str] = {2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}

DEFAULT_MODEL = str(Path(__file__).resolve().parent.parent / "models" / "yolo11n.pt")
SUPPORTED_INPUTS = {".mp4", ".avi"}
FOURCC_BY_EXT = {".mp4": "mp4v", ".avi": "XVID"}


@dataclass
class TrackRecord:
    track_id: int
    class_votes: Counter = field(default_factory=Counter)
    first_frame: int = 0
    last_frame: int = 0
    frames_seen: int = 0
    conf_sum: float = 0.0
    max_confidence: float = 0.0
    last_bbox: tuple[int, int, int, int] = (0, 0, 0, 0)
    lane_votes: Counter = field(default_factory=Counter)
    current_lane: Optional[int] = None   # confirmed lane
    _pending_lane: Optional[int] = None
    _pending_count: int = 0
    _pending_start: int = 0               # frame of the first detection in the pending lane
    lane_changes: list = field(default_factory=list)  # [{"frame", "time_sec", "from_lane", "to_lane"}]

    def update_lane(self, lane: Optional[int], frame_idx: int, fps: float, min_frames: int) -> Optional[dict]:
        """Record lane; a change is confirmed only after `min_frames` consecutive frames in the new lane.
        Returns the change dict on the frame it is confirmed, else None."""
        if lane is None:
            return None
        self.lane_votes[lane] += 1
        if self.current_lane is None:
            self.current_lane = lane
            return None
        if lane == self.current_lane:
            self._pending_lane, self._pending_count = None, 0
            return None
        if lane == self._pending_lane:
            self._pending_count += 1
        else:
            self._pending_lane, self._pending_count, self._pending_start = lane, 1, frame_idx
        if self._pending_count >= min_frames:
            start = self._pending_start  # exact even when detections in the pending window had gaps
            self.lane_changes.append({"frame": start, "time_sec": round(start / fps, 3),
                                      "from_lane": self.current_lane, "to_lane": lane})
            self.current_lane, self._pending_lane, self._pending_count = lane, None, 0
            return self.lane_changes[-1]
        return None

    @property
    def main_lane(self) -> Optional[int]:
        return self.lane_votes.most_common(1)[0][0] if self.lane_votes else None

    @property
    def vehicle_class(self) -> str:
        return self.class_votes.most_common(1)[0][0]

    def to_row(self, fps: float) -> dict:
        return {
            "track_id": self.track_id,
            "vehicle_class": self.vehicle_class,
            "first_frame": self.first_frame,
            "last_frame": self.last_frame,
            "first_seen_sec": round(self.first_frame / fps, 3),
            "last_seen_sec": round(self.last_frame / fps, 3),
            "frames_seen": self.frames_seen,
            "avg_confidence": round(self.conf_sum / self.frames_seen, 4),
            "max_confidence": round(self.max_confidence, 4),
            "last_bbox_xyxy": list(self.last_bbox),
            "main_lane": self.main_lane,
            "lane_change_count": len(self.lane_changes),
            "lane_changes": self.lane_changes,
        }


@dataclass
class PipelineConfig:
    model_path: str = DEFAULT_MODEL
    tracker: str = "bytetrack.yaml"
    conf: float = 0.35
    iou: float = 0.5
    imgsz: int = 640
    device: Optional[str] = None  # None -> auto (GPU if available, else CPU)
    max_frames: Optional[int] = None
    lane_mode: str = "auto"                    # "auto" | "off"
    lane_calibration: Optional[str] = None     # JSON polygons; lanes in it override auto detection
    lane_learn_seconds: float = 3.0
    lane_change_min_frames: int = 5
    departure_seconds: float = 0.5             # outside all lanes this long -> LANE_DEPARTURE
    cutin_gap_ratio: float = 0.5               # clear gap (vehicle lengths) below which a moving cut-in is UNSAFE
    crossing_min_frames: int = 5               # frames past a prohibited line before it counts
    rules_path: Optional[str] = None           # lane usage rules; None -> config/lane_rules.json (or defaults)
    evidence: bool = True                      # save evidence images to <out_dir>/evidence/<video>/
    video_id: Optional[str] = None             # id written to the records export; default = input file stem


@dataclass
class PipelineResult:
    input_path: str
    output_video: str
    track_csv: str
    track_json: str
    frames_processed: int
    fps_source: float
    width: int
    height: int
    processing_seconds: float
    processing_fps: float
    unique_tracks: int
    tracks_by_class: dict[str, int]
    total_detections: int
    lane_source: str = "none"
    lanes_detected: int = 0
    lane_file: str = ""
    vehicles_per_lane: dict[str, int] = field(default_factory=dict)
    lane_changes_total: int = 0
    events_csv: str = ""
    events_json: str = ""
    events_by_type: dict[str, int] = field(default_factory=dict)
    violations_total: int = 0
    rules_source: str = ""
    evidence_dir: str = ""
    evidence_saved: int = 0
    evidence_skipped_duplicates: int = 0
    records_json: str = ""
    records_count: int = 0


def _color_for_id(track_id: int) -> tuple[int, int, int]:
    rng = np.random.default_rng(track_id * 9973 + 17)
    c = rng.integers(60, 255, size=3)
    return int(c[0]), int(c[1]), int(c[2])


def draw_detection(frame: np.ndarray, box: tuple[int, int, int, int], label: str, color: tuple[int, int, int]) -> None:
    x1, y1, x2, y2 = box
    thickness = max(2, round(0.002 * (frame.shape[0] + frame.shape[1]) / 2))
    cv2.rectangle(frame, (x1, y1), (x2, y2), color, thickness, cv2.LINE_AA)
    font_scale = max(0.45, thickness / 4)
    (tw, th), base = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, font_scale, 1)
    ty = y1 - 4 if y1 - th - base - 4 > 0 else y1 + th + base + 4
    cv2.rectangle(frame, (x1, ty - th - base), (x1 + tw + 6, ty + base // 2), color, -1)
    cv2.putText(frame, label, (x1 + 3, ty - base // 2), cv2.FONT_HERSHEY_SIMPLEX, font_scale, (0, 0, 0), 1, cv2.LINE_AA)


class VehicleTrackingPipeline:
    def __init__(self, config: PipelineConfig | None = None):
        self.config = config or PipelineConfig()
        self.model = YOLO(self.config.model_path)

    def process_video(
        self,
        input_path: str | Path,
        output_path: str | Path,
        progress: Callable[[int, int], None] | None = None,
    ) -> PipelineResult:
        input_path, output_path = Path(input_path), Path(output_path)
        if input_path.suffix.lower() not in SUPPORTED_INPUTS:
            raise ValueError(f"Unsupported input '{input_path.suffix}'. Use MP4 or AVI.")
        if not input_path.is_file():
            raise FileNotFoundError(f"Input video not found: {input_path}")
        out_ext = output_path.suffix.lower()
        if out_ext not in FOURCC_BY_EXT:
            raise ValueError("Output must end in .mp4 or .avi")

        cap = cv2.VideoCapture(str(input_path))
        if not cap.isOpened():
            raise RuntimeError(f"OpenCV could not open {input_path}")
        fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 0
        if self.config.max_frames:
            total = min(total, self.config.max_frames) if total else self.config.max_frames

        # validate lanes / rules before creating the output file, so a bad config leaves no broken video behind
        try:
            lane_map: LaneMap = build_lane_map(input_path, (width, height), self.config.lane_mode,
                                               self.config.lane_calibration, self.config.lane_learn_seconds)
            p_lines, p_pairs = load_prohibited(self.config.lane_calibration, (width, height))
            rules = load_rules(self.config.rules_path, (width, height))
            analyzer = ViolationAnalyzer(lane_map, fps, (width, height), p_lines, p_pairs, AnalyzerConfig(
                departure_seconds=self.config.departure_seconds, crossing_min_frames=self.config.crossing_min_frames,
                cutin_gap_ratio=self.config.cutin_gap_ratio), rules=rules)
            evidence = EvidenceWriter(output_path.parent / "evidence", output_path.stem, fps,
                                      {**rules.evidence, "enabled": self.config.evidence and rules.evidence.get("enabled", True)})
        except Exception:
            cap.release()
            raise

        output_path.parent.mkdir(parents=True, exist_ok=True)
        writer = cv2.VideoWriter(str(output_path), cv2.VideoWriter_fourcc(*FOURCC_BY_EXT[out_ext]), fps, (width, height))
        if not writer.isOpened():
            cap.release()
            raise RuntimeError(f"OpenCV could not create {output_path}")

        tracks: dict[int, TrackRecord] = {}
        frame_rows: list[dict] = []  # one per vehicle per frame, for the validated records export
        total_detections = 0
        frame_idx = 0
        start = time.perf_counter()
        try:
            while True:
                if self.config.max_frames and frame_idx >= self.config.max_frames:
                    break
                ok, frame = cap.read()
                if not ok:
                    break
                results = self.model.track(
                    frame,
                    persist=True,  # keep ByteTrack state across frames
                    tracker=self.config.tracker,
                    classes=list(VEHICLE_CLASSES),
                    conf=self.config.conf,
                    iou=self.config.iou,
                    imgsz=self.config.imgsz,
                    device=self.config.device,
                    verbose=False,
                )
                boxes = results[0].boxes
                lane_map.draw(frame)
                analyzer.draw_static(frame)
                observations: list[Observation] = []
                if boxes is not None and boxes.id is not None:
                    xyxy = boxes.xyxy.cpu().numpy().astype(int)
                    ids = boxes.id.cpu().numpy().astype(int)
                    clss = boxes.cls.cpu().numpy().astype(int)
                    confs = boxes.conf.cpu().numpy()
                    for (x1, y1, x2, y2), tid, cls, cf in zip(xyxy, ids, clss, confs):
                        name = VEHICLE_CLASSES.get(int(cls))
                        if name is None:
                            continue
                        tid, cf = int(tid), float(cf)
                        rec = tracks.get(tid)
                        if rec is None:
                            rec = tracks[tid] = TrackRecord(track_id=tid, first_frame=frame_idx)
                        rec.class_votes[name] += 1
                        rec.last_frame = frame_idx
                        rec.frames_seen += 1
                        rec.conf_sum += cf
                        rec.max_confidence = max(rec.max_confidence, cf)
                        rec.last_bbox = (int(x1), int(y1), int(x2), int(y2))
                        total_detections += 1
                        lane = lane_map.assign(rec.last_bbox) if lane_map.lanes else None
                        change = rec.update_lane(lane, frame_idx, fps, self.config.lane_change_min_frames)
                        frame_rows.append({"track_id": tid, "frame": frame_idx, "bbox": rec.last_bbox, "lane": lane,
                                           # off its confirmed lane (departing / mid-change) -> that lane;
                                           # otherwise the lane it left at its last confirmed change
                                           "previous_lane": rec.current_lane if lane != rec.current_lane else
                                           (rec.lane_changes[-1]["from_lane"] if rec.lane_changes else None),
                                           "conf": cf})
                        lane_txt = (f" L{lane}" if lane is not None else " L-") if lane_map.lanes else ""
                        observations.append(Observation(tid, rec.vehicle_class, rec.last_bbox, lane, rec.current_lane, change,
                                                        f"{name} #{tid} {cf:.2f}{lane_txt}"))
                n_events = len(analyzer.events)
                analyzer.update(frame_idx, observations)
                for ob in observations:  # draw after analysis so new violations show on this frame
                    tag = analyzer.tag_for(ob.track_id, frame_idx)
                    if tag:
                        draw_detection(frame, ob.box, f"{ob.label} ! {tag}", VIOLATION_COLOR)
                        x1, y1, x2, y2 = ob.box
                        cv2.rectangle(frame, (x1 - 3, y1 - 3), (x2 + 3, y2 + 3), VIOLATION_COLOR, 2, cv2.LINE_AA)
                    else:
                        draw_detection(frame, ob.box, ob.label, _color_for_id(ob.track_id))
                by_id = {ob.track_id: ob for ob in observations}
                for ev in analyzer.events[n_events:]:  # evidence for violations confirmed on this frame
                    if ev["is_violation"] and ev["track_id"] in by_id:
                        ev["evidence_path"] = evidence.save(frame, ev, by_id[ev["track_id"]].box,
                                                            TAG_TEXT[ev["event_type"]], set(by_id)) or ""
                writer.write(frame)
                frame_idx += 1
                if progress:
                    progress(frame_idx, total)
        finally:
            cap.release()
            writer.release()

        elapsed = time.perf_counter() - start
        rows = [t.to_row(fps) for t in sorted(tracks.values(), key=lambda t: t.track_id)]
        csv_path = output_path.with_name(output_path.stem + "_tracks.csv")
        json_path = output_path.with_name(output_path.stem + "_tracks.json")
        by_class = dict(Counter(r["vehicle_class"] for r in rows))
        lane_path = output_path.with_name(output_path.stem + "_lanes.json")
        if lane_map.lanes:
            lane_path.write_text(json.dumps(lane_map.to_calibration(), indent=2))
        per_lane = Counter(str(r["main_lane"]) for r in rows if r["main_lane"] is not None)
        ev_csv = output_path.with_name(output_path.stem + "_events.csv")
        ev_json = output_path.with_name(output_path.stem + "_events.json")
        ev_summary = analyzer.summary()

        result = PipelineResult(
            input_path=str(input_path),
            output_video=str(output_path),
            track_csv=str(csv_path),
            track_json=str(json_path),
            frames_processed=frame_idx,
            fps_source=round(fps, 3),
            width=width,
            height=height,
            processing_seconds=round(elapsed, 2),
            processing_fps=round(frame_idx / elapsed, 2) if elapsed else 0.0,
            unique_tracks=len(rows),
            tracks_by_class=by_class,
            total_detections=total_detections,
            lane_source=lane_map.source,
            lanes_detected=len(lane_map.lanes),
            lane_file=str(lane_path) if lane_map.lanes else "",
            vehicles_per_lane={k: per_lane[k] for k in sorted(per_lane, key=int)},
            lane_changes_total=sum(r["lane_change_count"] for r in rows),
            events_csv=str(ev_csv),
            events_json=str(ev_json),
            events_by_type=ev_summary["events_by_type"],
            violations_total=ev_summary["violations_total"],
            rules_source=rules.source,
            evidence_dir=str(evidence.dir) if evidence.enabled else "",
            evidence_saved=len(evidence.saved),
            evidence_skipped_duplicates=evidence.skipped_duplicates,
            records_json=str(output_path.with_name(output_path.stem + "_records.json")),
            records_count=len(frame_rows),
        )

        fields = list(rows[0].keys()) if rows else list(TrackRecord(0, Counter({"car": 1}), frames_seen=1).to_row(fps).keys())
        with csv_path.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            for r in rows:
                w.writerow({**r, "last_bbox_xyxy": " ".join(map(str, r["last_bbox_xyxy"])),
                            "main_lane": "" if r["main_lane"] is None else r["main_lane"],
                            "lane_changes": ";".join(f"{c['frame']}:{c['from_lane']}->{c['to_lane']}" for c in r["lane_changes"])})
        json_path.write_text(json.dumps({"summary": asdict(result), "config": asdict(self.config),
                                         "lanes": lane_map.to_calibration()["lanes"], "tracks": rows}, indent=2))
        ev_fields = ["event_id", "event_type", "is_violation", "track_id", "vehicle_class", "previous_lane",
                     "current_lane", "frame", "timestamp_sec", "timestamp", "confirmed_frame", "details", "evidence_path"]
        with ev_csv.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=ev_fields)
            w.writeheader()
            for e in analyzer.events:
                w.writerow({k: ("" if e.get(k) is None else e.get(k, "")) for k in ev_fields})
        ev_json.write_text(json.dumps({"summary": ev_summary, "events": analyzer.events}, indent=2))
        export = build_export(self.config.video_id or input_path.stem, str(input_path), str(output_path), frame_rows,
                              {t.track_id: t.vehicle_class for t in tracks.values()}, analyzer.events, fps,
                              width, height, frame_idx, lane_map.source, len(lane_map.lanes))
        write_export(export, Path(result.records_json))
        return result

"""NIRBHAY DRIVE - turns per-frame observations + lane events into the validated Pydantic export."""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from .schemas import BoundingBox, ExportSummary, VehicleFrameRecord, VideoAnalysisExport


def _fmt_ts(sec: float) -> str:
    m, s = divmod(sec, 60)
    return f"{int(m):02d}:{s:06.3f}"


def build_export(video_id: str, source_video: str, annotated_video: str, frame_rows: list[dict],
                 track_classes: dict[int, str], events: list[dict], fps: float, width: int, height: int,
                 frames_processed: int, lane_source: str, lanes_detected: int) -> VideoAnalysisExport:
    """frame_rows: raw per-detection dicts collected in the frame loop
    (track_id, frame, bbox, lane, previous_lane, conf)."""
    by_track: dict[int, list[dict]] = defaultdict(list)
    for r in frame_rows:
        r.setdefault("violation_type", None)
        r.setdefault("violation_confidence", None)
        r.setdefault("evidence", None)
        r.setdefault("departure", False)
        by_track[r["track_id"]].append(r)  # rows arrive in frame order

    for ev in sorted((e for e in events if e["is_violation"]), key=lambda e: e["event_id"]):
        rows = by_track.get(ev["track_id"], [])
        window = [r for r in rows if ev["frame"] <= r["frame"] <= ev["confirmed_frame"]]
        if window:
            vconf = round(sum(r["conf"] for r in window) / len(window), 4)
            for r in window:
                if r["violation_type"] is None:  # first violation wins when windows overlap
                    r["violation_type"] = ev["event_type"]
                    r["violation_confidence"] = vconf
                    r["evidence"] = ev.get("evidence_path") or None
        if ev["event_type"] == "LANE_DEPARTURE":  # departed until the vehicle is back inside a lane
            for r in rows:
                if r["frame"] < ev["frame"]:
                    continue
                if r["lane"] is not None:
                    break
                r["departure"] = True

    records = []
    for r in frame_rows:
        x1, y1, x2, y2 = r["bbox"]
        ts = r["frame"] / fps
        records.append(VehicleFrameRecord(
            video_id=video_id, vehicle_id=r["track_id"], vehicle_type=track_classes[r["track_id"]],
            timestamp_sec=round(ts, 3), timestamp=_fmt_ts(ts), frame_number=r["frame"],
            bounding_box=BoundingBox(x1=max(0, x1), y1=max(0, y1), x2=max(0, x2), y2=max(0, y2)),
            lane_id=r["lane"], previous_lane_id=r["previous_lane"], lane_departure=r["departure"],
            violation_type=r["violation_type"], detection_confidence=round(min(1.0, max(0.0, r["conf"])), 4),
            violation_confidence=r["violation_confidence"],
            evidence_frame_path=r["evidence"],
        ))
    by_type: dict[str, int] = defaultdict(int)
    for rec in records:
        if rec.violation_type:
            by_type[rec.violation_type] += 1
    summary = ExportSummary(frames_processed=frames_processed, fps=fps, width=width, height=height,
                            unique_vehicles=len({r["track_id"] for r in frame_rows}), records=len(records),
                            violation_records=sum(by_type.values()), violations_by_type=dict(by_type),
                            lane_source=lane_source, lanes_detected=lanes_detected)
    return VideoAnalysisExport(video_id=video_id, source_video=source_video, annotated_video=annotated_video,
                               summary=summary, records=records)


def write_export(export: VideoAnalysisExport, path: Path) -> None:
    path.write_text(export.model_dump_json(indent=2))

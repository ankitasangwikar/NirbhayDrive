#!/usr/bin/env python
"""NIRBHAY DRIVE CLI - detect & track vehicles in MP4/AVI road videos.

Examples:
  python run.py samples/traffic.mp4
  python run.py road.avi -o outputs/road_annotated.avi --conf 0.35
  python run.py samples/*.mp4 --max-frames 300
  python run.py road.mp4 --lane-calibration lanes.json     # manual lane polygons
  python run.py road.mp4 --lanes off                       # vehicles only
"""
import argparse
import sys
from pathlib import Path

from nirbhay_drive import PipelineConfig, VehicleTrackingPipeline
from nirbhay_drive.pipeline import DEFAULT_MODEL


def main() -> int:
    p = argparse.ArgumentParser(description="NIRBHAY DRIVE vehicle detection + ByteTrack tracking")
    p.add_argument("inputs", nargs="+", help="input .mp4/.avi video(s)")
    p.add_argument("-o", "--output", help="output video path (single input only); default outputs/<name>_annotated<ext>")
    p.add_argument("--out-dir", default="outputs", help="output folder when --output not given")
    p.add_argument("--conf", type=float, default=0.35, help="detection confidence threshold (default 0.35)")
    p.add_argument("--iou", type=float, default=0.5, help="NMS IoU threshold")
    p.add_argument("--imgsz", type=int, default=640, help="inference image size")
    p.add_argument("--model", default=DEFAULT_MODEL, help="YOLO weights (auto-downloaded)")
    p.add_argument("--tracker", default="bytetrack.yaml", help="tracker config")
    p.add_argument("--device", default=None, help="'cpu', '0' for GPU, etc. Default: auto")
    p.add_argument("--max-frames", type=int, default=None, help="stop after N frames")
    p.add_argument("--lanes", choices=["auto", "off"], default="auto", help="lane identification (default auto)")
    p.add_argument("--lane-calibration", default=None, help="JSON with lane polygons (overrides auto) and/or an 'roi'")
    p.add_argument("--lane-learn-seconds", type=float, default=3.0, help="seconds of video used to learn lanes")
    p.add_argument("--lane-change-frames", type=int, default=5, help="frames in a new lane before a change counts")
    p.add_argument("--departure-seconds", type=float, default=0.5, help="time outside all lanes before LANE_DEPARTURE")
    p.add_argument("--cutin-gap", type=float, default=0.5, help="clear gap (vehicle lengths) below which a moving cut-in is UNSAFE")
    p.add_argument("--crossing-frames", type=int, default=5, help="frames past a prohibited line before it counts")
    p.add_argument("--rules", default=None, help="lane usage rules JSON (default config/lane_rules.json)")
    p.add_argument("--no-evidence", action="store_true", help="do not save evidence images")
    a = p.parse_args()

    if a.output and len(a.inputs) > 1:
        p.error("--output only works with a single input")

    for path in a.inputs:
        # fresh pipeline per video so ByteTrack IDs restart at 1 for each file
        pipe = VehicleTrackingPipeline(PipelineConfig(
            model_path=a.model, tracker=a.tracker, conf=a.conf, iou=a.iou,
            imgsz=a.imgsz, device=a.device, max_frames=a.max_frames,
            lane_mode=a.lanes, lane_calibration=a.lane_calibration,
            lane_learn_seconds=a.lane_learn_seconds, lane_change_min_frames=a.lane_change_frames,
            departure_seconds=a.departure_seconds, cutin_gap_ratio=a.cutin_gap, crossing_min_frames=a.crossing_frames,
            rules_path=a.rules, evidence=not a.no_evidence,
        ))
        src = Path(path)
        out = Path(a.output) if a.output else Path(a.out_dir) / f"{src.stem}_annotated{src.suffix.lower()}"

        def progress(i: int, total: int, name: str = src.name) -> None:
            if i % 25 == 0 or i == total:
                pct = f"{100 * i / total:5.1f}%" if total else ""
                print(f"\r  {name}: frame {i}/{total or '?'} {pct}", end="", flush=True)

        print(f"Processing {src} -> {out}")
        try:
            r = pipe.process_video(src, out, progress)
        except (ValueError, FileNotFoundError, RuntimeError) as e:
            print(f"  ERROR: {e}", file=sys.stderr)
            return 1
        print(f"\n  frames={r.frames_processed} tracks={r.unique_tracks} by_class={r.tracks_by_class} "
              f"detections={r.total_detections} speed={r.processing_fps} fps")
        print(f"  lanes={r.lanes_detected} ({r.lane_source}) vehicles_per_lane={r.vehicles_per_lane} "
              f"lane_changes={r.lane_changes_total}")
        print(f"  video: {r.output_video}\n  csv:   {r.track_csv}\n  json:  {r.track_json}")
        if r.lane_source == "auto" and r.lanes_detected == 0:
            print("  WARNING: no lanes auto-detected; lane events need --lane-calibration with lane polygons")
        print(f"  events={r.events_by_type} violations={r.violations_total}")
        if r.lane_file:
            print(f"  lanes: {r.lane_file}")
        print(f"  events: {r.events_csv}\n          {r.events_json}")
        print(f"  rules: {r.rules_source}")
        print(f"  records: {r.records_json} ({r.records_count} validated vehicle-frame records)")
        if r.evidence_dir:
            print(f"  evidence: {r.evidence_dir} ({r.evidence_saved} saved, "
                  f"{r.evidence_skipped_duplicates} duplicates skipped)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

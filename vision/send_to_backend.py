#!/usr/bin/env python
"""Send a NIRBHAY DRIVE vision export (`*_records.json`) to the central backend.

  python send_to_backend.py outputs/road_annotated_records.json --backend-url http://127.0.0.1:8000

1. POST /api/detections        every per-frame vehicle record (real YOLO + ByteTrack output)
2. POST /api/incidents         one incident per vehicle track and confirmed violation type
3. POST /api/risk/assess       the backend forwards it to the Risk Engine; alerts are created by the backend

The vision export has no speed. Speed (and the lead-vehicle gap) are ESTIMATED from the pixel motion of the
tracked boxes with --meters-per-pixel, an uncalibrated scale; every incident description states this.
"""
import argparse
import json
import math
import re
import sys
import urllib.error
import urllib.request
from collections import defaultdict
from datetime import datetime, timedelta, timezone

BATCH = 500
VIOLATION_MAP = {"WRONG_DIRECTION": "wrong_way"}
INCIDENT_TYPE = {"LANE_DEPARTURE": "lane_departure", "UNSAFE_LANE_CHANGE": "lane_change"}


def post(base_url, path, body):
    req = urllib.request.Request(f"{base_url.rstrip('/')}/api{path}", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "User-Agent": "nirbhay-vision-sender/1.0"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        raise SystemExit(f"POST {path} failed: HTTP {exc.code} {exc.read().decode()[:400]}")
    except urllib.error.URLError as exc:
        raise SystemExit(f"POST {path} failed: backend unreachable ({exc.reason})")


def safe_id(video_id, track_id):
    return re.sub(r"[^A-Za-z0-9_.:\-]", "_", f"{video_id}:{track_id}")[:64]


def to_detection(rec, vid, ts):
    b = rec["bounding_box"]
    if b["x2"] <= b["x1"] or b["y2"] <= b["y1"]:
        return None
    v = rec["violation_type"]
    return {
        "vehicle_id": vid, "timestamp": ts.isoformat(), "vehicle_type": rec["vehicle_type"],
        "bounding_box": {k: b[k] for k in ("x1", "y1", "x2", "y2")}, "confidence": rec["detection_confidence"],
        "lane_id": rec["lane_id"], "lane_departure": rec["lane_departure"],
        "violation_type": "none" if v is None else VIOLATION_MAP.get(v, v.lower()),
        "evidence_frame": rec["evidence_frame_path"], "frame_id": rec["frame_number"],
    }


def centre(rec):
    b = rec["bounding_box"]
    return (b["x1"] + b["x2"]) / 2, (b["y1"] + b["y2"]) / 2


def speed_mps(track, frame, fps, mpp):
    """Mean speed over the +/-0.5 s of track around `frame`; None when the track barely moved on record."""
    n = max(1, round(fps * 0.5))
    near = [r for r in track if abs(r["frame_number"] - frame) <= n]
    if len(near) < 2 or near[-1]["frame_number"] == near[0]["frame_number"]:
        return None
    (x0, y0), (x1, y1) = centre(near[0]), centre(near[-1])
    return math.hypot(x1 - x0, y1 - y0) * mpp * fps / (near[-1]["frame_number"] - near[0]["frame_number"])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("records_json", help="<video>_annotated_records.json produced by run.py / process_road_video")
    p.add_argument("--backend-url", required=True)
    p.add_argument("--camera-id", default=None, help="camera identifier stored with every detection")
    p.add_argument("--meters-per-pixel", type=float, default=0.05, help="UNCALIBRATED scale used to estimate speed/gap")
    p.add_argument("--no-incidents", action="store_true", help="only send detections")
    a = p.parse_args()

    export = json.load(open(a.records_json))
    video_id, summary, records = export["video_id"], export["summary"], export["records"]
    fps = summary["fps"]
    start = datetime.fromisoformat(export["generated_at"]).astimezone(timezone.utc) - timedelta(seconds=summary["frames_processed"] / fps)

    payloads, owners = [], []
    for rec in records:
        det = to_detection(rec, safe_id(video_id, rec["vehicle_id"]), start + timedelta(seconds=rec["timestamp_sec"]))
        if det is None:
            continue
        if a.camera_id:
            det["camera_id"] = a.camera_id
        payloads.append(det)
        owners.append(rec)
    det_ids = []
    for i in range(0, len(payloads), BATCH):
        det_ids += post(a.backend_url, "/detections", {"detections": payloads[i:i + BATCH]})["detection_ids"]
    print(f"detections sent: {len(det_ids)} of {len(records)} records ({len(records) - len(payloads)} skipped: degenerate box)")
    if a.no_incidents:
        return 0

    tracks, by_frame, groups = defaultdict(list), defaultdict(list), defaultdict(list)
    for rec, did in zip(owners, det_ids):
        tracks[rec["vehicle_id"]].append(rec)
        by_frame[rec["frame_number"]].append(rec)
        if rec["violation_type"]:
            groups[(rec["vehicle_id"], rec["violation_type"])].append((rec, did))

    created = assessed = skipped = 0
    results = []
    for (track_id, vtype), items in sorted(groups.items(), key=lambda kv: kv[1][0][0]["frame_number"]):
        first = items[0][0]
        f0 = first["frame_number"]
        ego_speed = speed_mps(tracks[track_id], f0, fps, a.meters_per_pixel)
        lead, lead_gap = None, None
        others = [r for r in by_frame[f0] if r["vehicle_id"] != track_id]
        if others:
            ex, ey = centre(first)
            lead = min(others, key=lambda r: math.hypot(centre(r)[0] - ex, centre(r)[1] - ey))
            lead_gap = math.hypot(centre(lead)[0] - ex, centre(lead)[1] - ey) * a.meters_per_pixel
        vid = safe_id(video_id, track_id)
        note = (f"Vision violation {vtype} on tracked vehicle {track_id} of video {video_id}. Speed and gap are ESTIMATED from "
                f"pixel motion at an uncalibrated {a.meters_per_pixel} m/pixel; the nearest other tracked vehicle is used as lead.")
        incident = post(a.backend_url, "/incidents", {
            "timestamp": (start + timedelta(seconds=first["timestamp_sec"])).isoformat(), "vehicle_ids": [vid],
            "detection_ids": [d for _, d in items][:200], "incident_type": INCIDENT_TYPE.get(vtype, "traffic_violation"),
            "location": {"description": f"Video {video_id}", **({"camera_id": a.camera_id} if a.camera_id else {})},
            "detection_details": {"source": "vision", "video_id": video_id, "violation_type": vtype, "frames": [f0, items[-1][0]["frame_number"]],
                                  "violation_confidence": first["violation_confidence"], "evidence_frame": first["evidence_frame_path"],
                                  "speed_estimated": True, "meters_per_pixel": a.meters_per_pixel},
            "description": note[:1000]})
        created += 1
        if ego_speed is None:
            skipped += 1
            print(f"  {incident['incident_id']} {vtype} track {track_id}: risk skipped (too little track motion to estimate speed)")
            continue
        body = {"incident_id": incident["incident_id"], "ego_vehicle": {"vehicle_id": vid, "speed_mps": round(min(ego_speed, 100), 3)}}
        if lead is not None:
            lead_speed = speed_mps(tracks[lead["vehicle_id"]], f0, fps, a.meters_per_pixel)
            if lead_speed is not None:
                body["lead_vehicle"] = {"vehicle_id": safe_id(video_id, lead["vehicle_id"]), "speed_mps": round(min(lead_speed, 100), 3)}
                body["gap_m"] = round(min(lead_gap, 1000), 3)
        res = post(a.backend_url, "/risk/assess", body)
        assessed += 1
        r = res["assessment"]["result"]
        results.append((r["severity"], res["alert_created"]))
        print(f"  {incident['incident_id']} {vtype} track {track_id}: risk {r['risk_score']} {r['severity']} alert_created={res['alert_created']}")
    print(f"incidents created: {created}, risk assessed: {assessed}, risk skipped: {skipped}, alerts created: {sum(1 for _, al in results if al)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

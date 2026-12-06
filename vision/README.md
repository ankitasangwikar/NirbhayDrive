# NIRBHAY DRIVE — Vehicle Vision Pipeline

Command-line + Python module for road-video analysis. Everything runs on real model inference:

- **Detection** — Ultralytics **YOLO11n** (COCO weights) on every frame, vehicles only: car, motorcycle, bus, truck.
- **Tracking** — **ByteTrack** persistent IDs (`model.track(..., persist=True, tracker="bytetrack.yaml")`).
- **Lanes** — OpenCV auto detection (grayscale → Gaussian blur → Canny → ROI → Hough) or manual polygons.
- **Lane events** — lane changes, lane departure, unsafe cut-ins, prohibited crossings.
- **Lane usage rules** (`config/lane_rules.json`) — heavy vehicles in restricted lanes, wrong direction, prohibited regions.
- **Evidence** — one JPEG per vehicle per violation type (full frame + close-up).
- **Validated JSON** — Pydantic export with one record per vehicle per frame, ready for a FastAPI backend.

```
vision/
  run.py                    CLI
  nirbhay_drive/
    pipeline.py             frame loop: YOLO11n + ByteTrack, drawing, outputs
    lanes.py                auto lane detection + manual calibration
    events.py               lane change / departure / cut-in / prohibited crossing
    usage.py                lane_rules.json rules + evidence writer
    schemas.py              Pydantic export models
    export.py               builds the validated per-frame export
    service.py              process_road_video() — reusable backend entry point
  config/lane_rules.json    lane usage rules (one set for all videos)
  samples/                  real road clips + calibration files
  tests/                    pytest suite (real inference + rule unit tests)
```

## 1. Setup
```bash
cd /app/vision
python -m pip install -r requirements.txt   # torch CPU build; for a GPU install the CUDA torch build instead
```
- Python 3.11. Tested with ultralytics 8.4.228, torch 2.15 (CPU), opencv-python 5.1, pydantic 2.
- Model weights: `models/yolo11n.pt` (Ultralytics downloads it if it's missing).
- FastAPI is only needed for the backend example. It's already in the backend venv.

## 2. Execution

### CLI
```bash
python run.py samples/highway_720p.mp4                                   # auto lanes, default rules
python run.py samples/highway_clip.avi                                   # AVI in -> AVI out
python run.py samples/expressway_720p.mp4 --lane-calibration samples/expressway_lanes_manual.json
python run.py road.mp4 -o outputs/run1.mp4 --conf 0.35 --device 0 --max-frames 500
python run.py road.mp4 --rules my_rules.json --no-evidence
python run.py a.mp4 b.avi                                                # batch; IDs restart per video
```

| option | default | meaning |
|---|---|---|
| `--conf` / `--iou` / `--imgsz` | 0.35 / 0.5 / 640 | YOLO thresholds and inference size |
| `--model` / `--tracker` | `models/yolo11n.pt` / `bytetrack.yaml` | weights and tracker config |
| `--device` | auto | `cpu`, `0` (GPU) … |
| `--max-frames` | all | stop after N frames |
| `-o` / `--out-dir` | `outputs/` | output video path / folder |
| `--lanes` | `auto` | `auto` or `off` |
| `--lane-calibration` | – | JSON with lane polygons (overrides auto) and/or `roi`, `prohibited_*` |
| `--lane-learn-seconds` | 3 | seconds used to learn auto lanes |
| `--lane-change-frames` | 5 | frames in the new lane before a change counts |
| `--departure-seconds` / `--cutin-gap` / `--crossing-frames` | 0.5 / 0.5 / 5 | event confirmation settings |
| `--rules` | `config/lane_rules.json` | lane usage rules file |
| `--no-evidence` | off | don't save evidence images |

Errors exit with code 1 and a message. Examples: missing file, an extension other than .mp4/.avi, or a bad calibration or rules file. In those cases no output files are created.

### Python / FastAPI backend
```python
from nirbhay_drive.service import process_road_video
export = process_road_video("road.mp4", "outputs", video_id="cam-01",
                            lane_calibration=None, rules_path=None, max_frames=None)
export.summary.records, export.records[0].model_dump()
```
`process_road_video` writes every output listed below and returns a `VideoAnalysisExport` Pydantic model. It's blocking work (CPU/GPU-bound), so in FastAPI run it in a thread pool or background task:

```python
import sys; sys.path.insert(0, "/app/vision")
from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool
from nirbhay_drive.schemas import VideoAnalysisExport
from nirbhay_drive.service import process_road_video

router = APIRouter()

@router.post("/videos/{video_id}/analyze", response_model=VideoAnalysisExport)
async def analyze(video_id: str, max_frames: int | None = None):
    try:
        return await run_in_threadpool(process_road_video, f"/data/{video_id}.mp4", "outputs",
                                       video_id=video_id, max_frames=max_frames)
    except (ValueError, FileNotFoundError) as e:
        raise HTTPException(status_code=400, detail=str(e))
```
This pattern is exercised for real in `tests/test_export_service.py::test_fastapi_integration`. It's not mounted in `/app/backend`; add the router there when the backend needs it. A full video takes minutes on CPU, so for long videos use a background job instead of keeping the request open.

The lower-level API is still available:
`VehicleTrackingPipeline(PipelineConfig(...)).process_video(in, out)` returns a `PipelineResult` dataclass.

## 3. Configuration

### Lanes
- **Auto (default):**
  - Learned once from the first 3 s, then fixed for the whole video.
  - Steps: median background (removes moving vehicles) → grayscale → Gaussian blur → Canny → ROI mask → `HoughLinesP` → keep steep, bright (painted) segments → cluster into boundaries.
  - Lanes are the areas between neighbouring boundaries, starting just below the vanishing point. Textured gaps (medians, verges) and very narrow gaps are dropped.
  - Lanes are numbered 1..N left to right.
- **Manual:** `--lane-calibration file.json`. Coordinates are scaled if the video size differs from `frame_size`.
  ```json
  { "frame_size": [1280, 720],
    "lanes": [ {"id": 1, "polygon": [[493,237],[523,237],[318,720],[49,720]]} ],
    "roi": [[0,720],[0,446],[422,237],[857,237],[1280,446],[1280,720]],
    "prohibited_boundaries": [[1, 2]],
    "prohibited_lines": [{"id": "median-solid", "points": [[557,237],[582,720]]}] }
  ```
  - A file without `lanes` keeps auto detection, using its `roi` and/or `prohibited_*` keys.
  - Every run writes `<name>_annotated_lanes.json` in this same format, so you can edit it and pass it back in.
- **Lane of a vehicle:** the lane polygon containing the bottom-centre of its box. The video label reads `car #12 0.87 L2`; `L-` means outside all lanes.

### Lane events (`nirbhay_drive/events.py`)
| event_type | violation | rule (all temporally confirmed) |
|---|---|---|
| `LANE_CHANGE` | no | new lane held 5 frames. Normal changes are only this |
| `UNSAFE_LANE_CHANGE` | yes | cut-in with < 0.5 vehicle lengths clear gap to a vehicle already in the target lane, while traffic moves ≥ 1 vehicle length/s |
| `PROHIBITED_CROSSING` | yes | change across a `prohibited_boundaries` pair, or 5 frames past a `prohibited_lines` line (hysteresis band) |
| `LANE_DEPARTURE` | yes | vehicle that had a lane is outside all lanes for 0.5 s, while still inside the lane area |

Guards against false alarms:
- Lane changes are only judged after ≥ 10 frames in the previous lane.
- Boxes touching the frame edge, or wider than 2 lane widths, are ignored.

### Lane usage rules (`config/lane_rules.json`, one set for every video)
| event_type | rule |
|---|---|
| `HEAVY_VEHICLE_RESTRICTED_LANE` | truck/bus held in `heavy_vehicles.restricted_lanes` (default `[2, 3]`) for 1 s |
| `WRONG_DIRECTION` | moving against the lane direction for 0.5 s. Directions are **learned from traffic**: one vote per vehicle, ≥ 3 votes and ≥ 80 % majority. `fixed_directions` can pin a lane |
| `PROHIBITED_REGION` | box bottom-centre inside a `prohibited_regions` polygon (optional `classes` filter) for 5 frames |

- **Reporting:** each violation is reported once per vehicle.
- **On the video:** violators get a red box and tag for 2 s. Lanes show learned direction arrows, restricted lanes show `NO HGV`, prohibited regions are red with `NO ENTRY`, and prohibited lines are red with `NO CROSS`.

## 4. Outputs
All outputs go into the output folder (default `outputs/`), named after the annotated video:

| file | content |
|---|---|
| `<name>_annotated.mp4/.avi` | annotated video (mp4v / XVID, same fps & size as input) |
| `<name>_annotated_records.json` | **validated Pydantic export: one record per vehicle per frame** |
| `<name>_annotated_tracks.csv/.json` | one row per track: class (majority vote), first/last frame, confidences, main lane, lane changes |
| `<name>_annotated_events.csv/.json` | lane events and violations: vehicle ID, class, previous/current lane, frame, timestamp, confirmed frame, details, evidence path |
| `<name>_annotated_lanes.json` | lane polygons used (calibration format) |
| `evidence/<name>_annotated/<type>_id<ID>_f<frame>.jpg` | evidence image per violation |

### Validated record (`schemas.VehicleFrameRecord`)
The real record below is from `outputs/highway_lane2_closed_demo_records.json` (car #34 leaving its lane):
```json
{
  "video_id": "highway_720p",
  "vehicle_id": 34,
  "vehicle_type": "car",
  "timestamp_sec": 20.56,
  "timestamp": "00:20.560",
  "frame_number": 514,
  "bounding_box": {"x1": 336, "y1": 485, "x2": 437, "y2": 568},
  "lane_id": null,
  "previous_lane_id": 1,
  "lane_departure": true,
  "violation_type": "LANE_DEPARTURE",
  "detection_confidence": 0.5924,
  "violation_confidence": 0.6982,
  "evidence_frame_path": "outputs/evidence/highway_lane2_closed_demo/lane_departure_id34_f000525.jpg",
  "verification_status": "pending_review"
}
```

Field meanings:
- **`vehicle_type`:** majority YOLO class over the whole track.
- **`lane_id`:** the lane on this frame; `null` means outside all lanes.
- **`previous_lane_id`:** the confirmed lane the vehicle is leaving (when it's outside it or mid-change); otherwise the lane it left at its last confirmed change.
- **`lane_departure`:** true from the departure's start until the vehicle is back in a lane.
- **`violation_type`:** set on the frames of a violation's confirmation window (event frame to confirmed frame). If two windows overlap, the first one wins.
- **`violation_confidence`:** the mean YOLO detection confidence of that vehicle over the window. It measures how reliable the detection was, not legal certainty.
- **`evidence_frame_path`:** the evidence image for that violation (null if it was skipped as a duplicate).
- **`verification_status`:** always `pending_review`. A human reviewer sets `confirmed` / `rejected` downstream.

The schema rejects out-of-range confidences, unknown vehicle or violation types, inconsistent boxes, a violation without a confidence, and `lane_departure` while `lane_id` is set. The whole file has the shape `VideoAnalysisExport {schema_version, video_id, source_video, annotated_video, generated_at, model, summary, records}`.

### Evidence image
Each image is the full annotated frame: lane boundaries, all boxes, and the violator in red. A header shows the violation label, vehicle ID and class, lanes, timestamp, frame and box. A close-up crop of the vehicle sits on the right.
- **One image per violation:** one per vehicle per violation type.
- **ID switches:** a same-type violation at the same spot within 2 s is skipped if the earlier vehicle is gone, since that's likely the same vehicle with a new ID.
- **Each run:** old evidence for the same video is cleared.

## 5. Tested results (real footage, CPU)
| run | frames | tracks | lanes | events / violations | records |
|---|---|---|---|---|---|
| `highway_720p.mp4`, auto lanes, default rules | 538 | 19 (13 car, 4 truck, 2 bus) | 4 auto | 1 LANE_CHANGE (#34, lane 1→2), 0 violations | 1469 |
| `expressway_720p.mp4` + `expressway_lanes_manual.json` | 600 | 488 (448 car, 36 truck, 4 bus) | 6 manual | 3 LANE_CHANGE (short tracks), 0 violations | 6484 |
| highway + `config/lane_rules_demo_highway.json` (**demo rules**) | 538 | 19 | 4 auto | 2 heavy-lane, 3 region, 3 wrong-way, 8 evidence images | 1469 |
| highway + `samples/highway_lane2_closed_demo.json` (**demo calibration**) | 538 | 19 | 3 manual | 1 LANE_DEPARTURE (#34), 1 evidence image | 1469 |
| `highway_clip.avi` (AVI path) | 100 | 11 | 4 auto | 0 violations | 371 |

Learned lane directions were correct on both clips: highway lanes 1–2 toward the camera and 4 away; expressway lanes 2–3 toward and 4–6 away.

The demo rule files are made up so each rule fires on real footage:
- lane 1 is closed to heavy vehicles;
- there is a works zone in lane 2;
- lane 4 is pinned to the opposite of its real traffic direction, so its normal traffic is reported as wrong-way;
- lane 2 is treated as closed.

Tests: `python -m pytest tests -q -p no:cacheprovider` (about 4 min on CPU) covers:
- the real-inference CLI;
- Pydantic validation, `process_road_video` and the FastAPI pattern;
- rule-level unit tests for every event type and for evidence de-duplication.

## 6. Known limitations
- **Speed:** about 7 frames/s on CPU at 640 px with one process (slower when several run in parallel). Use `--device 0` on a GPU.
- **Fixed camera only:** auto lanes are learned once, which suits fixed traffic cameras. Dashcams and moving cameras need manual polygons.
- **Auto lanes can fail:** on dense or complex scenes (`expressway_720p.mp4`) it finds no usable lanes and prints a warning. Use `--lane-calibration` there.
- **Tracking IDs break up in dense traffic:** ByteTrack (default settings) gave 488 IDs in 20 s (600 frames) on the expressway clip, far more than the vehicles actually visible. Short tracks are deliberately not judged for lane-change violations, so violations in heavy traffic are under-reported.
- **Not seen on real footage:**
  - `UNSAFE_LANE_CHANGE` has only been checked by unit tests.
  - `WRONG_DIRECTION` from *learned* directions has only been checked by unit tests. The real-footage wrong-way hits came from the demo's pinned direction.
  - Both sample clips have no genuine wrong-way driver or cut-in.
- **Pixel-based geometry:** gaps and speeds are measured in pixels relative to box height (perspective approximation), not metres or km/h.
- **Class mistakes:** COCO YOLO11n sometimes labels a truck as a car or misses small, distant vehicles.
- **Lane numbering:**
  - Lane ids are image-left-to-right and mean different lanes on different roads, so one shared `lane_rules.json` assumes similar layouts.
  - `prohibited_boundaries` matches any change spanning the pair; with gaps in lane ids, a 1→3 change also matches `[1, 2]`.
- **Prohibited lines:** a vehicle first seen already past a line is not flagged.
- **First few vehicles:** the first ~3 vehicles in a lane set its learned direction, so a wrong-way vehicle among them may not be flagged.
- **Detection only:** `verification_status` is never set automatically. Every record needs human review before it's used as an enforcement decision.

## Samples
- `samples/highway_720p.mp4`: 538 frames, 25 fps, Roboflow public "vehicles" clip downscaled to 720p.
- `samples/highway_clip.avi`: first 100 frames of the highway clip, as AVI.
- `samples/highway_lanes_manual.json`: manual lanes for the highway clip.
- `samples/expressway_720p.mp4`: 600 frames of dense Montreal expressway (Roboflow public "vehicles-2"), with `samples/expressway_lanes_manual.json` (6 lanes + 4 solid lines).
- `samples/highway_rules_demo.json`: lane 1/2 boundary marked prohibited (demo).
- `samples/highway_lane2_closed_demo.json`: lane 2 left out (demo).
- `config/lane_rules_demo_highway.json`: demo usage rules (see section 5).

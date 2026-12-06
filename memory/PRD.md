# NIRBHAY DRIVE - PRD / status

Road-safety platform: vision (YOLO11n + ByteTrack) -> central FastAPI backend (MongoDB) -> risk engine -> React dashboard.

## Done
- Frontend wired to backend (services/api.js, trafficService.js, useApi, useLiveEvents SSE singleton, alertStore with rollback). Simulated sections keep SIMULATED labels.
- Overview live refresh on SSE, health recheck + status dot, backend SSE graceful shutdown (live_events.py).
- Vision -> backend: vision/send_to_backend.py (detections, incidents, risk assess); backend ViolationType extended with 3 vision rule types.
- E2E verified on isolated DB nirbhay_e2e_test (test_reports/iteration_4..8.json).

## Remaining
- Speed/gap/TTC are ESTIMATED (uncalibrated 0.05 m/px); real camera calibration needed.
- Sender: unknown vision violation types return HTTP 422 (map to "other"); lead vehicle = nearest tracked vehicle.
- Category/speed/lane show "Not recorded"; live feed counts per-frame lane_departure records.
- Risk Analytics, Safety Intervention, trend chart, cameras remain simulated; no backend .env in preview (supervisor backend runs the template server.py).

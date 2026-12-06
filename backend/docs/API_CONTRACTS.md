# NIRBHAY DRIVE — Integration Contracts

Shared conventions for all four modules. Sample payloads in `../samples/` are **MOCK data**.

## Conventions
| Item | Rule |
|---|---|
| Timestamps | ISO 8601 UTC, e.g. `2026-12-06T10:15:30Z` (naive times are treated as UTC) |
| IDs | Backend IDs: `det_…`, `inc_…`, `risk_…`, `cf_…`, `alr_…`. External IDs (`vehicle_id`) match `^[A-Za-z0-9_.:-]{1,64}$` |
| Severity | `LOW`, `MEDIUM`, `HIGH`, `CRITICAL`, `INSUFFICIENT_DATA` (risk engine values) |
| Units | speed `speed_mps` (m/s), acceleration `acceleration_mps2` (m/s², negative = braking), gap `gap_m` (metres) |
| Errors | `{"error": {"code": "...", "message": "...", "details": ...}}` |
| Lists | `{"items": [...], "total": n, "limit": 50, "skip": 0}` |

---

## 1. Computer Vision (Shreya) → Backend
The CV module runs YOLO/lane detection **separately** and pushes results:

`POST /api/detections` with one object, a list, or `{"detections": [...]}` (max 500).

| Field | Type | Required | Notes |
|---|---|---|---|
| vehicle_id | string | yes | tracker ID |
| timestamp | ISO datetime | yes | frame time |
| vehicle_type | `car`,`motorcycle`,`bus`,`truck`,`bicycle`,`auto_rickshaw`,`pedestrian`,`other` | yes | |
| bounding_box | `{x1,y1,x2,y2}` pixels | yes | x2>x1, y2>y1 |
| confidence | float 0–1 | yes | |
| lane_id | string/int | no | ints become strings |
| lane_position | `left`,`center`,`right`,`unknown` | no | default `unknown` |
| lane_departure | bool | no | default false |
| violation_type | `none`,`lane_departure`,`wrong_way`,`overspeeding`,`signal_violation`,`tailgating`,`unsafe_lane_change`,`other` | no | default `none` |
| evidence_frame | string ≤2048 | no | **URL/path only** — `data:` URIs are rejected (no raw video stored) |
| camera_id, frame_id | string | no | |
| speed_mps, acceleration_mps2 | float | no | needed later for risk assessment |

Response `201`:
```json
{"inserted": 2, "detection_ids": ["det_5eee35116bca4e99", "det_41b31975bfa64836"], "detections": [{"...": "stored detection incl. detection_id, received_at"}]}
```
Unknown fields or invalid values → `422`; the whole batch is rejected (nothing partially saved).

---

## 2. Backend → Risk Intelligence (Sumit)
The backend calls Sumit's service over HTTP (`RISK_ENGINE_URL`). It **does not score risk itself**.

`POST {RISK_ENGINE_URL}/api/v1/assess` — body sent by backend:
```json
{"incident_id": "inc_…", "ego_vehicle": {"vehicle_id": "veh_101", "speed_mps": 20, "acceleration_mps2": -4},
 "lead_vehicle": {"vehicle_id": "veh_102", "speed_mps": 8}, "gap_m": 10, "scenario": "rear_end", "road_context": "urban"}
```
`scenario` defaults from the incident type (`rear_end`/`intersection`/`lane_change`, otherwise `general`).

Expected engine response (validated by backend):
```json
{"incident_id": "inc_…", "risk_score": 85, "severity": "CRITICAL", "ttc_seconds": 0.833, "closing_speed_mps": 12.0,
 "factors": ["…"], "explanation": "…", "recommendations": ["…"], "method": "transparent_rule_based_v1"}
```
`POST {RISK_ENGINE_URL}/api/v1/counterfactual` — `{"request": <assess body>, "ego_speed_reduction_mps": 10, "additional_gap_m": 20}` →
`{"original": <result>, "counterfactual": <result>, "score_change": -65, "note": "…"}`

`GET {RISK_ENGINE_URL}/health` → `200` used by `/api/health`.

Error mapping: engine not configured / unreachable / timeout → backend `503`; engine `422` → backend `422`; other errors or wrong response shape → backend `502`. **No fallback scores are ever invented.**

---

## 3. Backend → Dashboard (Ankita)
Base URL: `<backend>/api`. All responses JSON.

| Purpose | Endpoint |
|---|---|
| KPI cards | `GET /analytics/summary` |
| Vehicle activity | `GET /analytics/vehicles?limit=10` |
| Incident history chart | `GET /analytics/incidents?days=7` |
| Risk distribution | `GET /analytics/risks` |
| Tables | `GET /incidents`, `GET /alerts`, `GET /detections` (filters + `limit`/`skip`) |
| Incident risk detail | `GET /risk/{incident_id}` |
| Acknowledge/resolve alert | `PATCH /alerts/{alert_id}` `{"status": "acknowledged"}` |
| Live updates | `GET /live/events` (SSE) |

`GET /analytics/summary` example:
```json
{"generated_at": "2026-12-06T10:46:03Z", "total_detections": 2, "unique_vehicles": 2, "total_incidents": 1,
 "open_incidents": 1, "active_alerts": 1,
 "risk_counts": {"LOW": 0, "MEDIUM": 0, "HIGH": 0, "CRITICAL": 1, "INSUFFICIENT_DATA": 0, "UNASSESSED": 0},
 "recent_alerts": [{"alert_id": "alr_…", "incident_id": "inc_…", "severity": "CRITICAL", "message": "…", "status": "active"}]}
```

### Live updates (SSE)
```js
const es = new EventSource(`${process.env.REACT_APP_BACKEND_URL}/api/live/events`);
["incident.created", "incident.updated", "alert.created", "alert.updated", "risk.assessed", "detection.created"]
  .forEach(t => es.addEventListener(t, e => {
    const { type, timestamp, data } = JSON.parse(e.data);
    // e.g. prepend data to the alerts list, or re-fetch /api/analytics/summary
  }));
```
`EventSource` reconnects automatically. A `: heartbeat` comment is sent every 15 s.

**Polling fallback:** call list endpoints with `?since=<last ISO timestamp>` every 3–5 s
(`/api/incidents?since=…`, `/api/alerts?since=…`, `/api/detections?since=…`).

---

## 4. Backend (Samruddhi) — internal flow
```
CV module ──POST /api/detections──► detections
operator/CV ──POST /api/incidents──► incidents (links vehicle_ids, detection_ids)
POST /api/risk/assess ──► Sumit's engine ──► risk_assessments
                                         ├─► incident.risk_score / severity / ttc_seconds updated
                                         └─► alert auto-created if severity ≥ ALERT_MIN_SEVERITY
                                             (never for LOW / INSUFFICIENT_DATA by default; no duplicates
                                              while an alert of the same severity is open)
every change ──► SSE /api/live/events ──► dashboard
```
Incident `risk_score`/`severity` cannot be set by clients; they come only from the risk engine.
Alert status flow: `active → acknowledged → resolved` (or `active → resolved`).
Only one open (active/acknowledged) alert per incident + severity is allowed; this is enforced by a unique index.
`POST /api/alerts` is an operator override: it may raise an alert from any real assessment, LOW included,
but never from `INSUFFICIENT_DATA` or when the incident has no assessment (`409`).

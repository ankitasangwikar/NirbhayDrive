# NIRBHAY DRIVE — Backend & Integration

AI-powered predictive road safety platform. This backend is the hub that connects:

- **Computer Vision** (Shreya): pushes vehicle detections → `POST /api/detections`
- **Risk Intelligence** (Sumit, `feature/risk-intelligence`): called over HTTP for risk scores, TTC, explanations and counterfactuals
- **Dashboard** (Ankita): reads analytics and receives live updates (SSE)

The backend **does not** run YOLO and **does not** calculate risk. It validates data, stores it in MongoDB, coordinates modules, raises alerts from real risk results, and serves the dashboard.

## Technology stack
Python 3.10+, FastAPI, MongoDB with Motor (async), Pydantic v2, Uvicorn, python-dotenv, HTTPX, Pytest (+ mongomock-motor for unit tests).

## Folder structure
```
backend/
├── app/
│   ├── main.py              # App entry: lifespan (DB connect/close), CORS, error handlers, routers
│   ├── config.py            # Settings from environment variables
│   ├── errors.py            # Central error classes + JSON error handlers
│   ├── database/mongodb.py  # Connection, ping, indexes, get_db dependency
│   ├── integrations/
│   │   ├── computer_vision.py  # Validates/normalises CV payloads (single, list, batch)
│   │   └── risk_engine.py      # HTTP client for Sumit's risk engine
│   ├── models/              # Pydantic models: detection, incident, risk, alert, analytics, health, common
│   ├── routes/              # health, detections, incidents, risk, alerts, analytics, live (SSE)
│   └── services/            # Business logic per domain + live_events broker + query helpers
├── docs/API_CONTRACTS.md    # Exact JSON contracts for every team member
├── samples/                 # MOCK JSON payloads for manual testing
├── tests/                   # Unit tests (mock DB + MOCK risk engine)
│   └── integration/         # Opt-in: real MongoDB / live risk engine
├── pytest.ini
├── requirements.txt
├── .env.example
└── server.py                # Shim for hosts that run `uvicorn server:app`
```

## Installation
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                  # Windows: copy .env.example .env
```

## Environment configuration (`.env`)
| Variable | Required | Description |
|---|---|---|
| `MONGO_URL` | yes | MongoDB connection string |
| `DB_NAME` | yes | Database name, e.g. `nirbhay_drive` |
| `CORS_ORIGINS` | yes | Comma-separated frontend URLs, e.g. `http://localhost:3000` |
| `APP_NAME` | no | Shown in docs and health |
| `RISK_ENGINE_URL` | no | Base URL of Sumit's service, e.g. `http://127.0.0.1:8000`. Empty = integration pending (risk endpoints return 503) |
| `RISK_ENGINE_TIMEOUT_SECONDS` | no | Default 5 |
| `ALERT_MIN_SEVERITY` | no | `LOW`/`MEDIUM`/`HIGH`/`CRITICAL`, default `MEDIUM` |

`.env` is git-ignored. Never commit real credentials.

## MongoDB setup
- **Local:** install MongoDB Community (or `docker run -d -p 27017:27017 mongo:7`), then `MONGO_URL=mongodb://localhost:27017`.
- **MongoDB Atlas:** create a free cluster → Database Access (create user) → Network Access (allow your IP) → Connect → Drivers → copy the string into `.env`:
  `MONGO_URL=mongodb+srv://<user>:<password>@<cluster>.mongodb.net/?retryWrites=true&w=majority`
- On startup the app pings MongoDB and creates indexes on `detections`, `incidents`, `risk_assessments`, `alerts`. If MongoDB is unreachable the app still starts; `/api/health` shows `"database": "disconnected"` and data endpoints return `503`.

## Start the backend
```bash
uvicorn app.main:app --reload --port 8001
```
- API docs (Swagger): http://127.0.0.1:8001/docs
- Health: http://127.0.0.1:8001/api/health

### Connect Sumit's Risk Intelligence module
```bash
git fetch origin
git worktree add ../ri-worktree origin/feature/risk-intelligence   # read-only copy, no merge
cd ../ri-worktree/risk-intelligence && pip install -r requirements.txt
uvicorn app.main:app --port 8000
```
Then set `RISK_ENGINE_URL=http://127.0.0.1:8000` in `backend/.env` and restart. `/api/health` should show `"risk_engine": "connected"`.

## API endpoints
| Method | Path | Description |
|---|---|---|
| GET | `/api/health` | App status, name, version, DB and risk-engine status |
| POST | `/api/detections` | Ingest one/many CV detections |
| GET | `/api/detections` | List (filters: `vehicle_id`, `vehicle_type`, `lane_departure`, `violation_type`, `start`, `end`, `since`, `limit`, `skip`) |
| GET | `/api/detections/{detection_id}` | One detection |
| POST | `/api/incidents` | Create incident |
| GET | `/api/incidents` | List (filters: `severity`, `status`, `incident_type`, `vehicle_id`, `start`, `end`, `since`) |
| GET | `/api/incidents/{incident_id}` | One incident |
| PATCH | `/api/incidents/{incident_id}` | Update status/location/vehicles/details |
| POST | `/api/risk/assess` | Assess via risk engine, store result, update incident, maybe raise alert |
| POST | `/api/risk/counterfactual` | What-if comparison via risk engine (stored, no alert) |
| GET | `/api/risk/{incident_id}` | Assessment history (`kind` filter) |
| POST | `/api/alerts` | Manual alert built from an existing assessment |
| GET | `/api/alerts` | List (filters: `status`, `severity`, `incident_id`, `since`) |
| GET | `/api/alerts/{alert_id}` | One alert |
| PATCH | `/api/alerts/{alert_id}` | `active → acknowledged → resolved` |
| GET | `/api/analytics/summary` | KPIs, risk counts, recent alerts |
| GET | `/api/analytics/vehicles` | Vehicle types, violations, top vehicles |
| GET | `/api/analytics/incidents` | History per day, by type/status/severity |
| GET | `/api/analytics/risks` | Risk distribution, average/max score |
| GET | `/api/live/events` | Server-Sent Events stream |

## Example requests (MOCK data)
```bash
API=http://127.0.0.1:8001/api
curl -X POST $API/detections -H "Content-Type: application/json" -d @samples/mock_detections.json
curl -X POST $API/incidents  -H "Content-Type: application/json" -d @samples/mock_incident.json
# put the returned incident_id into samples/mock_risk_assess.json, then:
curl -X POST $API/risk/assess -H "Content-Type: application/json" -d @samples/mock_risk_assess.json
curl $API/analytics/summary
```
Example `POST /api/risk/assess` response (real output from Sumit's engine):
```json
{"assessment": {"assessment_id": "risk_…", "kind": "assessment",
   "result": {"risk_score": 85, "severity": "CRITICAL", "ttc_seconds": 0.833, "closing_speed_mps": 12.0,
              "factors": ["Positive closing speed: 12.00 m/s", "…"], "explanation": "…",
              "recommendations": ["Create space immediately; …"], "method": "transparent_rule_based_v1"}},
 "incident": {"incident_id": "inc_…", "risk_score": 85, "severity": "CRITICAL", "...": "..."},
 "alert_created": true, "alert_reason": "Alert raised", "alert": {"alert_id": "alr_…", "severity": "CRITICAL", "...": "..."}}
```
Errors always look like `{"error": {"code": "not_found", "message": "Incident 'x' not found"}}`.
Full contracts: [`docs/API_CONTRACTS.md`](docs/API_CONTRACTS.md).

## Testing
```bash
pytest                                   # unit tests: mock DB + MOCK risk engine (no services needed)
RUN_MONGODB_TESTS=1 pytest -m mongodb    # real MongoDB (temporary DB, dropped afterwards)
RISK_ENGINE_LIVE_URL=http://127.0.0.1:8000 pytest -m live_risk_engine   # Sumit's running service
```
Windows CMD: `set RUN_MONGODB_TESTS=1 && pytest -m mongodb`.

## Team integration
- **Shreya (CV):** POST detections in the documented format; send frame references, not images. Include `speed_mps` when available.
- **Sumit (Risk):** keep `/api/v1/assess`, `/api/v1/counterfactual`, `/health` and response fields stable; the backend validates them.
- **Ankita (Dashboard):** use `REACT_APP_BACKEND_URL` + `/api/...`; subscribe to `/api/live/events` (see contracts doc). Add your dev URL to `CORS_ORIGINS`.

## Notes
- SSE uses an in-process broker → run a single Uvicorn worker (fine for the hackathon).
- No video/image data is stored; `evidence_frame` holds only a reference.

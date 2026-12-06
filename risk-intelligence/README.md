# NIRBHAY DRIVE — Risk Intelligence

A standalone FastAPI module for transparent, rule-based road-risk assessment.

## Scope
- TTC estimate for a following vehicle when gap and positive closing speed are available.
- 0–100 heuristic risk score and severity band.
- Human-readable factors, explanation, and safety recommendations.
- Counterfactual comparison for reduced ego speed / increased gap.

**Important:** This is a deterministic rule-based baseline, not a trained ML model, collision probability, or proof of real-world safety. TTC assumes the current relative speed remains constant and is only reported when the ego vehicle is closing on the lead vehicle.

## Run locally
From this directory:

```bash
python -m venv .venv
# Windows CMD:
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs` for interactive API documentation.

## Endpoints
- `GET /health`
- `POST /api/v1/assess`
- `POST /api/v1/counterfactual`

## Example assessment body
```json
{
  "incident_id": "demo-001",
  "scenario": "rear_end",
  "ego_vehicle": {
    "vehicle_id": "ego",
    "speed_mps": 20,
    "acceleration_mps2": -4
  },
  "lead_vehicle": {
    "vehicle_id": "lead",
    "speed_mps": 8
  },
  "gap_m": 10,
  "road_context": "urban"
}
```

## Test
```bash
pytest -q
```

## Integration contract
The initial input is a normalized vehicle-state payload. Coordinate with the central backend owner before connecting this module to the team's live detection stream or choosing a shared API contract.

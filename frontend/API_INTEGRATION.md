# NIRBHAY DRIVE — Future API Integration Contract

Phases 1 and 2 are frontend-only. All replaceable data currently lives in `src/data/mockTrafficData.js`. Future API calls should be introduced in a new `src/services/trafficService.js`; page components should not contain endpoint URLs.

## Expected resources

| Resource | Suggested endpoint | Required fields | Consumed by |
|---|---|---|---|
| Dashboard summary | `GET /api/dashboard/summary` | `totalVehicles: number`, `totalViolations: number`, `highRiskIncidents: number`, `roadRiskLevel: string`, `roadRiskScore: number` | Overview metric cards |
| Vehicle distribution | `GET /api/analytics/vehicle-distribution` | Array of `{ name: string, value: number, color?: string }` | Overview donut chart |
| Violation trends | `GET /api/analytics/violation-trends?range=24h` | Array of `{ time: string, violations: number, highRisk: number }` | Overview line chart |
| Violations | `GET /api/violations` | Array of `{ id, vehicleId, category, location, timestamp, type, severity, status, speed, riskScore, lane, coordinates }` | Overview recent table, Violation History, incident modal |
| Alerts | `GET /api/alerts` | Array of `{ id, title, severity, location, time, timestamp, description, incidentId, read: boolean, dismissed: boolean }` | Safety Alerts page, Overview feed, header unread badge |
| Cameras | `GET /api/cameras` | Array of `{ id, name, location, status, imageUrl? }` | Live Monitoring camera selector |
| Detection events | WebSocket/SSE or `GET /api/detections/recent` | Array of `{ id, vehicle, label, time, severity }` | Live Monitoring event feed |

## Enum values

- `type`: `Improper lane usage`, `Unsafe lane change`, `Lane departure`, `Risky merging`
- `severity`: `Critical`, `High`, `Medium`, `Low`
- `status`: `Under Review`, `Flagged`, `Resolved`, `Dismissed`
- Timestamps should be ISO 8601 strings with timezone information.

## Integration location

1. Add request functions to `src/services/trafficService.js` using the repository's environment-configured base URL.
2. Replace imports from `mockTrafficData.js` inside page components with service hooks.
3. Keep mapping/normalization inside the service layer so the current UI contracts remain stable.
4. Add loading, empty, offline, and error states before enabling production feeds.
5. Live Monitoring must retain the simulation label until a verified camera and detection stream is connected.
## Phase 2 resources

| Resource | Suggested endpoint | Required fields | Consumed by |
|---|---|---|---|
| Risk analytics | `GET /api/risk/analytics?range=24h\|7d\|30d` | `{ totalViolations, overallScore, overallLevel, trend: [{period, score}], severity: [{name, value, color}], roads: [{road, camera, violations, risk, level, dominant, peak, reason}], vehicles: [{name, violations, risk}], categories: [{name, value}], highRiskLocations: roads[] }` | Risk Analytics (`getRiskAnalytics` in the mock layer) |
| Alert actions | `PATCH /api/alerts/{id}` body `{ read?: boolean, dismissed?: boolean }`; `POST /api/alerts/mark-all-read` | Updated alert | `src/data/alertStore.js` (replace actions with service calls) |
| Incident reports | `GET /api/incidents`, `GET /api/incidents/{id}` | Violation fields plus `evidence: { frameId, imageUrl?, note }`, `riskFactors: string[]`, `riskExplanation: string` | Incident Reports table, details view, print layout, CSV export |
| Intervention scenarios | `GET /api/interventions/baseline`, `GET /api/interventions` | Baseline `{ location, riskScore, unsafeLaneChanges }`; interventions `{ id, title, summary, riskDrop, laneChangeDrop, color, reasons: string[] }` | Safety Intervention (`computeScenario`) |

Notes: risk level thresholds (`Low <40`, `Medium 40-69`, `High 70-84`, `Critical >=85`) live in `riskLevel()` and should be returned by the API as `level`. Intervention results are illustrative scenario outputs and must stay labelled as simulated until validated by real field data. CSV export and print layout are generated client-side from the incident objects.

# NIRBHAY DRIVE PRD

## Problem statement
Frontend-only road-safety command-centre prototype (React/CRACO, Tailwind, Recharts, Lucide, React Router). No backend, DB, auth or real CV/AI. All data is simulated mock data in `src/data/mockTrafficData.js` (replaceable via services, see `frontend/API_INTEGRATION.md`).

## Implemented
- Phase 1 (2026-12): Overview, Live Monitoring (static scenes + simulated overlays), Violations (search/filter/sort/modal).
- Phase 2 (2026-12): 3D-style SVG isometric intersection + vehicle illustrations (`components/three-d/IsoScene.jsx`), depth styling (`phase2.css`); Risk Analytics (date ranges, gauge, trend, severity, road, vehicle, category, hotspot table with explanations); Safety Alerts (filters, search, mark read, dismiss/restore, modal, shared store `data/alertStore.js` feeding header badge + Overview); Incident Reports (filters, sort, details modal via `?incident=`, print layout, CSV export); Safety Intervention (presets + toggles, before/after cards, bar charts, explainable reasons).
- Design transformation (2026-12): dark glassmorphism design system (`theme.css`), realistic stock traffic photos with simulated CV detection boxes (`components/common/TrafficScene.jsx`), photo vehicle cards, evidence image frames; isometric SVG scenes removed.
- Data consistency: 342 violations / score 58 / NH-48 Merge 82 shared across Overview, Risk, Intervention.
- Tested: iteration_2.json and iteration_3.json (functional pass; visual/responsive fixes applied).

## Known limitations
All data simulated; alert state session-only; print uses browser print dialog.

## Backlog
P1: service layer + real API; P2: real video/CV, auth, persistence.

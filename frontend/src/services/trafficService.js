import { api } from "@/services/api";
import { trafficImages } from "@/data/mockTrafficData";

export const NOT_RECORDED = "Not recorded";

const SEVERITY = { CRITICAL: "Critical", HIGH: "High", MEDIUM: "Medium", LOW: "Low", INSUFFICIENT_DATA: "Unassessed" };
export const sevLabel = (s) => (s ? SEVERITY[s] || s : "Unassessed");

export const INCIDENT_TYPE_LABELS = {
  rear_end: "Rear-end risk", intersection: "Intersection conflict", lane_change: "Unsafe lane change", lane_departure: "Lane departure",
  near_miss: "Near miss", collision: "Collision", traffic_violation: "Traffic violation", general: "General",
};
export const INCIDENT_STATUS_LABELS = { open: "Flagged", investigating: "Under Review", resolved: "Resolved", dismissed: "Dismissed" };

const pad = (n) => String(n).padStart(2, "0");
export const fmtDateTime = (iso) => {
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? "—" : `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
};
export const fmtTime = (iso, seconds = false) => {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "—";
  return `${pad(d.getHours())}:${pad(d.getMinutes())}${seconds ? `:${pad(d.getSeconds())}` : ""}`;
};

const VEHICLE_META = {
  car: ["Cars", "#0284c7"], motorcycle: ["Motorcycles", "#0d9488"], bus: ["Buses", "#d97706"], truck: ["Trucks", "#e11d48"],
  bicycle: ["Bicycles", "#7c3aed"], auto_rickshaw: ["Auto rickshaws", "#16a34a"], pedestrian: ["Pedestrians", "#db2777"], other: ["Other", "#64748b"],
};
export const mapVehicleDistribution = (byType = {}) =>
  Object.entries(byType).map(([key, value]) => {
    const [name, color] = VEHICLE_META[key] || [key, "#64748b"];
    return { name, value, color };
  });

export const mapIncident = (i) => {
  const loc = i.location || {};
  const hasCoords = loc.latitude != null && loc.longitude != null;
  return {
    id: i.incident_id,
    vehicleId: i.vehicle_ids.join(", "),
    category: NOT_RECORDED,
    location: loc.description || loc.camera_id || NOT_RECORDED,
    timestamp: fmtDateTime(i.timestamp),
    type: INCIDENT_TYPE_LABELS[i.incident_type] || i.incident_type,
    severity: sevLabel(i.severity),
    status: INCIDENT_STATUS_LABELS[i.status] || i.status,
    speed: NOT_RECORDED,
    lane: NOT_RECORDED,
    riskScore: i.risk_score,
    riskLabel: i.risk_score == null ? "Not assessed" : `${i.risk_score}/100`,
    coordinates: hasCoords ? `${loc.latitude.toFixed(4)}°, ${loc.longitude.toFixed(4)}°` : NOT_RECORDED,
    description: i.description,
    evidence: { frameId: i.detection_ids[0] || "none linked", image: trafficImages.highway },
  };
};

export const mapAlert = (a) => ({
  id: a.alert_id,
  title: a.message,
  severity: sevLabel(a.severity),
  location: "See linked incident",
  time: fmtTime(a.timestamp),
  timestamp: fmtDateTime(a.timestamp),
  description: a.explanation,
  recommended: a.recommended_action,
  incidentId: a.incident_id,
  status: a.status,
  source: a.source,
  read: a.status !== "active",
  dismissed: a.status === "resolved",
  rawTimestamp: a.timestamp,
});

const pageOf = (mapper) => (res) => ({ ...res.data, items: res.data.items.map(mapper) });

export const getHealth = () => api.get("/health").then((r) => r.data);
export const listIncidents = (params) => api.get("/incidents", { params }).then(pageOf(mapIncident));
export const listAlerts = (params) => api.get("/alerts", { params }).then((r) => r.data);
export const updateAlert = (id, status) => api.patch(`/alerts/${encodeURIComponent(id)}`, { status }).then((r) => r.data);

export const getOverview = async () => {
  const [summary, vehicles, risks, recent] = await Promise.all([
    api.get("/analytics/summary").then((r) => r.data),
    api.get("/analytics/vehicles").then((r) => r.data),
    api.get("/analytics/risks").then((r) => r.data),
    listIncidents({ limit: 5 }),
  ]);
  return { summary, vehicles, risks, recent, distribution: mapVehicleDistribution(vehicles.by_vehicle_type) };
};

export const getIncidentDetail = async (id) => {
  const key = encodeURIComponent(id);
  const [incident, risk] = await Promise.all([
    api.get(`/incidents/${key}`).then((r) => mapIncident(r.data)),
    api.get(`/risk/${key}`).then((r) => r.data),
  ]);
  return { incident, assessment: risk.latest?.result || null };
};

const countLabel = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;
export const mapLiveEvent = (ev) => {
  const d = ev.data || {};
  const time = fmtTime(ev.timestamp, true);
  switch (ev.type) {
    case "detection.created": {
      const ids = d.vehicle_ids || [];
      const departures = d.lane_departures || 0;
      return { id: ev.type, time, vehicle: ids.slice(0, 2).join(", ") + (ids.length > 2 ? ` +${ids.length - 2}` : ""),
        label: `${countLabel(d.count, "detection")} received${departures ? ` · ${countLabel(departures, "lane departure")}` : ""}`, severity: departures ? "Medium" : "Normal" };
    }
    case "incident.created":
    case "incident.updated":
      return { id: ev.type, time, vehicle: (d.vehicle_ids || []).join(", "),
        label: `${ev.type === "incident.created" ? "Incident created" : "Incident updated"} · ${INCIDENT_TYPE_LABELS[d.incident_type] || d.incident_type}`, severity: d.severity ? sevLabel(d.severity) : "Normal" };
    case "risk.assessed":
      return { id: ev.type, time, vehicle: d.incident_id, label: `Risk assessed · ${d.risk_score}/100`, severity: sevLabel(d.severity) };
    case "alert.created":
    case "alert.updated":
      return { id: ev.type, time, vehicle: d.incident_id, label: `${ev.type === "alert.created" ? "Alert raised" : "Alert updated"} · ${d.message}`, severity: sevLabel(d.severity) };
    default:
      return null;
  }
};

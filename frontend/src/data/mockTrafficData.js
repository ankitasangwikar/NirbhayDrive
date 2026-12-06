export const dashboardStats = {
  totalVehicles: 24892,
  totalViolations: 342,
  highRiskIncidents: 28,
  roadRiskLevel: "Medium",
  roadRiskScore: 58,
};

export const vehicleDistribution = [
  { name: "Cars", value: 13442, color: "#0284c7" },
  { name: "Motorcycles", value: 6472, color: "#0d9488" },
  { name: "Buses", value: 1742, color: "#d97706" },
  { name: "Trucks", value: 2489, color: "#e11d48" },
  { name: "Other", value: 747, color: "#64748b" },
];

export const violationTrends = [
  { time: "00:00", violations: 9, highRisk: 1 }, { time: "03:00", violations: 6, highRisk: 0 },
  { time: "06:00", violations: 18, highRisk: 2 }, { time: "09:00", violations: 52, highRisk: 6 },
  { time: "12:00", violations: 38, highRisk: 3 }, { time: "15:00", violations: 44, highRisk: 4 },
  { time: "18:00", violations: 67, highRisk: 8 }, { time: "21:00", violations: 31, highRisk: 4 },
];

export const violations = [
  { id: "INC-8092", vehicleId: "DL-04-AB-3921", category: "Car", location: "Outer Ring Rd · CAM-01", timestamp: "2026-12-14 14:32", type: "Unsafe lane change", severity: "Critical", status: "Flagged", speed: 92, riskScore: 91, lane: "Lane 3 → 2", coordinates: "28.6139° N, 77.2090° E" },
  { id: "INC-8087", vehicleId: "HR-26-DK-1148", category: "Truck", location: "NH-48 Merge · CAM-03", timestamp: "2026-12-14 14:28", type: "Lane departure", severity: "High", status: "Under Review", speed: 84, riskScore: 82, lane: "Lane 2 → Shoulder", coordinates: "28.4595° N, 77.0266° E" },
  { id: "INC-8081", vehicleId: "UP-16-CQ-7024", category: "Motorcycle", location: "Sector 9 Junction · CAM-02", timestamp: "2026-12-14 14:19", type: "Risky merging", severity: "High", status: "Flagged", speed: 71, riskScore: 78, lane: "Merge → Lane 1", coordinates: "28.5747° N, 77.3560° E" },
  { id: "INC-8075", vehicleId: "DL-01-MZ-8832", category: "Bus", location: "Central Arterial · CAM-02", timestamp: "2026-12-14 14:08", type: "Improper lane usage", severity: "Medium", status: "Resolved", speed: 58, riskScore: 57, lane: "Restricted Lane", coordinates: "28.6328° N, 77.2197° E" },
  { id: "INC-8069", vehicleId: "RJ-14-GH-2270", category: "Car", location: "Outer Ring Rd · CAM-01", timestamp: "2026-12-14 13:54", type: "Lane departure", severity: "Low", status: "Dismissed", speed: 63, riskScore: 31, lane: "Lane 1 boundary", coordinates: "28.7041° N, 77.1025° E" },
  { id: "INC-8062", vehicleId: "DL-08-BX-5126", category: "Car", location: "NH-48 Merge · CAM-03", timestamp: "2026-12-14 13:47", type: "Risky merging", severity: "Critical", status: "Under Review", speed: 96, riskScore: 94, lane: "Ramp → Lane 2", coordinates: "28.4950° N, 77.0890° E" },
  { id: "INC-8056", vehicleId: "HR-55-AT-9044", category: "Truck", location: "Freight Corridor · CAM-04", timestamp: "2026-12-14 13:31", type: "Improper lane usage", severity: "Medium", status: "Resolved", speed: 61, riskScore: 62, lane: "Lane 1", coordinates: "28.4089° N, 76.9784° E" },
  { id: "INC-8048", vehicleId: "UP-14-EL-3309", category: "Motorcycle", location: "Central Arterial · CAM-02", timestamp: "2026-12-14 13:18", type: "Unsafe lane change", severity: "High", status: "Flagged", speed: 77, riskScore: 80, lane: "Lane 1 → 3", coordinates: "28.6200° N, 77.2100° E" },
  { id: "INC-8041", vehicleId: "DL-03-CW-7415", category: "Bus", location: "Outer Ring Rd · CAM-01", timestamp: "2026-12-14 12:59", type: "Lane departure", severity: "Medium", status: "Under Review", speed: 55, riskScore: 54, lane: "Lane 4 boundary", coordinates: "28.6970° N, 77.1180° E" },
  { id: "INC-8033", vehicleId: "PB-10-FN-1280", category: "Car", location: "Sector 9 Junction · CAM-02", timestamp: "2026-12-14 12:43", type: "Risky merging", severity: "Low", status: "Dismissed", speed: 48, riskScore: 28, lane: "Turn pocket", coordinates: "28.5790° N, 77.3480° E" },
  { id: "INC-8028", vehicleId: "DL-12-JK-6624", category: "Car", location: "NH-48 Merge · CAM-03", timestamp: "2026-12-14 12:35", type: "Unsafe lane change", severity: "Critical", status: "Resolved", speed: 101, riskScore: 96, lane: "Lane 2 → 1", coordinates: "28.4660° N, 77.0410° E" },
  { id: "INC-8020", vehicleId: "HR-29-PC-4487", category: "Truck", location: "Freight Corridor · CAM-04", timestamp: "2026-12-14 12:16", type: "Improper lane usage", severity: "Low", status: "Resolved", speed: 46, riskScore: 34, lane: "Overtaking Lane", coordinates: "28.3910° N, 77.0010° E" },
];

export const cameras = [
  { id: "CAM-01", name: "Outer Ring Expressway", location: "North Corridor · Km 14.2", status: "Online", image: "https://images.unsplash.com/photo-1765246312044-fda48c0d6d16?auto=format&fit=crop&w=1600&q=80" },
  { id: "CAM-02", name: "Central City Junction", location: "Sector 9 Metro Intersection", status: "Online", image: "https://images.unsplash.com/photo-1567563549378-81212b9631e4?auto=format&fit=crop&w=1600&q=85" },
  { id: "CAM-03", name: "South Flyover Merge", location: "East Hub Bypass Exit", status: "Online", image: "https://images.unsplash.com/photo-1519994007676-baabab4bf574?auto=format&fit=crop&w=1600&q=85" },
];

export const detectionEvents = [
  { id: "EVT-4421", vehicle: "DL-04-AB-3921", label: "Unsafe lane change", time: "14:32:08", severity: "Critical" },
  { id: "EVT-4419", vehicle: "HR-26-DK-1148", label: "Lane departure", time: "14:31:54", severity: "High" },
  { id: "EVT-4417", vehicle: "UP-16-CQ-7024", label: "Vehicle tracked · Lane 2", time: "14:31:42", severity: "Normal" },
  { id: "EVT-4414", vehicle: "DL-01-MZ-8832", label: "Vehicle tracked · Lane 1", time: "14:31:19", severity: "Normal" },
];

/* ---------- Phase 2 data layer (SIMULATED; replace with API services) ---------- */
export const riskLevel = (score) => (score >= 85 ? "Critical" : score >= 70 ? "High" : score >= 40 ? "Medium" : "Low");
export const severityColors = { Low: "#10b981", Medium: "#f59e0b", High: "#f97316", Critical: "#dc2626" };

const alertSeed = [
  ["ALT-112", "Minor lane boundary drift logged", "Low", "Freight Corridor · CAM-04", "12:17", "Overtaking lane boundary crossed at low speed. Logged for pattern tracking only.", "INC-8020", true],
  ["ALT-111", "Low-risk turn pocket merge", "Low", "Sector 9 Junction · CAM-02", "12:44", "Car merged from turn pocket with adequate gap. No operator action required.", "INC-8033", true],
  ["ALT-110", "Lane 1 boundary touch recorded", "Low", "Outer Ring Rd · CAM-01", "13:55", "Brief boundary contact on Lane 1. Recorded for corridor statistics.", "INC-8069", true],
  ["ALT-109", "Critical lane change at 101 km/h", "Critical", "NH-48 Merge · CAM-03", "12:36", "Vehicle moved Lane 2 to Lane 1 at 101 km/h with a short gap. Incident resolved by patrol.", "INC-8028", true],
  ["ALT-108", "Truck in restricted lane", "Medium", "Freight Corridor · CAM-04", "13:32", "Heavy vehicle used Lane 1 outside permitted window. Moderate conflict potential.", "INC-8056", false],
  ["ALT-107", "Bus lane boundary crossing", "Medium", "Outer Ring Rd · CAM-01", "13:00", "Bus crossed Lane 4 boundary during dense flow. Review recommended.", "INC-8041", false],
  ["ALT-106", "Motorcycle weaving across lanes", "High", "Central Arterial · CAM-02", "13:19", "Motorcycle moved Lane 1 to Lane 3 at 77 km/h between two slower vehicles.", "INC-8048", false],
  ["ALT-105", "Critical ramp merge conflict", "Critical", "NH-48 Merge · CAM-03", "13:48", "Car entered Lane 2 from the ramp at 96 km/h, closing the following gap to under one second.", "INC-8062", false],
  ["ALT-104", "Critical lane conflict detected", "Critical", "Outer Ring Rd · CAM-01", "14:32", "Unsafe Lane 3 to Lane 2 change at 92 km/h with a following vehicle inside the safe gap.", "INC-8092", false],
  ["ALT-103", "Heavy vehicle entered shoulder", "High", "NH-48 Merge · CAM-03", "14:28", "Truck drifted from Lane 2 onto the shoulder at 84 km/h. Possible driver fatigue indicator.", "INC-8087", false],
  ["ALT-102", "Two-vehicle merge risk elevated", "High", "Sector 9 Junction · CAM-02", "14:19", "Motorcycle and car converged on the Lane 1 merge point within a very small gap.", "INC-8081", false],
  ["ALT-101", "Traffic density above corridor baseline", "Medium", "Central Arterial · CAM-02", "14:09", "Lane occupancy exceeded the corridor baseline, raising conflict potential.", "INC-8075", false],
];
export const safetyAlerts = [...alertSeed].sort((a, b) => b[4].localeCompare(a[4])).map(([id, title, severity, location, time, description, incidentId, read]) => ({
  id, title, severity, location, time, timestamp: `2026-12-14 ${time}`, description, incidentId, read, dismissed: false,
}));

const SPEED_LIMIT = 60;
const typeFactor = {
  "Unsafe lane change": "Abrupt lateral movement reduces the following gap and is the leading precursor of side-swipe collisions.",
  "Lane departure": "Leaving the lane boundary exposes the vehicle to adjacent traffic and roadside hazards.",
  "Risky merging": "Merging with a short gap forces nearby vehicles to brake or swerve.",
  "Improper lane usage": "Using a restricted or unsuitable lane disrupts flow and increases speed differentials.",
};
const categoryFactor = {
  Car: "Passenger car: moderate mass, high share of corridor traffic.",
  Motorcycle: "Motorcycle: low visibility and high injury severity in any collision.",
  Truck: "Heavy truck: long stopping distance and large blind zones.",
  Bus: "Bus: high passenger exposure if a conflict occurs.",
};
export const incidentReports = violations.map((v, i) => {
  const over = v.speed - SPEED_LIMIT;
  return {
    ...v,
    evidence: { frameId: `FRM-${20260 + i}-${v.id.slice(-4)}`, note: "Evidence placeholder: no real camera frame is attached in this prototype." },
    riskFactors: [
      over > 0 ? `Recorded speed ${v.speed} km/h is ${over} km/h above the ${SPEED_LIMIT} km/h reference limit.` : `Recorded speed ${v.speed} km/h is within the ${SPEED_LIMIT} km/h reference limit.`,
      typeFactor[v.type], categoryFactor[v.category],
    ],
    riskExplanation: `Simulated risk score ${v.riskScore}/100 (${v.severity}). ${typeFactor[v.type]}`,
  };
});

const roadBase = [
  { road: "NH-48 Merge", camera: "CAM-03", violations: 96, risk: 82, dominant: "Risky merging", peak: "18:00–21:00", reason: "Short ramp acceleration lane with high-speed merges (up to 101 km/h) concentrated in the evening peak." },
  { road: "Outer Ring Rd", camera: "CAM-01", violations: 84, risk: 62, dominant: "Unsafe lane change", peak: "09:00–12:00", reason: "Dense multi-lane flow where repeated Lane 3 to Lane 2 changes leave very small following gaps." },
  { road: "Sector 9 Junction", camera: "CAM-02", violations: 62, risk: 50, dominant: "Risky merging", peak: "18:00–21:00", reason: "Mixed motorcycle and car traffic converging at a merge pocket with limited lane markings." },
  { road: "Central Arterial", camera: "CAM-02", violations: 58, risk: 40, dominant: "Improper lane usage", peak: "15:00–18:00", reason: "Bus and restricted-lane misuse at moderate speeds; lower collision energy but frequent conflicts." },
  { road: "Freight Corridor", camera: "CAM-04", violations: 42, risk: 33, dominant: "Improper lane usage", peak: "12:00–15:00", reason: "Heavy trucks in the wrong lane at low speeds; high mass but low conflict frequency." },
];
const severityBase = { Low: 193, Medium: 121, High: 19, Critical: 9 };
const typeBase = { "Unsafe lane change": 104, "Lane departure": 91, "Risky merging": 77, "Improper lane usage": 70 };
const vehicleBase = [
  { name: "Cars", violations: 148, risk: 52 }, { name: "Motorcycles", violations: 94, risk: 71 },
  { name: "Trucks", violations: 56, risk: 66 }, { name: "Buses", violations: 28, risk: 49 }, { name: "Other", violations: 16, risk: 38 },
];
const rangeConfig = {
  "24h": { label: "Last 24 hours", factor: 1, shift: [0, 0, 0, 0, 0], trendLabel: "Hourly blocks",
    trend: [["00:00", 41], ["03:00", 36], ["06:00", 47], ["09:00", 63], ["12:00", 55], ["15:00", 59], ["18:00", 71], ["21:00", 58]] },
  "7d": { label: "Last 7 days", factor: 6.4, shift: [-4, -3, -2, -2, -1], trendLabel: "Daily average",
    trend: [["08 Dec", 49], ["09 Dec", 52], ["10 Dec", 54], ["11 Dec", 51], ["12 Dec", 57], ["13 Dec", 55], ["14 Dec", 58]] },
  "30d": { label: "Last 30 days", factor: 25.5, shift: [-7, -5, -4, -3, -2], trendLabel: "3-day average",
    trend: [["15 Nov", 44], ["18 Nov", 46], ["21 Nov", 45], ["24 Nov", 48], ["27 Nov", 50], ["30 Nov", 49], ["03 Dec", 52], ["06 Dec", 53], ["09 Dec", 55], ["12 Dec", 56]] },
};
export const riskRangeOptions = Object.entries(rangeConfig).map(([value, c]) => ({ value, label: c.label }));

const scaleTo = (entries, total) => {
  const sum = entries.reduce((a, [, v]) => a + v, 0);
  const raw = entries.map(([k, v]) => [k, (v * total) / sum]);
  const floors = raw.map(([k, v]) => [k, Math.floor(v)]);
  let rest = total - floors.reduce((a, [, v]) => a + v, 0);
  const order = raw.map(([, v], i) => [v - Math.floor(v), i]).sort((a, b) => b[0] - a[0]);
  for (let n = 0; n < rest; n += 1) floors[order[n][1]][1] += 1;
  return floors.map(([, v]) => v);
};

export const getRiskAnalytics = (range = "24h") => {
  const cfg = rangeConfig[range];
  const total = Math.round(dashboardStats.totalViolations * cfg.factor);
  const roadCounts = scaleTo(roadBase.map((r) => [r.road, r.violations]), total);
  const roads = roadBase.map((r, i) => ({ ...r, violations: roadCounts[i], risk: r.risk + cfg.shift[i], level: riskLevel(r.risk + cfg.shift[i]) }));
  const overall = Math.round(roads.reduce((a, r) => a + r.risk * r.violations, 0) / total);
  const sevCounts = scaleTo(Object.entries(severityBase), total);
  const typeCounts = scaleTo(Object.entries(typeBase), total);
  const vehCounts = scaleTo(vehicleBase.map((v) => [v.name, v.violations]), total);
  return {
    range, label: cfg.label, trendLabel: cfg.trendLabel, totalViolations: total, overallScore: overall, overallLevel: riskLevel(overall),
    trend: cfg.trend.map(([period, score]) => ({ period, score })),
    severity: ["Critical", "High", "Medium", "Low"].map((name) => ({ name, value: sevCounts[Object.keys(severityBase).indexOf(name)], color: severityColors[name] })),
    roads,
    vehicles: vehicleBase.map((v, i) => ({ ...v, violations: vehCounts[i], risk: Math.max(10, v.risk + Math.round(cfg.shift[0] / 2)) })),
    categories: Object.keys(typeBase).map((name, i) => ({ name, value: typeCounts[i] })),
    highRiskLocations: [...roads].sort((a, b) => b.risk - a.risk),
  };
};

export const interventionBaseline = { location: "NH-48 Merge · CAM-03", riskScore: 82, unsafeLaneChanges: 24 };
export const interventions = [
  { id: "markings", title: "Improved lane markings", riskDrop: 11, laneChangeDrop: 5, color: "#0284c7",
    summary: "Re-paint merge lanes with high-contrast guide lines and reflective studs.",
    reasons: ["Clearer lane edges help drivers judge the merge point earlier.", "Reflective studs improve guidance at night when 18:00–21:00 peaks occur."] },
  { id: "signage", title: "Better road signage", riskDrop: 7, laneChangeDrop: 3, color: "#0d9488",
    summary: "Add advance merge warnings and lane-assignment signs 500 m before the ramp.",
    reasons: ["Early notice reduces last-second lane changes.", "Lane-assignment signs lower confusion for unfamiliar heavy vehicles."] },
  { id: "warnings", title: "Driver safety warnings", riskDrop: 6, laneChangeDrop: 2, color: "#d97706",
    summary: "Variable-message boards advising speed and safe following gap at the merge.",
    reasons: ["Real-time prompts nudge speed down during dense flow.", "Effect is smaller because compliance depends on driver attention."] },
  { id: "enforcement", title: "Lane discipline enforcement", riskDrop: 10, laneChangeDrop: 4, color: "#e11d48",
    summary: "Targeted lane-discipline patrols and automated notices at the hotspot.",
    reasons: ["Visible enforcement reduces repeat unsafe merging.", "Combines well with signage so drivers know the rule being applied."] },
];
export const interventionPresets = [
  { id: "baseline", label: "No intervention", ids: [] },
  { id: "markings", label: "Markings only", ids: ["markings"] },
  { id: "infrastructure", label: "Infrastructure", ids: ["markings", "signage"] },
  { id: "behaviour", label: "Behaviour + enforcement", ids: ["warnings", "enforcement"] },
  { id: "full", label: "Full package", ids: ["markings", "signage", "warnings", "enforcement"] },
];
export const computeScenario = (activeIds) => {
  const active = interventions.filter((i) => activeIds.includes(i.id));
  const riskScore = interventionBaseline.riskScore - active.reduce((a, i) => a + i.riskDrop, 0);
  const unsafeLaneChanges = interventionBaseline.unsafeLaneChanges - active.reduce((a, i) => a + i.laneChangeDrop, 0);
  return {
    active, riskScore, unsafeLaneChanges, level: riskLevel(riskScore),
    riskImprovement: Math.round(((interventionBaseline.riskScore - riskScore) / interventionBaseline.riskScore) * 100),
    laneChangeImprovement: Math.round(((interventionBaseline.unsafeLaneChanges - unsafeLaneChanges) / interventionBaseline.unsafeLaneChanges) * 100),
  };
};

/* ---------- Imagery (realistic stock photos; replace with camera/evidence URLs) ---------- */
const unsplash = (id, w = 1400) => `https://images.unsplash.com/${id}?auto=format&fit=crop&w=${w}&q=75`;
export const trafficImages = {
  aerialIntersection: "https://images.pexels.com/photos/4062988/pexels-photo-4062988.jpeg?auto=compress&cs=tinysrgb&w=1400",
  highway: unsplash("photo-1765246312044-fda48c0d6d16"),
  vehicles: {
    car: unsplash("photo-1509923483023-c2cfb1f3fa0d", 500),
    motorcycle: unsplash("photo-1558981806-ec527fa84c39", 500),
    truck: unsplash("photo-1778103617525-76877c583fa5", 500),
    bus: unsplash("photo-1564694202883-46e7448c1b26", 500),
    other: unsplash("photo-1676207785114-91aa0157bb28", 500),
  },
};
const cameraImage = (location) => (cameras.find((c) => location.includes(c.id)) || { image: trafficImages.highway }).image;
incidentReports.forEach((r) => { r.evidence.image = cameraImage(r.location); });

/* Simulated detection overlays (percent of scene image) */
export const heroBoxes = [
  { id: "h1", l: 41.2, t: 40, w: 3, h: 5.2, state: "critical", tag: "DL-04-AB-3921" },
  { id: "h2", l: 54.6, t: 56, w: 3, h: 5.8, state: "warning", tag: "HR-26-DK-1148" },
  { id: "h3", l: 54.7, t: 45.2, w: 3.2, h: 5.8, state: "normal", tag: "UP-16-CQ-7024" },
  { id: "h4", l: 38.5, t: 33, w: 3, h: 5.8, state: "normal", tag: "DL-01-MZ-8832" },
  { id: "h5", l: 53.2, t: 28, w: 2.8, h: 5.8, state: "normal", tag: "RJ-14-GH-2270" },
  { id: "h6", l: 40.4, t: 67.5, w: 2.6, h: 5.2, state: "normal", tag: "DL-08-BX-5126" },
];
export const interventionBoxes = [
  { id: "i1", l: 19.6, t: 86.5, w: 10, h: 11.6 }, { id: "i2", l: 34, t: 81.5, w: 6.2, h: 8.8 }, { id: "i3", l: 24.6, t: 76.6, w: 5.6, h: 6.5 },
  { id: "i4", l: 33, t: 71.5, w: 4.1, h: 4.5 }, { id: "i5", l: 80.2, t: 85.4, w: 8.5, h: 8.4 }, { id: "i6", l: 67.2, t: 80.6, w: 7, h: 8.8 },
  { id: "i7", l: 56.5, t: 81.5, w: 6.3, h: 8.5 }, { id: "i8", l: 62.5, t: 75, w: 4, h: 5.3 }, { id: "i9", l: 71.8, t: 92, w: 9.8, h: 8 },
  { id: "i10", l: 84.7, t: 81.9, w: 7.4, h: 6.9 },
].map((b, i) => ({ ...b, tag: `VEH-${String(i + 1).padStart(2, "0")}` }));

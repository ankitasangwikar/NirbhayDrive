import { AlertOctagon, ArrowRight, Car, Flame, ShieldCheck } from "lucide-react";
import { Cell, Line, LineChart, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Link } from "react-router-dom";
import { dashboardStats, heroBoxes, trafficImages, vehicleDistribution, violations, violationTrends } from "@/data/mockTrafficData";
import { useAlerts } from "@/data/alertStore";
import { TrafficScene } from "@/components/common/TrafficScene";
import { PanelHeader, StatusBadge } from "@/components/common/StatusBadge";

const cards = [
  { key: "total-vehicles", label: "Total Vehicles Detected", value: dashboardStats.totalVehicles.toLocaleString(), note: "+12.4% vs last hour", icon: Car, tone: "blue" },
  { key: "total-violations", label: "Total Violations", value: dashboardStats.totalViolations, note: "+4.1% in peak window", icon: AlertOctagon, tone: "orange" },
  { key: "high-risk-incidents", label: "High-Risk Incidents", value: dashboardStats.highRiskIncidents, note: "7 need intervention", icon: Flame, tone: "red" },
  { key: "road-risk-level", label: "Overall Road Risk Level", value: dashboardStats.roadRiskLevel, note: `${dashboardStats.roadRiskScore} / 100 risk score`, icon: ShieldCheck, tone: "amber" },
];

export default function OverviewPage() {
  const alerts = useAlerts().filter((a) => !a.dismissed).slice(0, 4);
  return (
    <div className="page-stack page-enter">
      <section className="page-intro" data-testid="overview-introduction"><div><p className="eyebrow">NETWORK SNAPSHOT · 14 DEC 2026</p><h2>Road safety at a glance</h2><p>Unified simulated telemetry across four monitored corridors.</p></div><Link to="/live-monitoring" className="primary-action" data-testid="open-live-monitoring-button">Open monitoring <ArrowRight size={17} /></Link></section>
      <section className="hero-3d" data-testid="overview-3d-hero">
        <TrafficScene className="hero-scene" image={trafficImages.aerialIntersection} boxes={heroBoxes} alt="Aerial view of a busy road intersection" label="SIMULATED DETECTION OVERLAY" />
        <div className="hero-copy glass-card"><p className="eyebrow">LIVE INTERSECTION · SIMULATED</p><h3>Aerial intersection monitoring</h3><p>Computer-vision style overlays mark simulated vehicle tracks. Red and orange outlines flag the unsafe manoeuvres behind today's risk score of {dashboardStats.roadRiskScore}/100.</p><div className="hero-chips"><span><i className="dot red" /> Violation</span><span><i className="dot orange" /> Elevated</span><span><i className="dot cyan" /> Tracked</span></div><Link to="/safety-intervention" className="primary-action" data-testid="hero-intervention-link">See intervention impact <ArrowRight size={16} /></Link></div>
      </section>
      <section className="stats-grid" data-testid="dashboard-statistics">
        {cards.map(({ key, label, value, note, icon: Icon, tone }) => <article className={`metric-card metric-${tone}`} key={key} data-testid={`stat-${key}`}><div className="metric-top"><span>{label}</span><i><Icon size={20} /></i></div><strong>{value}</strong><small>{note}</small></article>)}
      </section>
      <section className="charts-grid">
        <article className="panel" data-testid="vehicle-distribution-panel"><PanelHeader eyebrow="FLEET MIX" title="Vehicle distribution" /><div className="distribution-content"><div className="chart-wrap"><ResponsiveContainer width="100%" height="100%" initialDimension={{ width: 300, height: 220 }}><PieChart><Pie data={vehicleDistribution} dataKey="value" nameKey="name" innerRadius={62} outerRadius={88} paddingAngle={3}>{vehicleDistribution.map((item) => <Cell key={item.name} fill={item.color} />)}</Pie><Tooltip formatter={(value) => value.toLocaleString()} /></PieChart></ResponsiveContainer><div className="donut-label"><strong>24.9K</strong><span>vehicles</span></div></div><div className="legend-list">{vehicleDistribution.map((item) => <div key={item.name} data-testid={`vehicle-category-${item.name.toLowerCase()}`}><i style={{ background: item.color }} /><span>{item.name}</span><strong>{Math.round((item.value / dashboardStats.totalVehicles) * 100)}%</strong></div>)}</div></div></article>
        <article className="panel trend-panel" data-testid="violation-trends-panel"><PanelHeader eyebrow="24-HOUR ACTIVITY" title="Violation trends" /><div className="line-legend"><span><i className="blue" />All violations</span><span><i className="red" />High-risk events</span></div><div className="trend-chart"><ResponsiveContainer width="100%" height="100%" initialDimension={{ width: 620, height: 218 }}><LineChart data={violationTrends} margin={{ top: 16, right: 26, left: -24, bottom: 0 }}><XAxis dataKey="time" axisLine={false} tickLine={false} tick={{ fill: "#8fa3c2", fontSize: 11 }} /><YAxis axisLine={false} tickLine={false} tick={{ fill: "#8fa3c2", fontSize: 11 }} /><Tooltip /><Line type="monotone" dataKey="violations" name="All violations" stroke="#0077b6" strokeWidth={3} dot={{ r: 3 }} /><Line type="monotone" dataKey="highRisk" name="High-risk events" stroke="#ef4444" strokeWidth={2} dot={false} /></LineChart></ResponsiveContainer></div></article>
      </section>
      <section className="lower-grid">
        <article className="panel table-panel" data-testid="recent-violations-panel"><PanelHeader eyebrow="LATEST EVENTS" title="Recent violations" action={<Link to="/violations" data-testid="view-all-violations-link">View all <ArrowRight size={14} /></Link>} /><div className="table-scroll"><table><thead><tr><th>Incident</th><th>Vehicle</th><th>Violation</th><th>Severity</th><th>Location</th></tr></thead><tbody>{violations.slice(0, 5).map((item) => <tr key={item.id} data-testid={`recent-violation-${item.id}`}><td className="mono">{item.id}</td><td className="mono">{item.vehicleId}</td><td>{item.type}</td><td><StatusBadge value={item.severity} testId={`recent-severity-${item.id}`} /></td><td>{item.location}</td></tr>)}</tbody></table></div></article>
        <article className="panel alerts-panel" data-testid="recent-alerts-panel"><PanelHeader eyebrow="PRIORITY FEED" title="Safety alerts" action={<Link to="/safety-alerts" data-testid="view-all-alerts-link">Manage <ArrowRight size={14} /></Link>} />{alerts.map((alert) => <div className="alert-item" key={alert.id} data-testid={`safety-alert-${alert.id}`}><span className={`alert-marker ${alert.severity.toLowerCase()}`} /><div><strong>{alert.title}</strong><p>{alert.location}</p></div><time>{alert.time}</time></div>)}</article>
      </section>
    </div>
  );
}
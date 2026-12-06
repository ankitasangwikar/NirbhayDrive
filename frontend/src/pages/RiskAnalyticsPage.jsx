import { useMemo, useState } from "react";
import { ArrowDown, ArrowUp, ArrowUpDown } from "lucide-react";
import { Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { getRiskAnalytics, trafficImages, riskLevel, riskRangeOptions, severityColors } from "@/data/mockTrafficData";
import { PanelHeader, StatusBadge } from "@/components/common/StatusBadge";
import { Explain, Segmented, SimBanner } from "@/components/common/Phase2Kit";

const tip = { contentStyle: { borderRadius: 6, border: "1px solid #e2e8f0", fontSize: 11 } };
const axis = { axisLine: false, tickLine: false, tick: { fill: "#8fa3c2", fontSize: 11 } };
const vehicleType = { Cars: "car", Motorcycles: "motorcycle", Trucks: "truck", Buses: "bus", Other: "other" };
const riskColor = (s) => severityColors[riskLevel(s)];

const Gauge = ({ score }) => {
  const r = 78, len = Math.PI * r;
  return (
    <svg viewBox="0 0 200 120" className="gauge" role="img" aria-label={`Overall risk score ${score} of 100`}>
      <path d="M22 104 A78 78 0 0 1 178 104" fill="none" className="gauge-track" strokeWidth="16" strokeLinecap="round" />
      <path d="M22 104 A78 78 0 0 1 178 104" fill="none" stroke={riskColor(score)} strokeWidth="16" strokeLinecap="round" strokeDasharray={`${(score / 100) * len} ${len}`} style={{ transition: "stroke-dasharray .5s ease" }} />
      <text x="100" y="86" textAnchor="middle" fontSize="38" fontWeight="700" fontFamily="JetBrains Mono, monospace" className="gauge-score">{score}</text>
      <text x="100" y="106" textAnchor="middle" fontSize="10" fill="#8fa3c2" fontFamily="JetBrains Mono, monospace">/ 100 RISK SCORE</text>
    </svg>
  );
};

export default function RiskAnalyticsPage() {
  const [range, setRange] = useState("24h");
  const [sort, setSort] = useState({ key: "risk", direction: "desc" });
  const data = useMemo(() => getRiskAnalytics(range), [range]);
  const rows = useMemo(() => [...data.highRiskLocations].sort((a, b) => {
    const av = a[sort.key], bv = b[sort.key];
    const cmp = typeof av === "number" ? av - bv : String(av).localeCompare(String(bv));
    return cmp * (sort.direction === "asc" ? 1 : -1);
  }), [data, sort]);
  const toggle = (key) => setSort((c) => ({ key, direction: c.key === key && c.direction === "desc" ? "asc" : "desc" }));
  const Icon = ({ k }) => (sort.key !== k ? <ArrowUpDown size={13} /> : sort.direction === "asc" ? <ArrowUp size={13} /> : <ArrowDown size={13} />);
  const critHigh = data.severity.filter((s) => s.name === "High" || s.name === "Critical").reduce((a, s) => a + s.value, 0);
  const top = data.highRiskLocations[0];
  const topVehicle = [...data.vehicles].sort((a, b) => b.risk - a.risk)[0];
  const columns = [["risk", "Risk"], ["road", "Location"], ["violations", "Violations"], ["dominant", "Dominant violation"], ["peak", "Peak window"]];

  return (
    <div className="page-stack page-enter">
      <section className="page-intro" data-testid="risk-analytics-introduction">
        <div><p className="eyebrow">RISK INTELLIGENCE · SIMULATED</p><h2>Risk analytics</h2><p>Scores explain where and why conditions are unsafe across four monitored corridors.</p></div>
        <Segmented options={riskRangeOptions} value={range} onChange={setRange} testPrefix="risk-range" />
      </section>
      <SimBanner testId="risk-simulation-banner">All values on this page are simulated demonstration data. They are not actual AI predictions.</SimBanner>

      <section className="risk-top-grid">
        <article className="panel gauge-panel" data-testid="overall-risk-panel">
          <PanelHeader eyebrow={data.label.toUpperCase()} title="Overall road risk" />
          <Gauge score={data.overallScore} />
          <div className="gauge-meta"><StatusBadge value={data.overallLevel} testId="overall-risk-level" /><span data-testid="risk-range-label">{data.totalViolations.toLocaleString()} violations analysed</span></div>
          <Explain testId="overall-risk-explanation" title="Why">Violation-weighted average of five road scores. <b>{top.road}</b> ({top.risk}) pulls the network up; {critHigh} High/Critical incidents add severity weight.</Explain>
        </article>
        <article className="panel trend-panel" data-testid="risk-trend-panel">
          <PanelHeader eyebrow={data.trendLabel.toUpperCase()} title="Risk trend over time" />
          <div className="risk-chart tall">
            <ResponsiveContainer width="100%" height="100%" initialDimension={{ width: 640, height: 240 }}>
              <AreaChart data={data.trend} margin={{ top: 14, right: 14, left: -20, bottom: 0 }}>
                <defs><linearGradient id="riskFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#0284c7" stopOpacity=".35" /><stop offset="1" stopColor="#0284c7" stopOpacity="0" /></linearGradient></defs>
                <CartesianGrid stroke="rgba(148,163,184,.14)" vertical={false} /><XAxis dataKey="period" {...axis} /><YAxis domain={[0, 100]} {...axis} /><Tooltip {...tip} formatter={(v) => [`${v} / 100`, "Risk score"]} />
                <Area type="monotone" dataKey="score" stroke="#0284c7" strokeWidth={3} fill="url(#riskFill)" dot={{ r: 3 }} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
          <Explain testId="risk-trend-explanation">{range === "24h" ? "Risk peaks in the 18:00 block when merge volume and speeds are highest." : "Scores drift upward as the corridor volume grows; peaks follow weekday evening traffic."}</Explain>
        </article>
      </section>

      <section className="risk-grid-3">
        <article className="panel" data-testid="severity-distribution-panel">
          <PanelHeader eyebrow="SEVERITY MIX" title="Severity distribution" />
          <div className="risk-chart">
            <ResponsiveContainer width="100%" height="100%" initialDimension={{ width: 300, height: 230 }}>
              <PieChart><Pie data={data.severity} dataKey="value" nameKey="name" innerRadius={52} outerRadius={82} paddingAngle={3}>{data.severity.map((s) => <Cell key={s.name} fill={s.color} />)}</Pie><Tooltip {...tip} /><Legend iconType="circle" wrapperStyle={{ fontSize: 11 }} /></PieChart>
            </ResponsiveContainer>
          </div>
          <Explain testId="severity-explanation">{data.severity.find((s) => s.name === "Critical").value} Critical and {data.severity.find((s) => s.name === "High").value} High incidents need operator follow-up; Low items are logged only.</Explain>
        </article>
        <article className="panel" data-testid="road-risk-panel">
          <PanelHeader eyebrow="ROAD COMPARISON" title="Road-wise risk" />
          <div className="risk-chart">
            <ResponsiveContainer width="100%" height="100%" initialDimension={{ width: 300, height: 230 }}>
              <BarChart data={data.roads} layout="vertical" margin={{ left: 22, right: 16, top: 6 }}>
                <CartesianGrid stroke="rgba(148,163,184,.14)" horizontal={false} /><XAxis type="number" domain={[0, 100]} {...axis} /><YAxis type="category" dataKey="road" width={92} {...axis} />
                <Tooltip {...tip} formatter={(v) => [`${v} / 100`, "Risk score"]} />
                <Bar dataKey="risk" radius={[0, 4, 4, 0]}>{data.roads.map((r) => <Cell key={r.road} fill={riskColor(r.risk)} />)}</Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
          <Explain testId="road-risk-explanation"><b>{top.road}</b> scores highest because {top.reason.charAt(0).toLowerCase() + top.reason.slice(1)}</Explain>
        </article>
        <article className="panel" data-testid="violation-category-panel">
          <PanelHeader eyebrow="CATEGORY ANALYSIS" title="Violation categories" />
          <div className="risk-chart">
            <ResponsiveContainer width="100%" height="100%" initialDimension={{ width: 300, height: 230 }}>
              <BarChart data={data.categories} margin={{ top: 10, right: 8, left: -18, bottom: 0 }}>
                <CartesianGrid stroke="rgba(148,163,184,.14)" vertical={false} /><XAxis dataKey="name" {...axis} tick={{ fill: "#8fa3c2", fontSize: 9 }} interval={0} /><YAxis {...axis} />
                <Tooltip {...tip} formatter={(v) => [v, "Violations"]} /><Bar dataKey="value" fill="#0284c7" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <Explain testId="category-explanation">{[...data.categories].sort((a, b) => b.value - a.value)[0].name} is the most common category; sudden lateral movement is the strongest crash precursor.</Explain>
        </article>
      </section>

      <section className="panel" data-testid="vehicle-risk-panel">
        <PanelHeader eyebrow="VEHICLE CATEGORIES" title="Vehicle category risk" />
        <div className="vehicle-risk-grid">
          {data.vehicles.map((v) => (
            <div className="vehicle-risk-card" key={v.name} data-testid={`vehicle-risk-${v.name.toLowerCase()}`}>
              <img className="vehicle-photo" src={trafficImages.vehicles[vehicleType[v.name]]} alt={`${v.name} on the road`} loading="lazy" />
              <strong>{v.name}</strong>
              <span className="vr-score" style={{ color: riskColor(v.risk) }}>{v.risk}<small>/100</small></span>
              <small>{v.violations} violations</small>
              <div className="vr-bar"><i style={{ width: `${v.risk}%`, background: riskColor(v.risk) }} /></div>
            </div>
          ))}
        </div>
        <Explain testId="vehicle-risk-explanation"><b>{topVehicle.name}</b> carry the highest average risk ({topVehicle.risk}): low visibility and high injury severity raise the weight of each violation.</Explain>
      </section>

      <section className="panel" data-testid="high-risk-locations-panel">
        <PanelHeader eyebrow="HOTSPOTS" title="High-risk locations" />
        <div className="table-scroll">
          <table className="risk-table">
            <thead><tr><th>#</th>{columns.map(([k, l]) => <th key={k}><button onClick={() => toggle(k)} data-testid={`risk-sort-${k}`}>{l}<Icon k={k} /></button></th>)}<th>Why it is high risk</th></tr></thead>
            <tbody>{rows.map((r, i) => (
              <tr key={r.road} data-testid={`risk-location-${r.road.toLowerCase().replaceAll(" ", "-")}`}>
                <td className="mono">{i + 1}</td>
                <td><span className="risk-pill" style={{ background: riskColor(r.risk) }}>{r.risk}</span> <StatusBadge value={r.level} /></td>
                <td><strong>{r.road}</strong><br /><small className="mono">{r.camera}</small></td>
                <td className="mono">{r.violations}</td><td>{r.dominant}</td><td className="nowrap">{r.peak}</td><td className="why-cell">{r.reason}</td>
              </tr>))}</tbody>
          </table>
        </div>
      </section>
    </div>
  );
}

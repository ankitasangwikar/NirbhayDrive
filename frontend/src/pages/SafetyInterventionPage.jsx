import { useMemo, useState } from "react";
import { ArrowRight, Check, TrendingDown } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { computeScenario, interventionBaseline, interventionBoxes, trafficImages, interventionPresets, interventions, severityColors } from "@/data/mockTrafficData";
import { PanelHeader, StatusBadge } from "@/components/common/StatusBadge";
import { Explain, SimBanner } from "@/components/common/Phase2Kit";
import { TrafficScene } from "@/components/common/TrafficScene";

const tip = { contentStyle: { borderRadius: 6, border: "1px solid #e2e8f0", fontSize: 11 } };
const axis = { axisLine: false, tickLine: false, tick: { fill: "#8fa3c2", fontSize: 11 } };
const shortNames = { markings: "Lane markings", signage: "Road signage", warnings: "Driver warnings", enforcement: "Enforcement" };
const flaggedFor = (lc) => Math.round((lc / interventionBaseline.unsafeLaneChanges) * 6);

const ScenarioCard = ({ kind, score, lc, level, flagged, tone }) => (
  <article className={`panel scenario-card ${kind}`} data-testid={`${kind}-card`}>
    <div className="scenario-head"><span className="eyebrow">{kind === "before" ? "BEFORE INTERVENTION" : "AFTER INTERVENTION (ILLUSTRATIVE)"}</span><StatusBadge value={level} testId={`${kind}-level`} /></div>
    <div className="iso-frame"><TrafficScene image={trafficImages.highway} aspect="3 / 2" alt={`${kind} intervention traffic scene`} label={kind === "before" ? "SIMULATED · BASELINE" : "SIMULATED · ILLUSTRATIVE"} boxes={interventionBoxes.map((b, i) => ({ ...b, state: i < flagged ? "critical" : (tone === "safe" ? "safe" : "normal") }))} /></div>
    <div className="scenario-stats">
      <div><span>Risk score</span><strong data-testid={`${kind}-risk-score`} style={{ color: severityColors[level] }}>{score}<small>/100</small></strong></div>
      <div><span>Unsafe lane changes</span><strong data-testid={`${kind}-lane-changes`}>{lc}</strong></div>
    </div>
  </article>
);

export default function SafetyInterventionPage() {
  const [activeIds, setActiveIds] = useState(interventionPresets.at(-1).ids);
  const sc = useMemo(() => computeScenario(activeIds), [activeIds]);
  const presetId = interventionPresets.find((p) => p.ids.length === activeIds.length && p.ids.every((i) => activeIds.includes(i)))?.id;
  const toggle = (id) => setActiveIds((cur) => (cur.includes(id) ? cur.filter((i) => i !== id) : [...cur, id]));
  const base = interventionBaseline;
  const riskData = [{ name: "Before", value: base.riskScore, fill: "#dc2626" }, { name: "After", value: sc.riskScore, fill: severityColors[sc.level] }];
  const lcData = [{ name: "Before", value: base.unsafeLaneChanges, fill: "#dc2626" }, { name: "After", value: sc.unsafeLaneChanges, fill: sc.unsafeLaneChanges < base.unsafeLaneChanges ? "#10b981" : "#dc2626" }];
  const contribution = interventions.map((i) => ({ name: shortNames[i.id], value: activeIds.includes(i.id) ? i.riskDrop : 0, color: i.color }));

  return (
    <div className="page-stack page-enter">
      <section className="page-intro" data-testid="safety-intervention-introduction">
        <div><p className="eyebrow">COUNTERFACTUAL ANALYSIS · SIMULATED</p><h2>Safety intervention: before and after</h2><p>Hotspot: {base.location}. Choose a scenario to see the illustrative effect.</p></div>
      </section>
      <SimBanner testId="intervention-simulation-banner">Simulated scenario results only. They are not verified real-world outcomes or predictive AI results; effects are summed with a simplified additive model.</SimBanner>

      <section className="panel" data-testid="scenario-selector-panel">
        <PanelHeader eyebrow="SCENARIO SELECTOR" title="Intervention combinations" />
        <div className="preset-row" role="group">{interventionPresets.map((p) => <button key={p.id} className={p.id === presetId ? "active" : ""} aria-pressed={p.id === presetId} onClick={() => setActiveIds(p.ids)} data-testid={`scenario-${p.id}`}>{p.label}</button>)}</div>
        <div className="intervention-grid">
          {interventions.map((i) => {
            const on = activeIds.includes(i.id);
            return (
              <button key={i.id} className={`intervention-card ${on ? "on" : ""}`} aria-pressed={on} onClick={() => toggle(i.id)} style={{ "--ic": i.color }} data-testid={`intervention-${i.id}`}>
                <span className="ic-check">{on && <Check size={14} />}</span>
                <strong>{i.title}</strong><p>{i.summary}</p>
                <div className="ic-effects"><span>−{i.riskDrop} risk pts</span><span>−{i.laneChangeDrop} lane changes</span></div>
              </button>
            );
          })}
        </div>
      </section>

      <section className="before-after" data-testid="before-after-comparison">
        <ScenarioCard kind="before" score={base.riskScore} lc={base.unsafeLaneChanges} level="High" flagged={6} tone="cyan" />
        <div className="arrow-mid" aria-hidden="true"><ArrowRight size={26} /></div>
        <ScenarioCard kind="after" score={sc.riskScore} lc={sc.unsafeLaneChanges} level={sc.level} flagged={flaggedFor(sc.unsafeLaneChanges)} tone={activeIds.length ? "safe" : "cyan"} />
      </section>

      <section className="improve-grid" data-testid="improvement-summary">
        <div className="improve-card"><TrendingDown size={20} /><span>Risk score reduction</span><strong data-testid="risk-reduction-points">{base.riskScore === sc.riskScore ? "" : "−"}{base.riskScore - sc.riskScore} pts</strong></div>
        <div className="improve-card"><TrendingDown size={20} /><span>Risk improvement</span><strong data-testid="risk-improvement-percent">{sc.riskImprovement}%</strong></div>
        <div className="improve-card"><TrendingDown size={20} /><span>Unsafe lane changes avoided</span><strong data-testid="lane-change-reduction">{base.unsafeLaneChanges === sc.unsafeLaneChanges ? "" : "−"}{base.unsafeLaneChanges - sc.unsafeLaneChanges}</strong></div>
        <div className="improve-card"><TrendingDown size={20} /><span>Lane-change improvement</span><strong data-testid="lane-change-improvement-percent">{sc.laneChangeImprovement}%</strong></div>
      </section>

      <section className="risk-grid-3">
        <article className="panel" data-testid="risk-score-chart-panel"><PanelHeader eyebrow="RISK SCORE" title="Before vs after" />
          <div className="risk-chart"><ResponsiveContainer width="100%" height="100%" initialDimension={{ width: 300, height: 230 }}><BarChart data={riskData} margin={{ top: 14, right: 10, left: -18 }}><CartesianGrid stroke="rgba(148,163,184,.14)" vertical={false} /><XAxis dataKey="name" {...axis} /><YAxis domain={[0, 100]} {...axis} /><Tooltip {...tip} formatter={(v) => [`${v} / 100`, "Risk score"]} /><Bar dataKey="value" radius={[5, 5, 0, 0]} maxBarSize={64}>{riskData.map((d) => <Cell key={d.name} fill={d.fill} />)}</Bar></BarChart></ResponsiveContainer></div></article>
        <article className="panel" data-testid="lane-change-chart-panel"><PanelHeader eyebrow="UNSAFE LANE CHANGES" title="Before vs after" />
          <div className="risk-chart"><ResponsiveContainer width="100%" height="100%" initialDimension={{ width: 300, height: 230 }}><BarChart data={lcData} margin={{ top: 14, right: 10, left: -18 }}><CartesianGrid stroke="rgba(148,163,184,.14)" vertical={false} /><XAxis dataKey="name" {...axis} /><YAxis {...axis} /><Tooltip {...tip} formatter={(v) => [v, "Unsafe lane changes"]} /><Bar dataKey="value" radius={[5, 5, 0, 0]} maxBarSize={64}>{lcData.map((d) => <Cell key={d.name} fill={d.fill} />)}</Bar></BarChart></ResponsiveContainer></div></article>
        <article className="panel" data-testid="contribution-chart-panel"><PanelHeader eyebrow="CONTRIBUTION" title="Risk points removed" />
          <div className="risk-chart"><ResponsiveContainer width="100%" height="100%" initialDimension={{ width: 300, height: 230 }}><BarChart data={contribution} layout="vertical" margin={{ left: 18, right: 14, top: 6 }}><CartesianGrid stroke="rgba(148,163,184,.14)" horizontal={false} /><XAxis type="number" domain={[0, 12]} {...axis} /><YAxis type="category" dataKey="name" width={100} {...axis} /><Tooltip {...tip} formatter={(v) => [`${v} pts`, "Risk reduction"]} /><Bar dataKey="value" radius={[0, 5, 5, 0]}>{contribution.map((d) => <Cell key={d.name} fill={d.color} />)}</Bar></BarChart></ResponsiveContainer></div></article>
      </section>

      <section className="panel" data-testid="intervention-reasons-panel">
        <PanelHeader eyebrow="EXPLAINABLE REASONS" title="Why the illustrative change occurs" />
        {sc.active.length === 0 ? <p className="empty-note" data-testid="no-intervention-note">No intervention selected. The hotspot stays at the baseline of {base.riskScore}/100 with {base.unsafeLaneChanges} unsafe lane changes.</p> : (
          <div className="reason-list">{sc.active.map((i) => (
            <div className="reason-card" key={i.id} style={{ "--ic": i.color }} data-testid={`reason-${i.id}`}><strong>{i.title}</strong><span className="mono">−{i.riskDrop} risk · −{i.laneChangeDrop} lane changes</span><ul>{i.reasons.map((r) => <li key={r}>{r}</li>)}</ul></div>
          ))}</div>)}
        <Explain title="Method" testId="scenario-method-note">Scores use the hotspot baseline ({base.riskScore}/100, {base.unsafeLaneChanges} unsafe lane changes). Each intervention subtracts a fixed illustrative amount. Real effects would need field trials.</Explain>
      </section>
    </div>
  );
}

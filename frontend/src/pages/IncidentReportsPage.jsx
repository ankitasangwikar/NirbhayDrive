import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { ArrowDown, ArrowUp, ArrowUpDown, Download, FileText, Printer, Search, SlidersHorizontal } from "lucide-react";
import { INCIDENT_TYPE_LABELS, NOT_RECORDED, getIncidentDetail, listIncidents } from "@/services/trafficService";
import { useApi } from "@/hooks/useApi";
import { DataState } from "@/components/common/DataState";
import { StatusBadge } from "@/components/common/StatusBadge";
import { Modal, SimBanner } from "@/components/common/Phase2Kit";
import { EvidenceFrame } from "@/components/common/TrafficScene";

const typeOpts = ["All Types", ...Object.values(INCIDENT_TYPE_LABELS)];
const catOpts = ["All Categories", NOT_RECORDED];
const sevOpts = ["All Severities", "Critical", "High", "Medium", "Low", "Unassessed"];
const statOpts = ["All Statuses", "Flagged", "Under Review", "Resolved", "Dismissed"];
const columns = [["id", "Incident ID"], ["vehicleId", "Vehicle ID"], ["category", "Category"], ["type", "Violation"], ["location", "Location"], ["timestamp", "Timestamp"], ["severity", "Severity"], ["status", "Status"]];
const sevRank = { Critical: 4, High: 3, Medium: 2, Low: 1, Unassessed: 0 };

const csvCell = (v) => `"${String(v).replaceAll('"', '""')}"`;
const exportCsv = (rows) => {
  const head = ["Incident ID", "Vehicle ID", "Vehicle Category", "Violation Type", "Location", "Timestamp", "Severity", "Status", "Risk Score", "Speed (km/h)", "Lane Movement", "Risk Explanation"];
  const body = rows.map((r) => [r.id, r.vehicleId, r.category, r.type, r.location, r.timestamp, r.severity, r.status, r.riskScore ?? "", r.speed, r.lane, r.riskExplanation || ""]);
  const csv = [head, ...body].map((line) => line.map(csvCell).join(",")).join("\n");
  const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
  const a = document.createElement("a");
  a.href = url; a.download = `nirbhay-drive-incidents-${rows.length}.csv`; document.body.appendChild(a); a.click(); a.remove();
  URL.revokeObjectURL(url);
};

export default function IncidentReportsPage() {
  const [params, setParams] = useSearchParams();
  const { data, loading, error, reload } = useApi(() => listIncidents({ limit: 200 }), []);
  const incidentReports = useMemo(() => data?.items || [], [data]);
  const incidentId = params.get("incident");
  const detail = useApi(() => (incidentId ? getIncidentDetail(incidentId) : Promise.resolve(null)), [incidentId]);
  const [search, setSearch] = useState(""); const [type, setType] = useState(typeOpts[0]); const [category, setCategory] = useState(catOpts[0]);
  const [severity, setSeverity] = useState(sevOpts[0]); const [status, setStatus] = useState(statOpts[0]);
  const [sort, setSort] = useState({ key: "timestamp", direction: "desc" });
  const [notice, setNotice] = useState("");
  const selected = detail.data?.incident;
  const assessment = detail.data?.assessment;
  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return incidentReports.filter((r) =>
      (!q || r.id.toLowerCase().includes(q) || r.vehicleId.toLowerCase().includes(q) || r.location.toLowerCase().includes(q)) &&
      (type === typeOpts[0] || r.type === type) && (category === catOpts[0] || r.category === category) &&
      (severity === sevOpts[0] || r.severity === severity) && (status === statOpts[0] || r.status === status),
    ).sort((a, b) => {
      const av = sort.key === "severity" ? sevRank[a.severity] : a[sort.key], bv = sort.key === "severity" ? sevRank[b.severity] : b[sort.key];
      return (typeof av === "number" ? av - bv : String(av).localeCompare(String(bv))) * (sort.direction === "asc" ? 1 : -1);
    });
  }, [incidentReports, search, type, category, severity, status, sort]);
  useEffect(() => { if (!notice) return undefined; const t = setTimeout(() => setNotice(""), 4000); return () => clearTimeout(t); }, [notice]);
  const toggle = (key) => setSort((c) => ({ key, direction: c.key === key && c.direction === "asc" ? "desc" : "asc" }));
  const SortIcon = ({ k }) => (sort.key !== k ? <ArrowUpDown size={13} /> : sort.direction === "asc" ? <ArrowUp size={13} /> : <ArrowDown size={13} />);
  const dirty = search || type !== typeOpts[0] || category !== catOpts[0] || severity !== sevOpts[0] || status !== statOpts[0];
  const clear = () => { setSearch(""); setType(typeOpts[0]); setCategory(catOpts[0]); setSeverity(sevOpts[0]); setStatus(statOpts[0]); };
  const doExport = () => { exportCsv(filtered); setNotice(`Exported ${filtered.length} incident${filtered.length === 1 ? "" : "s"} to CSV.`); };

  return (
    <div className="page-stack page-enter">
      <section className="page-intro" data-testid="incident-reports-introduction">
        <div><p className="eyebrow">INVESTIGATION</p><h2>Incident reports</h2><p>Review evidence placeholders and risk explanations; print or export reports.</p></div>
        <div className="intro-actions">
          <div className="result-count" data-testid="report-result-count"><strong>{filtered.length}</strong><span>of {data?.total ?? 0} reports</span></div>
          <button className="primary-action btn-reset" onClick={doExport} disabled={!filtered.length} data-testid="export-csv-button"><Download size={16} /> Export CSV</button>
        </div>
      </section>
      <SimBanner testId="reports-simulation-banner">Incident data comes from the backend. Evidence frames are SIMULATED placeholders; no real camera footage is attached.</SimBanner>
      {notice && <div className="toast-note" role="status" data-testid="export-notice">{notice}</div>}

      <section className="filter-bar wrap" data-testid="report-filters">
        <label className="search-control"><Search size={18} /><input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search incident, vehicle or location" data-testid="report-search-input" /></label>
        <div className="filter-label"><SlidersHorizontal size={16} /> Filters</div>
        <select value={type} onChange={(e) => setType(e.target.value)} data-testid="report-type-filter">{typeOpts.map((o) => <option key={o}>{o}</option>)}</select>
        <select value={category} onChange={(e) => setCategory(e.target.value)} data-testid="report-category-filter">{catOpts.map((o) => <option key={o}>{o}</option>)}</select>
        <select value={severity} onChange={(e) => setSeverity(e.target.value)} data-testid="report-severity-filter">{sevOpts.map((o) => <option key={o}>{o}</option>)}</select>
        <select value={status} onChange={(e) => setStatus(e.target.value)} data-testid="report-status-filter">{statOpts.map((o) => <option key={o}>{o}</option>)}</select>
        {dirty && <button className="clear-filters" onClick={clear} data-testid="clear-report-filters">Clear</button>}
      </section>

      <section className="panel violation-table-panel" data-testid="incident-report-table">
        <DataState loading={loading} error={error} onRetry={reload} empty={incidentReports.length === 0} emptyTitle="No incidents recorded yet" emptyText="Reports appear here once incidents are created in the backend." testId="reports">
        <div className="table-scroll"><table><thead><tr>{columns.map(([k, l]) => <th key={k}><button onClick={() => toggle(k)} data-testid={`report-sort-${k.toLowerCase()}`}>{l}<SortIcon k={k} /></button></th>)}<th>Report</th></tr></thead>
          <tbody>{filtered.map((r) => (
            <tr key={r.id} data-testid={`report-row-${r.id}`}>
              <td className="mono strong">{r.id}</td><td className="mono">{r.vehicleId}</td><td>{r.category}</td><td>{r.type}</td><td>{r.location}</td><td className="nowrap">{r.timestamp}</td>
              <td><StatusBadge value={r.severity} testId={`report-severity-${r.id}`} /></td><td><StatusBadge value={r.status} testId={`report-status-${r.id}`} /></td>
              <td><button className="inspect-button" onClick={() => setParams({ incident: r.id })} aria-label={`Open report ${r.id}`} data-testid={`report-open-${r.id}`}><FileText size={16} /></button></td>
            </tr>))}</tbody></table></div>
        {filtered.length === 0 && <div className="empty-state" data-testid="no-reports-message"><Search size={28} /><strong>No matching reports</strong><p>Adjust the search or filters.</p></div>}
        </DataState>
      </section>

      {incidentId && (
        <Modal wide title={`Incident report ${incidentId}`} eyebrow="INCIDENT INVESTIGATION REPORT" onClose={() => setParams({})} testId="incident-report-modal" closeTestId="close-report-modal">
          <DataState loading={detail.loading} error={detail.error} onRetry={detail.reload} testId="report-detail">
          {selected && <>
          <div className="print-report" data-testid="printable-report">
            <div className="print-head"><div><strong>NIRBHAY DRIVE · Incident Report</strong><small>EVIDENCE FRAMES SIMULATED · NOT AN OFFICIAL RECORD</small></div><div className="print-badges"><StatusBadge value={selected.severity} testId="report-modal-severity" /><StatusBadge value={selected.status} testId="report-modal-status" /></div></div>
            <div className="report-hero"><div><span>Risk score</span><strong data-testid="report-risk-score">{selected.riskLabel}</strong></div><StatusBadge value={selected.severity} /></div>
            <div className="incident-grid">{[["Incident ID", selected.id], ["Vehicle ID", selected.vehicleId], ["Vehicle category", selected.category], ["Violation type", selected.type], ["Location", selected.location], ["Timestamp", selected.timestamp], ["Severity", selected.severity], ["Incident status", selected.status], ["Recorded speed", selected.speed], ["Lane movement", selected.lane], ["Coordinates", selected.coordinates], ["Evidence frame", selected.evidence.frameId]].map(([l, v]) => <div key={l} data-testid={`report-field-${l.toLowerCase().replaceAll(" ", "-")}`}><span>{l}</span><strong>{v}</strong></div>)}</div>
            <div className="evidence-wrap" data-testid="report-evidence-placeholder"><EvidenceFrame image={selected.evidence.image} frameId={selected.evidence.frameId} /></div>
            <div className="risk-explain-block" data-testid="report-risk-explanation"><h3>Risk explanation</h3>{assessment ? <><p>{assessment.explanation}</p><ul>{[...assessment.factors, ...assessment.recommendations.map((r) => `Recommendation: ${r}`)].map((f) => <li key={f}>{f}</li>)}</ul></> : <p data-testid="report-no-assessment">No risk assessment has been recorded for this incident yet.</p>}</div>
          </div>
          <div className="modal-footer no-print">
            <button className="primary-action btn-reset" onClick={() => window.print()} data-testid="print-report-button"><Printer size={16} /> Print report</button>
            <button className="ghost-action" onClick={() => exportCsv([{ ...selected, riskExplanation: assessment?.explanation }])} data-testid="export-single-csv-button"><Download size={15} /> Export this incident</button>
          </div>
          </>}
          </DataState>
        </Modal>
      )}
    </div>
  );
}

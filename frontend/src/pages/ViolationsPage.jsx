import { useEffect, useMemo, useState } from "react";
import { createPortal } from "react-dom";
import { ArrowDown, ArrowUp, ArrowUpDown, Eye, Search, SlidersHorizontal, X } from "lucide-react";
import { EvidenceFrame } from "@/components/common/TrafficScene";
import { INCIDENT_TYPE_LABELS, listIncidents } from "@/services/trafficService";
import { useApi } from "@/hooks/useApi";
import { DataState } from "@/components/common/DataState";
import { StatusBadge } from "@/components/common/StatusBadge";

const types = ["All Types", ...Object.values(INCIDENT_TYPE_LABELS)];
const severities = ["All Severities", "Critical", "High", "Medium", "Low", "Unassessed"];
const statuses = ["All Statuses", "Under Review", "Flagged", "Resolved", "Dismissed"];
const columns = [
  ["id", "Incident ID"], ["vehicleId", "Vehicle ID"], ["category", "Category"], ["location", "Location"],
  ["timestamp", "Timestamp"], ["type", "Violation type"], ["severity", "Severity"], ["status", "Status"],
];

export default function ViolationsPage() {
  const { data, loading, error, reload } = useApi(() => listIncidents({ limit: 200 }), []);
  const violations = useMemo(() => data?.items || [], [data]);
  const [search, setSearch] = useState(""); const [type, setType] = useState("All Types");
  const [severity, setSeverity] = useState("All Severities"); const [status, setStatus] = useState("All Statuses");
  const [sort, setSort] = useState({ key: "timestamp", direction: "desc" }); const [selected, setSelected] = useState(null);
  const filtered = useMemo(() => violations.filter((item) => {
    const query = search.trim().toLowerCase();
    return (!query || item.id.toLowerCase().includes(query) || item.vehicleId.toLowerCase().includes(query)) &&
      (type === "All Types" || item.type === type) && (severity === "All Severities" || item.severity === severity) &&
      (status === "All Statuses" || item.status === status);
  }).sort((a, b) => String(a[sort.key]).localeCompare(String(b[sort.key])) * (sort.direction === "asc" ? 1 : -1)), [violations, search, type, severity, status, sort]);
  const toggleSort = (key) => setSort((current) => ({ key, direction: current.key === key && current.direction === "asc" ? "desc" : "asc" }));
  const SortIcon = ({ column }) => sort.key !== column ? <ArrowUpDown size={13} /> : sort.direction === "asc" ? <ArrowUp size={13} /> : <ArrowDown size={13} />;
  useEffect(() => {
    if (!selected) return undefined;
    const closeOnEscape = (event) => { if (event.key === "Escape") setSelected(null); };
    document.addEventListener("keydown", closeOnEscape);
    document.body.style.overflow = "hidden";
    return () => { document.removeEventListener("keydown", closeOnEscape); document.body.style.overflow = ""; };
  }, [selected]);

  return (
    <div className="page-stack page-enter">
      <section className="page-intro" data-testid="violations-introduction"><div><p className="eyebrow">INCIDENT INTELLIGENCE</p><h2>Violation history</h2><p>Search, filter, sort, and inspect recorded road safety incidents.</p></div><div className="result-count" data-testid="violation-result-count"><strong>{filtered.length}</strong><span>of {data?.total ?? 0} records</span></div></section>
      <section className="filter-bar" data-testid="violation-filters">
        <label className="search-control"><Search size={18} /><input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search Vehicle ID or Incident ID" data-testid="violation-search-input" /></label>
        <div className="filter-label"><SlidersHorizontal size={16} /> Filters</div>
        <select value={type} onChange={(e) => setType(e.target.value)} data-testid="violation-type-filter">{types.map((item) => <option key={item}>{item}</option>)}</select>
        <select value={severity} onChange={(e) => setSeverity(e.target.value)} data-testid="violation-severity-filter">{severities.map((item) => <option key={item}>{item}</option>)}</select>
        <select value={status} onChange={(e) => setStatus(e.target.value)} data-testid="violation-status-filter">{statuses.map((item) => <option key={item}>{item}</option>)}</select>
        {(search || type !== "All Types" || severity !== "All Severities" || status !== "All Statuses") && <button className="clear-filters" onClick={() => { setSearch(""); setType("All Types"); setSeverity("All Severities"); setStatus("All Statuses"); }} data-testid="clear-violation-filters">Clear</button>}
      </section>
      <section className="panel violation-table-panel" data-testid="violation-history-table"><DataState loading={loading} error={error} onRetry={reload} empty={violations.length === 0} emptyTitle="No incidents recorded yet" emptyText="Incidents appear here once they are created in the backend." testId="violations"><div className="table-scroll"><table><thead><tr>{columns.map(([key, label]) => <th key={key}><button onClick={() => toggleSort(key)} data-testid={`sort-${key.toLowerCase()}`}>{label}<SortIcon column={key} /></button></th>)}<th>Action</th></tr></thead><tbody>{filtered.map((item) => <tr key={item.id} data-testid={`violation-row-${item.id}`}><td className="mono strong">{item.id}</td><td className="mono">{item.vehicleId}</td><td>{item.category}</td><td>{item.location}</td><td className="nowrap">{item.timestamp}</td><td>{item.type}</td><td><StatusBadge value={item.severity} testId={`severity-${item.id}`} /></td><td><StatusBadge value={item.status} testId={`status-${item.id}`} /></td><td><button className="inspect-button" onClick={() => setSelected(item)} aria-label={`Inspect ${item.id}`} data-testid={`inspect-${item.id}`}><Eye size={17} /></button></td></tr>)}</tbody></table></div>{filtered.length === 0 && <div className="empty-state" data-testid="no-violations-message"><Search size={28} /><strong>No matching incidents</strong><p>Adjust the search or filters to see more records.</p></div>}</DataState></section>
      {selected && createPortal(<div className="modal-backdrop" role="presentation" data-testid="incident-modal-backdrop" onMouseDown={(e) => { if (e.target === e.currentTarget) setSelected(null); }}><section className="incident-modal" role="dialog" aria-modal="true" aria-labelledby="incident-title" data-testid="incident-details-modal"><header><div><p className="eyebrow">INCIDENT INTELLIGENCE REPORT</p><h2 id="incident-title" data-testid="incident-modal-title">{selected.id}</h2></div><button onClick={() => setSelected(null)} aria-label="Close incident details" autoFocus data-testid="close-incident-modal"><X size={21} /></button></header><div className="modal-alert"><span>Risk assessment</span><strong>{selected.riskLabel}</strong><StatusBadge value={selected.severity} testId="modal-incident-severity" /></div><div className="incident-grid">{[["Vehicle ID", selected.vehicleId], ["Category", selected.category], ["Violation", selected.type], ["Status", selected.status], ["Timestamp", selected.timestamp], ["Location", selected.location], ["Lane movement", selected.lane], ["Recorded speed", selected.speed], ["Coordinates", selected.coordinates]].map(([label, value]) => <div key={label} data-testid={`incident-field-${label.toLowerCase().replaceAll(" ", "-")}`}><span>{label}</span><strong>{value}</strong></div>)}</div><div className="evidence-wrap" data-testid="simulated-evidence-notice"><EvidenceFrame image={selected.evidence.image} frameId={selected.evidence.frameId} /></div></section></div>, document.body)}
    </div>
  );
}
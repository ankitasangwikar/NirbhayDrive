import { useMemo, useState } from "react";
import { BellRing, CheckCheck, Eye, EyeOff, Link2, RotateCcw, Search, ShieldCheck, SlidersHorizontal, X } from "lucide-react";
import { Link } from "react-router-dom";
import { alertActions, useAlerts, useAlertsStatus } from "@/data/alertStore";
import { DataState } from "@/components/common/DataState";
import { StatusBadge } from "@/components/common/StatusBadge";
import { Modal, SimBanner } from "@/components/common/Phase2Kit";

const severities = ["All Severities", "Critical", "High", "Medium", "Low"];
const readStates = ["All", "Unread", "Read"];

export default function SafetyAlertsPage() {
  const alerts = useAlerts();
  const alertStatus = useAlertsStatus();
  const [search, setSearch] = useState("");
  const [severity, setSeverity] = useState("All Severities");
  const [readState, setReadState] = useState("All");
  const [selectedId, setSelectedId] = useState(null);
  const selected = alerts.find((a) => a.id === selectedId);
  const visible = alerts.filter((a) => !a.dismissed);
  const unread = visible.filter((a) => !a.read).length;
  const dismissedCount = alerts.length - visible.length;
  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return visible.filter((a) =>
      (!q || [a.id, a.title, a.location, a.incidentId, a.description].some((t) => t.toLowerCase().includes(q))) &&
      (severity === "All Severities" || a.severity === severity) &&
      (readState === "All" || (readState === "Unread" ? !a.read : a.read)),
    );
  }, [visible, search, severity, readState]);
  const counts = ["Critical", "High", "Medium", "Low"].map((s) => [s, visible.filter((a) => a.severity === s && !a.read).length]);
  const open = (a) => { setSelectedId(a.id); alertActions.markRead(a.id); };

  return (
    <div className="page-stack page-enter">
      <section className="page-intro" data-testid="safety-alerts-introduction">
        <div><p className="eyebrow">ALERT MANAGEMENT</p><h2>Safety alerts</h2><p>Triage, acknowledge, and dismiss alerts raised from risk assessments.</p></div>
        <div className="intro-actions">
          {dismissedCount > 0 && <button className="ghost-action" onClick={alertActions.restoreDismissed} data-testid="restore-dismissed-button"><RotateCcw size={15} /> Restore {dismissedCount} dismissed</button>}
          <button className="primary-action btn-reset" onClick={alertActions.markAllRead} disabled={unread === 0} data-testid="mark-all-read-button"><CheckCheck size={16} /> Mark all read</button>
        </div>
      </section>
      <SimBanner testId="alerts-simulation-banner">Alerts come from the backend risk engine. Mark read acknowledges and Dismiss resolves the alert; both are saved. Restore only re-shows dismissed alerts in this browser.</SimBanner>

      {alertStatus.actionError && <div className="toast-note" role="alert" data-testid="alert-action-error">{alertStatus.actionError}</div>}

      <section className="alert-summary" data-testid="alert-summary">
        <div className="alert-total"><BellRing size={20} /><div><strong data-testid="unread-alert-count">{unread}</strong><span>unread of {visible.length}</span></div></div>
        {counts.map(([s, n]) => <div key={s} className={`alert-sev sev-${s.toLowerCase()}`} data-testid={`unread-${s.toLowerCase()}-count`}><strong>{n}</strong><span>{s} unread</span></div>)}
      </section>

      <section className="filter-bar" data-testid="alert-filters">
        <label className="search-control"><Search size={18} /><input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search alert ID, title, location or incident" data-testid="alert-search-input" /></label>
        <div className="filter-label"><SlidersHorizontal size={16} /> Filters</div>
        <select value={severity} onChange={(e) => setSeverity(e.target.value)} data-testid="alert-severity-filter">{severities.map((s) => <option key={s}>{s}</option>)}</select>
        <select value={readState} onChange={(e) => setReadState(e.target.value)} data-testid="alert-read-filter">{readStates.map((s) => <option key={s} value={s}>{s === "All" ? "All read states" : s}</option>)}</select>
        {(search || severity !== "All Severities" || readState !== "All") && <button className="clear-filters" onClick={() => { setSearch(""); setSeverity("All Severities"); setReadState("All"); }} data-testid="clear-alert-filters">Clear</button>}
      </section>

      <section className="alert-list" data-testid="alert-list">
        <DataState loading={!alertStatus.loaded && !alertStatus.error} error={alertStatus.loaded ? null : alertStatus.error} onRetry={alertActions.reload} empty={alertStatus.loaded && alerts.length === 0} emptyTitle="No alerts yet" emptyText="Alerts appear when a risk assessment crosses the alert threshold." testId="alerts">
        {filtered.map((a) => (
          <article key={a.id} className={`alert-card sev-${a.severity.toLowerCase()} ${a.read ? "is-read" : "is-unread"}`} data-testid={`alert-card-${a.id}`}>
            <div className="alert-card-main">
              <div className="alert-card-top"><span className="mono strong">{a.id}</span><StatusBadge value={a.severity} testId={`alert-severity-${a.id}`} /><span className={`read-chip ${a.read ? "" : "unread"}`} data-testid={`alert-read-state-${a.id}`}>{a.read ? "Read" : "Unread"}</span></div>
              <h3>{a.title}</h3>
              <p>{a.description}</p>
              <div className="alert-card-meta"><span>{a.location}</span><span className="mono">{a.timestamp}</span><span className="mono"><Link2 size={12} /> {a.incidentId}</span></div>
            </div>
            <div className="alert-card-actions">
              <button onClick={() => open(a)} data-testid={`alert-details-${a.id}`}><Eye size={15} /> Details</button>
              <button onClick={() => alertActions.markRead(a.id)} disabled={a.read} data-testid={`alert-mark-read-${a.id}`}><ShieldCheck size={15} /> Mark read</button>
              <button className="danger" onClick={() => alertActions.dismiss(a.id)} data-testid={`alert-dismiss-${a.id}`}><X size={15} /> Dismiss</button>
            </div>
          </article>
        ))}
        {filtered.length === 0 && <div className="empty-state panel" data-testid="no-alerts-message"><EyeOff size={28} /><strong>No alerts match</strong><p>Adjust filters, or restore dismissed alerts.</p></div>}
        </DataState>
      </section>

      {selected && (
        <Modal title={selected.title} eyebrow={`ALERT ${selected.id}`} onClose={() => setSelectedId(null)} testId="alert-details-modal" closeTestId="close-alert-modal">
          <div className={`modal-alert sev-banner-${selected.severity.toLowerCase()}`}><span>Severity</span><strong>{selected.severity}</strong><span className={`read-chip ${selected.read ? "" : "unread"}`} data-testid="modal-alert-read">{selected.read ? "Read" : "Unread"}</span></div>
          <p className="modal-desc" data-testid="alert-modal-description">{selected.description}</p>
          <p className="modal-desc" data-testid="alert-modal-recommended">Recommended action: {selected.recommended}</p>
          <div className="incident-grid">{[["Alert ID", selected.id], ["Location", selected.location], ["Timestamp", selected.timestamp], ["Related incident", selected.incidentId], ["Status", selected.status], ["Source", selected.source]].map(([l, v]) => <div key={l}><span>{l}</span><strong>{v}</strong></div>)}</div>
          <div className="modal-footer">
            <Link to={`/incident-reports?incident=${selected.incidentId}`} className="primary-action" data-testid="alert-open-incident-link" onClick={() => setSelectedId(null)}>Open {selected.incidentId}</Link>
            <button className="ghost-action" onClick={() => { alertActions.dismiss(selected.id); setSelectedId(null); }} data-testid="alert-modal-dismiss">Dismiss alert</button>
          </div>
        </Modal>
      )}
    </div>
  );
}

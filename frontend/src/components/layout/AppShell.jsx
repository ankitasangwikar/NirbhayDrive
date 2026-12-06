import { useCallback, useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import { useAlerts } from "@/data/alertStore";
import { useLiveEvents } from "@/hooks/useLiveEvents";
import { errorMessage } from "@/services/api";
import { getHealth } from "@/services/trafficService";
import { SimBanner } from "@/components/common/Phase2Kit";
import { AlertTriangle, BarChart3, Bell, ChevronLeft, FileText, LayoutDashboard, Menu, Radar, ShieldAlert, Siren, Video, X } from "lucide-react";

const navigation = [
  { label: "Overview", path: "/", icon: LayoutDashboard },
  { label: "Live Monitoring", path: "/live-monitoring", icon: Video },
  { label: "Violations", path: "/violations", icon: AlertTriangle },
  { label: "Risk Analytics", path: "/risk-analytics", icon: BarChart3 },
  { label: "Safety Alerts", path: "/safety-alerts", icon: ShieldAlert },
  { label: "Incident Reports", path: "/incident-reports", icon: FileText },
  { label: "Safety Intervention", path: "/safety-intervention", icon: Siren },
];

export default function AppShell() {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const location = useLocation();
  const unreadCount = useAlerts().filter((a) => !a.read && !a.dismissed).length;
  const { status: streamStatus } = useLiveEvents();
  const [health, setHealth] = useState({ loading: true, error: null, data: null });
  const checkHealth = useCallback(() => getHealth()
    .then((data) => setHealth({ loading: false, error: null, data }))
    .catch((err) => setHealth({ loading: false, error: errorMessage(err), data: null })), []);
  useEffect(() => { if (streamStatus !== "connecting") checkHealth(); }, [streamStatus, checkHealth]);
  useEffect(() => {
    const timer = setInterval(checkHealth, streamStatus === "offline" ? 3000 : health.error ? 10000 : 30000);
    return () => clearInterval(timer);
  }, [health.error, streamStatus, checkHealth]);
  const backendProblem = health.error || (health.data && health.data.database !== "connected" ? "The backend database is disconnected." : null);
  const current = navigation.find((item) => item.path === location.pathname)?.label || "Command Centre";

  return (
    <div className={`app-shell ${collapsed ? "sidebar-collapsed" : ""}`}>
      {mobileOpen && <button className="mobile-scrim" aria-label="Close navigation" data-testid="mobile-nav-scrim" onClick={() => setMobileOpen(false)} />}
      <aside className={`sidebar ${mobileOpen ? "mobile-open" : ""}`} data-testid="main-sidebar">
        <div className="brand" data-testid="nirbhay-drive-brand">
          <span className="brand-mark"><Radar size={25} /></span>
          <div className="brand-copy"><strong>NIRBHAY DRIVE</strong><small>TRAFFIC COMMAND</small></div>
          <button className="mobile-close" onClick={() => setMobileOpen(false)} aria-label="Close navigation" data-testid="mobile-nav-close"><X size={19} /></button>
        </div>
        <nav className="sidebar-nav" data-testid="primary-navigation">
          <p className="nav-label">OPERATIONS</p>
          {navigation.map(({ label, path, icon: Icon }) => (
            <NavLink key={path} to={path} end={path === "/"} onClick={() => setMobileOpen(false)} data-testid={`nav-${label.toLowerCase().replaceAll(" ", "-")}`} className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}>
              <Icon size={19} /><span>{label}</span>
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-footer" data-testid="system-status">
          <span className={`status-dot${backendProblem ? " offline" : ""}`} data-testid="system-status-dot" />
          <div><strong>{health.loading ? "Checking backend" : health.error ? "Backend offline" : backendProblem ? "Backend degraded" : "Backend online"}</strong><small>Partly simulated</small></div>
        </div>
        <button className="collapse-button" onClick={() => setCollapsed(!collapsed)} aria-label="Toggle sidebar" data-testid="sidebar-toggle"><ChevronLeft size={18} /></button>
      </aside>
      <div className="workspace">
        <header className="topbar" data-testid="top-navigation">
          <div className="topbar-title">
            <button className="mobile-menu" onClick={() => setMobileOpen(true)} aria-label="Open navigation" data-testid="mobile-nav-open"><Menu size={21} /></button>
            <div><p data-testid="page-breadcrumb">COMMAND CENTRE / PHASE 2</p><h1 data-testid="page-title">{current}</h1></div>
          </div>
          <div className="topbar-actions">
            <span className="simulation-pill" data-testid="simulation-environment-status"><i /> PARTLY SIMULATED</span>
            <Link to="/safety-alerts" className="icon-button" aria-label="Open safety alerts" data-testid="notifications-button"><Bell size={19} />{unreadCount > 0 && <span data-testid="notification-count">{unreadCount}</span>}</Link>
            <div className="operator" data-testid="operator-profile"><span>SR</span><div><strong>Commander S. Rathore</strong><small>Sector 04 Operator</small></div></div>
          </div>
        </header>
        <main className="main-content" data-testid="page-content">{backendProblem && <SimBanner testId="backend-status-banner">{backendProblem} Live data may be unavailable.</SimBanner>}<Outlet /></main>
      </div>
    </div>
  );
}
import "@/App.css";
import "@/phase2.css";
import "@/theme.css";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import AppShell from "@/components/layout/AppShell";
import OverviewPage from "@/pages/OverviewPage";
import LiveMonitoringPage from "@/pages/LiveMonitoringPage";
import ViolationsPage from "@/pages/ViolationsPage";
import PlaceholderPage from "@/pages/PlaceholderPage";
import RiskAnalyticsPage from "@/pages/RiskAnalyticsPage";
import SafetyAlertsPage from "@/pages/SafetyAlertsPage";
import IncidentReportsPage from "@/pages/IncidentReportsPage";
import SafetyInterventionPage from "@/pages/SafetyInterventionPage";


function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppShell />}>
          <Route path="/" element={<OverviewPage />} />
          <Route path="/live-monitoring" element={<LiveMonitoringPage />} />
          <Route path="/violations" element={<ViolationsPage />} />
          <Route path="/risk-analytics" element={<RiskAnalyticsPage />} />
          <Route path="/safety-alerts" element={<SafetyAlertsPage />} />
          <Route path="/incident-reports" element={<IncidentReportsPage />} />
          <Route path="/safety-intervention" element={<SafetyInterventionPage />} />
          <Route path="*" element={<PlaceholderPage title="Page not found" description="Return to the overview to continue monitoring." notFound />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;
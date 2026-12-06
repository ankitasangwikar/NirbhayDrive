const toneMap = {
  Critical: "badge-critical", High: "badge-high", Medium: "badge-medium", Low: "badge-low",
  Flagged: "badge-critical", "Under Review": "badge-high", Resolved: "badge-resolved", Dismissed: "badge-neutral",
  Normal: "badge-resolved", Online: "badge-resolved",
};

export const StatusBadge = ({ value, testId }) => (
  <span className={`status-badge ${toneMap[value] || "badge-neutral"}`} data-testid={testId}>
    {value}
  </span>
);

export const PanelHeader = ({ eyebrow, title, action }) => (
  <div className="panel-header">
    <div>
      {eyebrow && <p className="eyebrow" data-testid={`${title.toLowerCase().replaceAll(" ", "-")}-eyebrow`}>{eyebrow}</p>}
      <h2 data-testid={`${title.toLowerCase().replaceAll(" ", "-")}-heading`}>{title}</h2>
    </div>
    {action}
  </div>
);
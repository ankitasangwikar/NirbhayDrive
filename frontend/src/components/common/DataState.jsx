import { AlertTriangle, Inbox, Loader2, RotateCw } from "lucide-react";

export const DataState = ({ loading, error, onRetry, empty, emptyTitle = "Nothing here yet", emptyText = "", testId, children }) => {
  if (loading) {
    return <div className="empty-state" role="status" data-testid={`${testId}-loading`}><Loader2 className="animate-spin" size={28} style={{ margin: "0 auto 10px" }} /><strong>Loading data…</strong></div>;
  }
  if (error) {
    return (
      <div className="empty-state" role="alert" data-testid={`${testId}-error`}>
        <AlertTriangle size={28} style={{ margin: "0 auto 10px" }} /><strong>Could not load data</strong><p>{error}</p>
        <button className="ghost-action btn-reset" style={{ margin: "12px auto 0" }} onClick={onRetry} data-testid={`${testId}-retry-button`}><RotateCw size={14} /> Retry</button>
      </div>
    );
  }
  if (empty) {
    return <div className="empty-state" data-testid={`${testId}-empty`}><Inbox size={28} style={{ margin: "0 auto 10px" }} /><strong>{emptyTitle}</strong>{emptyText && <p>{emptyText}</p>}</div>;
  }
  return children;
};

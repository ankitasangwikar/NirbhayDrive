import { useEffect, useRef } from "react";
import { createPortal } from "react-dom";
import { FlaskConical, X } from "lucide-react";

export const SimBanner = ({ children, testId = "simulation-banner" }) => (
  <div className="sim-banner" data-testid={testId}><FlaskConical size={16} /><span>{children}</span></div>
);

export const Segmented = ({ options, value, onChange, testPrefix }) => (
  <div className="segmented" role="group" data-testid={`${testPrefix}-group`}>
    {options.map((o) => (
      <button key={o.value} className={o.value === value ? "active" : ""} aria-pressed={o.value === value} onClick={() => onChange(o.value)} data-testid={`${testPrefix}-${o.value}`}>{o.label}</button>
    ))}
  </div>
);

export const Explain = ({ title = "Why this matters", children, testId }) => (
  <p className="explain" data-testid={testId}><b>{title}:</b> {children}</p>
);

export const Modal = ({ title, eyebrow, onClose, children, testId, closeTestId, wide }) => {
  const closeRef = useRef(onClose);
  closeRef.current = onClose;
  useEffect(() => {
    const onKey = (e) => { if (e.key === "Escape") closeRef.current(); };
    document.addEventListener("keydown", onKey);
    document.body.style.overflow = "hidden";
    return () => { document.removeEventListener("keydown", onKey); document.body.style.overflow = ""; };
  }, []);
  return createPortal(
    <div className="modal-backdrop" role="presentation" onMouseDown={(e) => { if (e.target === e.currentTarget) onClose(); }}>
      <section className={`incident-modal ${wide ? "modal-wide" : ""}`} role="dialog" aria-modal="true" data-testid={testId}>
        <header className="no-print-bg"><div><p className="eyebrow">{eyebrow}</p><h2>{title}</h2></div><button onClick={onClose} aria-label="Close details" autoFocus data-testid={closeTestId}><X size={21} /></button></header>
        {children}
      </section>
    </div>,
    document.body,
  );
};

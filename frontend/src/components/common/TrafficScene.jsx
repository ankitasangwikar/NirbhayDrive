import { ScanLine } from "lucide-react";

export const TrafficScene = ({ image, boxes = [], aspect = "3 / 2", label, className = "", alt }) => (
  <div className={`traffic-scene ${className}`} style={{ aspectRatio: aspect }} data-testid="traffic-scene">
    <img src={image} alt={alt || "Traffic scene"} loading="lazy" />
    <div className="scene-vignette" />
    {boxes.map((b) => (
      <div key={b.id} className={`detection-box box-${b.state}`} style={{ left: `${b.l}%`, top: `${b.t}%`, width: `${b.w}%`, height: `${b.h}%` }}>
        {b.tag && <span>{b.tag}</span>}
      </div>
    ))}
    {label && <div className="scene-label"><ScanLine size={12} /> {label}</div>}
  </div>
);

export const EvidenceFrame = ({ image, frameId }) => (
  <div className="evidence-frame" data-testid="evidence-frame">
    <img src={image} alt="Evidence placeholder frame" loading="lazy" />
    <i className="corner tl" /><i className="corner tr" /><i className="corner bl" /><i className="corner br" />
    <div className="evidence-tag"><ScanLine size={13} /> EVIDENCE PLACEHOLDER · {frameId}</div>
    <div className="evidence-note">Simulated frame. No real camera evidence attached.</div>
  </div>
);

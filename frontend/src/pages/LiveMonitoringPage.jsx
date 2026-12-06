import { useState } from "react";
import { Camera, CircleDot, Radio, RotateCw, ScanLine } from "lucide-react";
import { cameras } from "@/data/mockTrafficData";
import { reconnectLive, useLiveEvents } from "@/hooks/useLiveEvents";
import { PanelHeader, StatusBadge } from "@/components/common/StatusBadge";

const sceneLayouts = {
  "CAM-01": {
    lanes: [],
    laneTop: "54%",
    boxes: [
      { id: "DL-04-AB-3921", label: "CAR · 92 KM/H", className: "box-critical", style: { left: "24.6%", top: "81.5%", width: "5.6%", height: "7.7%" } },
      { id: "HR-26-DK-1148", label: "TRUCK · 84 KM/H", className: "box-warning", style: { left: "59.8%", top: "74.3%", width: "4.2%", height: "5.9%" } },
      { id: "UP-16-CQ-7024", label: "VEHICLE · 71 KM/H", className: "box-normal", style: { left: "67.2%", top: "86.3%", width: "7%", height: "10.4%" } },
    ],
  },
  "CAM-02": {
    lanes: ["28%", "49%", "70%"],
    laneTop: "14%",
    boxes: [
      { id: "DL-04-AB-3921", label: "CAR · 63 KM/H", className: "box-critical", style: { left: "42%", top: "31%", width: "8%", height: "12%" } },
      { id: "HR-26-DK-1148", label: "TRUCK · 48 KM/H", className: "box-warning", style: { left: "30%", top: "16%", width: "9%", height: "12%" } },
      { id: "UP-16-CQ-7024", label: "CAR · 56 KM/H", className: "box-normal", style: { left: "79%", top: "23%", width: "9%", height: "13%" } },
    ],
  },
  "CAM-03": {
    lanes: ["30%", "49%", "67%"],
    laneTop: "7%",
    boxes: [
      { id: "DL-04-AB-3921", label: "CAR · 76 KM/H", className: "box-normal", style: { left: "29%", top: "44%", width: "7%", height: "15%" } },
      { id: "HR-26-DK-1148", label: "CAR · 81 KM/H", className: "box-critical", style: { left: "59%", top: "55%", width: "7%", height: "16%" } },
      { id: "UP-16-CQ-7024", label: "CAR · 68 KM/H", className: "box-warning", style: { left: "70%", top: "46%", width: "6%", height: "14%" } },
    ],
  },
};

export default function LiveMonitoringPage() {
  const [activeCamera, setActiveCamera] = useState(cameras[0]);
  const { status, events } = useLiveEvents();
  const layout = sceneLayouts[activeCamera.id];
  return (
    <div className="page-stack page-enter">
      <section className="monitor-header" data-testid="monitoring-demo-notice"><div><p className="eyebrow">SIMULATED SENSOR ENVIRONMENT</p><h2>Traffic monitoring demonstration</h2><p>The camera scene, overlays, FPS and lane telemetry are simulated. Only the detection events panel shows live backend events.</p></div><div className="camera-health" data-testid="camera-status"><span /><div><strong>{activeCamera.status}</strong><small>Simulated 29.8 FPS</small></div></div></section>
      <div className="camera-tabs" role="tablist" data-testid="camera-selector">{cameras.map((camera) => <button key={camera.id} className={camera.id === activeCamera.id ? "active" : ""} onClick={() => setActiveCamera(camera)} data-testid={`camera-select-${camera.id.toLowerCase()}`}><Camera size={16} /><span><strong>{camera.id}</strong><small>{camera.name}</small></span></button>)}</div>
      <section className="monitor-grid">
        <div className="camera-stage" data-testid="traffic-camera-stage">
          <img src={activeCamera.image} alt={`Static simulated traffic feed from ${activeCamera.name}`} data-testid="traffic-scene-image" />
          <div className="camera-shade" />
          <div className="camera-meta" data-testid="camera-metadata"><span><Radio size={13} /> {activeCamera.id} · STATIC DEMO</span><span>2026-12-14 14:32:08 UTC+5:30</span></div>
          {layout.lanes.map((left, index) => <div className="lane" style={{ left, top: layout.laneTop }} key={`${activeCamera.id}-lane-${index + 1}`}><span>LANE {index + 1}</span></div>)}
          {layout.boxes.map((box) => <div key={box.id} className={`detection-box ${box.className}`} style={box.style} data-testid={`detection-${box.id}`}><span>{box.id}</span><small>{box.label}</small>{box.className === "box-critical" && <b>VIOLATION DETECTED</b>}</div>)}
          <div className="demo-watermark" data-testid="simulation-disclaimer"><ScanLine size={15} /> SIMULATION ONLY · NO LIVE AI/CV</div>
        </div>
        <aside className="event-panel panel" data-testid="detection-events-panel"><PanelHeader eyebrow="LIVE BACKEND EVENTS" title="Detection events" /><div className="event-summary"><div><span>Events</span><strong data-testid="live-event-count">{events.length}</strong></div><div><span>Stream</span><strong data-testid="live-stream-status">{status}</strong></div></div><div className="event-feed">{events.length === 0 && <div className="empty-state" role="status" data-testid="live-events-empty"><strong>{status === "live" ? "Waiting for events" : status === "offline" ? "Event stream offline" : "Connecting to event stream…"}</strong><p>{status === "live" ? "Events appear as the backend receives detections, incidents, risk results and alerts." : "The browser retries automatically."}</p>{status === "offline" && <button className="ghost-action btn-reset" style={{ margin: "10px auto 0" }} onClick={reconnectLive} data-testid="live-events-retry-button"><RotateCw size={14} /> Reconnect</button>}</div>}{events.map((event) => <div className="event-item" key={event.id} data-testid={`detection-event-${event.id}`}><CircleDot size={15} /><div><strong>{event.vehicle}</strong><p>{event.label}</p><small>{event.id} · {event.time}</small></div><StatusBadge value={event.severity} testId={`event-severity-${event.id}`} /></div>)}</div></aside>
      </section>
      <section className="telemetry-strip" data-testid="lane-telemetry"><div><span>Camera location</span><strong>{activeCamera.location}</strong></div><div><span>Lane 1 occupancy</span><strong>64%</strong></div><div><span>Lane 2 occupancy</span><strong>78%</strong></div><div><span>Lane 3 occupancy</span><strong>51%</strong></div><div><span>Average speed</span><strong>68 km/h</strong></div></section>
    </div>
  );
}
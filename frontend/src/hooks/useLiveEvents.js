import { useEffect, useSyncExternalStore } from "react";
import { API_BASE } from "@/services/api";
import { mapLiveEvent } from "@/services/trafficService";

const EVENT_TYPES = ["detection.created", "incident.created", "incident.updated", "risk.assessed", "alert.created", "alert.updated"];
const MAX_EVENTS = 20;

let source = null;
let refs = 0;
let seq = 0;
let snapshot = { status: "connecting", events: [] };
const stores = new Set();
const handlers = new Map(EVENT_TYPES.map((t) => [t, new Set()]));

const publish = (patch) => { snapshot = { ...snapshot, ...patch }; stores.forEach((l) => l()); };

const connect = () => {
  if (source) return;
  if (!API_BASE) { publish({ status: "offline" }); return; }
  publish({ status: "connecting" });
  source = new EventSource(`${API_BASE}/live/events`);
  source.onopen = () => publish({ status: "live" });
  source.onerror = () => publish({ status: "offline" });
  source.addEventListener("connected", () => publish({ status: "live" }));
  EVENT_TYPES.forEach((type) => source.addEventListener(type, (msg) => {
    let event;
    try { event = JSON.parse(msg.data); } catch { return; }
    handlers.get(type).forEach((h) => h(event.data));
    const item = mapLiveEvent(event);
    if (item) publish({ events: [{ ...item, id: `${item.id}-${seq++}` }, ...snapshot.events].slice(0, MAX_EVENTS) });
  }));
};

const disconnect = () => { if (source) { source.close(); source = null; } };

const acquire = () => {
  refs += 1;
  connect();
  return () => { refs -= 1; if (refs === 0) disconnect(); };
};

export const reconnectLive = () => { disconnect(); if (refs > 0) connect(); };

export const onLiveEvent = (type, handler) => {
  handlers.get(type).add(handler);
  const release = acquire();
  return () => { handlers.get(type).delete(handler); release(); };
};

const subscribe = (l) => { stores.add(l); return () => stores.delete(l); };

export const useLiveEvents = () => {
  useEffect(() => acquire(), []);
  return useSyncExternalStore(subscribe, () => snapshot);
};

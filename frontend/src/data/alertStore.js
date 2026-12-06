import { useEffect, useSyncExternalStore } from "react";
import { listAlerts, mapAlert, updateAlert } from "@/services/trafficService";
import { errorMessage } from "@/services/api";
import { onLiveEvent } from "@/hooks/useLiveEvents";

let items = [];
let meta = { loading: false, loaded: false, error: null, actionError: null };
const restored = new Set();
const listeners = new Set();
let started = false;
let errorTimer = null;

const emit = () => listeners.forEach((l) => l());
const setItems = (next) => { items = next; emit(); };
const setMeta = (patch) => { meta = { ...meta, ...patch }; emit(); };
const sortAlerts = (list) => [...list].sort((a, b) => new Date(b.rawTimestamp) - new Date(a.rawTimestamp));
const fromApi = (raw) => { const a = mapAlert(raw); return restored.has(a.id) && a.dismissed ? { ...a, dismissed: false } : a; };
const upsert = (raw) => { const a = fromApi(raw); setItems(sortAlerts([a, ...items.filter((x) => x.id !== a.id)])); };

const failAction = (err) => {
  clearTimeout(errorTimer);
  setMeta({ actionError: `Update failed and was rolled back: ${errorMessage(err)}` });
  errorTimer = setTimeout(() => setMeta({ actionError: null }), 6000);
};

const load = async () => {
  setMeta({ loading: true, error: null });
  try {
    const page = await listAlerts({ limit: 200 });
    setItems(sortAlerts(page.items.map(fromApi)));
    setMeta({ loading: false, loaded: true });
  } catch (err) {
    setMeta({ loading: false, error: errorMessage(err) });
  }
};

const setStatus = async (id, status) => {
  const previous = items.find((a) => a.id === id);
  if (!previous) return;
  if (status === "resolved") restored.delete(id);
  setItems(items.map((a) => (a.id === id ? { ...a, status, read: status !== "active", dismissed: status === "resolved" } : a)));
  try {
    upsert(await updateAlert(id, status));
  } catch (err) {
    setItems(items.map((a) => (a.id === id ? previous : a)));
    failAction(err);
  }
};

const start = () => {
  if (started) return;
  started = true;
  load();
  onLiveEvent("alert.created", upsert);
  onLiveEvent("alert.updated", upsert);
};

export const alertActions = {
  markRead: (id) => { const a = items.find((x) => x.id === id); if (a && !a.read) setStatus(id, "acknowledged"); },
  dismiss: (id) => { const a = items.find((x) => x.id === id); if (a && !a.dismissed) setStatus(id, "resolved"); },
  markAllRead: () => items.filter((a) => !a.read && !a.dismissed).forEach((a) => setStatus(a.id, "acknowledged")),
  restoreDismissed: () => { items.filter((a) => a.dismissed).forEach((a) => restored.add(a.id)); setItems(items.map((a) => (a.dismissed ? { ...a, dismissed: false } : a))); },
  reload: load,
};

const subscribe = (l) => { listeners.add(l); return () => listeners.delete(l); };
export const useAlerts = () => {
  useEffect(() => { start(); }, []);
  return useSyncExternalStore(subscribe, () => items);
};
export const useAlertsStatus = () => useSyncExternalStore(subscribe, () => meta);

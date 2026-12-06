import { useSyncExternalStore } from "react";
import { safetyAlerts } from "@/data/mockTrafficData";

const initial = () => safetyAlerts.map((a) => ({ ...a }));
let state = initial();
const listeners = new Set();
const update = (next) => { state = next; listeners.forEach((l) => l()); };

export const alertActions = {
  markRead: (id) => update(state.map((a) => (a.id === id ? { ...a, read: true } : a))),
  markAllRead: () => update(state.map((a) => (a.dismissed ? a : { ...a, read: true }))),
  dismiss: (id) => update(state.map((a) => (a.id === id ? { ...a, dismissed: true, read: true } : a))),
  restoreDismissed: () => update(state.map((a) => (a.dismissed ? { ...a, dismissed: false } : a))),
  reset: () => update(initial()),
};
const subscribe = (l) => { listeners.add(l); return () => listeners.delete(l); };
export const useAlerts = () => useSyncExternalStore(subscribe, () => state);

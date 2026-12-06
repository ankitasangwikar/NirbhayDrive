import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

export const API_BASE = BACKEND_URL ? `${BACKEND_URL.replace(/\/+$/, "")}/api` : "";

export const api = axios.create({ baseURL: API_BASE, timeout: 15000 });

api.interceptors.request.use((config) => {
  if (!API_BASE) throw new Error("REACT_APP_BACKEND_URL is not configured");
  return config;
});

export const errorMessage = (err) => {
  const body = err?.response?.data;
  if (body?.error?.message) return body.error.message;
  if (err?.response) return `Backend returned HTTP ${err.response.status}`;
  if (err?.code === "ECONNABORTED") return "The backend took too long to respond";
  if (err?.message === "Network Error") return "Cannot reach the backend";
  return err?.message || "Unexpected error";
};

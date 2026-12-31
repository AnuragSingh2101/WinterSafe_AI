import axios from "axios";

const DEFAULT_API_BASE = "http://localhost:8000";

function normalizeApiBase(rawBase) {
  const value = (rawBase || DEFAULT_API_BASE).trim();
  // Remove trailing slashes and any accidental trailing /api/v1 suffix
  return value.replace(/\/+$/, "").replace(/\/api\/v1$/i, "");
}

export const API_BASE = normalizeApiBase(import.meta.env.VITE_API_BASE);
export const API_V1_BASE = `${API_BASE}/api/v1`;

export const apiClient = axios.create({
  baseURL: API_V1_BASE,
  timeout: 15000,
  headers: {
    Accept: "application/json",
  },
});

export function formatApiError(err, fallback = "Could not fetch environmental data.") {
  if (!err) return fallback;

  if (err.code === "ECONNABORTED") {
    return "Request timed out. Please check if the backend or Floci Lambda is running and responsive.";
  }

  if (!err.response) {
    return (
      `Unable to reach the backend at ${API_BASE}. ` +
      "Confirm Docker Desktop / Floci Lambda (or the local FastAPI server) is running and CORS/DNS are configured."
    );
  }

  return (
    err.response?.data?.error?.message ||
    err.response?.data?.detail ||
    err.message ||
    fallback
  );
}

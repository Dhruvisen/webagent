export const API_CONFIG = {
  baseUrl: import.meta.env.VITE_API_BASE_URL || "http://localhost:8000",
  wsUrl: import.meta.env.VITE_WS_URL || "ws://localhost:8000/ws/agent",
};

export const ENDPOINTS = {
  health: "/api/health",
  ready: "/api/health/ready",
  runs: "/api/runs",
  runDetail: (runId: string) => `/api/runs/${encodeURIComponent(runId)}`,
  cancelSession: (sessionId: string) => `/api/runs/${encodeURIComponent(sessionId)}/cancel`,
};

import { API_CONFIG, ENDPOINTS } from "@/services/endpoints";
import type {
  CancelResponse,
  HealthResponse,
  ReadinessResponse,
  RunDetail,
  RunListResponse,
} from "@/types/api.types";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const token = localStorage.getItem("webagent_api_token") || "";
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(init?.headers as Record<string, string> | undefined),
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const baseUrl = localStorage.getItem("webagent_api_base_url") || API_CONFIG.baseUrl;
  const res = await fetch(`${baseUrl}${path}`, { ...init, headers });
  if (!res.ok) {
    let msg = `HTTP ${res.status}`;
    try {
      const errBody = await res.json();
      msg = errBody.detail || errBody.message || msg;
    } catch {
      // ignore non-json errors
    }
    throw new ApiError(res.status, msg);
  }
  return (await res.json()) as T;
}

export const apiClient = {
  getHealth: () => request<HealthResponse>(ENDPOINTS.health),
  getReadiness: () => request<ReadinessResponse>(ENDPOINTS.ready),
  getRuns: (params?: { limit?: number; offset?: number; status?: string }) => {
    const qs = new URLSearchParams();
    if (params?.limit) qs.set("limit", String(params.limit));
    if (params?.offset) qs.set("offset", String(params.offset));
    if (params?.status) qs.set("status", params.status);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return request<RunListResponse>(`${ENDPOINTS.runs}${suffix}`);
  },
  getRunDetail: (runId: string) => request<RunDetail>(ENDPOINTS.runDetail(runId)),
  cancelSession: (sessionId: string) =>
    request<CancelResponse>(ENDPOINTS.cancelSession(sessionId), { method: "POST" }),
};

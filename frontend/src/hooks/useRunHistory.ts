import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/services/api";

export function useBackendHealth() {
  return useQuery({
    queryKey: ["backend-health"],
    queryFn: apiClient.getHealth,
    refetchInterval: 10000,
    retry: 1,
  });
}

export function useBackendReadiness() {
  return useQuery({
    queryKey: ["backend-readiness"],
    queryFn: apiClient.getReadiness,
    retry: 1,
  });
}

export function useRunHistory(params?: { limit?: number; offset?: number; status?: string }) {
  return useQuery({
    queryKey: ["runs", params?.limit ?? 50, params?.offset ?? 0, params?.status ?? ""],
    queryFn: () => apiClient.getRuns(params),
    refetchInterval: 15000,
  });
}

export function useRunDetail(runId: string) {
  return useQuery({
    queryKey: ["run-detail", runId],
    queryFn: () => apiClient.getRunDetail(runId),
    enabled: Boolean(runId),
  });
}

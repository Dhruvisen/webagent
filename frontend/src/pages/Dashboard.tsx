import React, { useMemo } from "react";
import {
  Activity,
  AlertCircle,
  CheckCircle2,
  Clock,
  Coins,
  Layers,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AppLayout } from "@/components/layout/AppLayout";
import { ErrorState } from "@/components/common/ErrorState";
import { LoadingSkeleton } from "@/components/common/LoadingSkeleton";
import { ActiveSessionsTable } from "@/components/dashboard/ActiveSessionsTable";
import { MetricCard } from "@/components/dashboard/MetricCard";
import { RecentExecutions } from "@/components/dashboard/RecentExecutions";
import { useAgentSocket } from "@/hooks/useAgentSocket";
import { useBackendHealth, useRunHistory } from "@/hooks/useRunHistory";
import { useSessionStore } from "@/stores/session.store";
import { formatDurationMs, formatNumber } from "@/utils/format";

export const Dashboard: React.FC = () => {
  const { data: health } = useBackendHealth();
  const { data: runsData, isLoading, isError, error, refetch } = useRunHistory({ limit: 50 });
  const sessionsMap = useSessionStore((s) => s.sessions);
  const { cancelSession } = useAgentSocket();

  const liveSessions = useMemo(() => Object.values(sessionsMap), [sessionsMap]);
  const runs = runsData?.items ?? [];

  const stats = useMemo(() => {
    const total = runsData?.total ?? runs.length;
    const passed = runs.filter((r) => r.success).length;
    const failed = runs.filter((r) => !r.success && r.status !== "CANCELLED").length;
    const avgLatency =
      runs.length > 0 ? runs.reduce((acc, r) => acc + r.total_latency_ms, 0) / runs.length : 0;
    const totalTokens = runs.reduce((acc, r) => acc + r.total_tokens, 0);
    return { total, passed, failed, avgLatency, totalTokens };
  }, [runs, runsData?.total]);

  const activityData = useMemo(() => {
    const buckets: Record<string, { date: string; completed: number; failed: number }> = {};
    for (const r of runs) {
      const day = r.started_at ? r.started_at.slice(0, 10) : "Unknown";
      if (!buckets[day]) buckets[day] = { date: day, completed: 0, failed: 0 };
      if (r.success) buckets[day].completed += 1;
      else buckets[day].failed += 1;
    }
    return Object.values(buckets).sort((a, b) => a.date.localeCompare(b.date));
  }, [runs]);

  return (
    <AppLayout
      title="Agent Control Center"
      subtitle="Monitor, manage and orchestrate your browser automation agents."
    >
      <div className="max-w-7xl mx-auto space-y-6">
        {/* Top Metrics */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-3">
          <MetricCard label="Total Executions" value={formatNumber(stats.total)} icon={Layers} />
          <MetricCard
            label="Active Sessions"
            value={health?.active_sessions ?? liveSessions.filter((s) => s.status === "RUNNING").length}
            hint={health ? `Max ${health.max_concurrent_sessions} concurrent` : undefined}
            icon={Activity}
            tone="accent"
          />
          <MetricCard label="Successful Runs" value={formatNumber(stats.passed)} icon={CheckCircle2} tone="success" />
          <MetricCard label="Failed Runs" value={formatNumber(stats.failed)} icon={AlertCircle} tone="error" />
          <MetricCard label="Avg Execution Time" value={formatDurationMs(stats.avgLatency)} icon={Clock} />
          <MetricCard label="Total Token Usage" value={formatNumber(stats.totalTokens)} icon={Coins} />
        </div>

        {/* Active Sessions */}
        <section className="space-y-2.5">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-textPrimary">Active Agent Sessions</h2>
            <span className="text-xs text-textSecondary">Real-time WebSocket sessions</span>
          </div>
          <ActiveSessionsTable sessions={liveSessions} onCancel={cancelSession} />
        </section>

        {/* Execution Activity Chart */}
        <section className="bg-card border border-border rounded-lg p-4 space-y-3">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-semibold text-textPrimary">Execution Activity</h2>
              <p className="text-xs text-textSecondary">Completed vs. failed runs aggregated from backend logs</p>
            </div>
          </div>
          {activityData.length === 0 ? (
            <div className="h-44 flex items-center justify-center text-xs text-textSecondary border border-dashed border-border rounded-md">
              No execution data recorded yet.
            </div>
          ) : (
            <div className="h-56 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={activityData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border-subtle)" />
                  <XAxis dataKey="date" stroke="var(--text-secondary)" fontSize={11} />
                  <YAxis stroke="var(--text-secondary)" fontSize={11} allowDecimals={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "var(--bg-card)",
                      borderColor: "var(--border-subtle)",
                      fontSize: "12px",
                    }}
                  />
                  <Bar dataKey="completed" name="Success" fill="#22C55E" radius={[3, 3, 0, 0]} />
                  <Bar dataKey="failed" name="Failed" fill="#EF4444" radius={[3, 3, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </section>

        {/* Recent Executions */}
        <section className="space-y-2.5">
          <h2 className="text-sm font-semibold text-textPrimary">Recent Executions</h2>
          {isLoading ? (
            <LoadingSkeleton rows={4} />
          ) : isError ? (
            <ErrorState message={(error as Error).message} onRetry={() => refetch()} />
          ) : (
            <RecentExecutions runs={runs.slice(0, 8)} />
          )}
        </section>
      </div>
    </AppLayout>
  );
};

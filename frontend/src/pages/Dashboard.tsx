import React, { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Activity,
  AlertCircle,
  CheckCircle2,
  Clock,
  Layers,
  Play,
  Sparkles,
} from "lucide-react";
import {
  Area,
  AreaChart,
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
  const navigate = useNavigate();
  const { data: health } = useBackendHealth();
  const { data: runsData, isLoading, isError, error, refetch } = useRunHistory({ limit: 50 });
  const sessionsMap = useSessionStore((s) => s.sessions);
  const activeSessionId = useSessionStore((s) => s.activeSessionId);
  const { startTask, cancelSession } = useAgentSocket();

  const [quickTask, setQuickTask] = useState("");
  const [launching, setLaunching] = useState(false);
  const [launchError, setLaunchError] = useState<string | null>(null);
  const [awaitingNav, setAwaitingNav] = useState(false);

  useEffect(() => {
    if (awaitingNav && activeSessionId) {
      setAwaitingNav(false);
      navigate(`/sessions/${activeSessionId}`);
    }
  }, [awaitingNav, activeSessionId, navigate]);

  const liveSessions = useMemo(() => Object.values(sessionsMap), [sessionsMap]);
  const runs = runsData?.items ?? [];

  const stats = useMemo(() => {
    const total = runsData?.total ?? runs.length;
    const passed = runs.filter((r) => r.success).length;
    const failed = runs.filter((r) => !r.success && r.status !== "CANCELLED").length;
    const avgLatency =
      runs.length > 0 ? runs.reduce((acc, r) => acc + r.total_latency_ms, 0) / runs.length : 0;
    const successRate = runs.length > 0 ? Math.round((passed / runs.length) * 100) : 0;
    return { total, passed, failed, avgLatency, successRate };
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

  const handleQuickRun = async (e: React.FormEvent) => {
    e.preventDefault();
    const cleaned = quickTask.trim();
    if (!cleaned) return;
    setLaunchError(null);
    setLaunching(true);
    setAwaitingNav(true);
    try {
      await startTask({ task: cleaned, headless: health?.headless ?? false });
    } catch (err) {
      setAwaitingNav(false);
      setLaunching(false);
      setLaunchError((err as Error).message || "Could not connect to WebAgent.");
    }
  };

  return (
    <AppLayout
      title="Agent Control Center"
      subtitle="Monitor, manage and orchestrate your browser automation agents."
    >
      <div className="max-w-7xl mx-auto space-y-6">
        {/* Quick Launch Command Bar */}
        <form onSubmit={handleQuickRun} className="surface-card rounded-xl p-2 flex flex-col sm:flex-row items-stretch sm:items-center gap-2">
          <div className="flex items-center gap-2.5 flex-1 px-3 py-1.5">
            <Sparkles className="h-4 w-4 text-accent shrink-0" />
            <input
              value={quickTask}
              onChange={(e) => setQuickTask(e.target.value)}
              placeholder="Ask WebAgent to browse, research, or extract anything..."
              className="w-full bg-transparent text-sm text-textPrimary placeholder:text-textSecondary/70 focus:outline-none"
            />
          </div>
          <button
            type="submit"
            disabled={launching || !quickTask.trim()}
            className="inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-lg text-xs font-medium bg-accent hover:bg-accent/90 disabled:opacity-50 text-white shadow-[0_1px_12px_rgba(124,107,255,0.3)] transition-all shrink-0"
          >
            <Play className="h-3.5 w-3.5" />
            {launching ? "Starting..." : "Run Agent"}
          </button>
        </form>
        {launchError && (
          <div className="text-xs text-error bg-error/10 border border-error/30 rounded-lg px-3 py-2">
            {launchError}
          </div>
        )}

        {/* Top Metrics */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3.5">
          <MetricCard label="Total Runs" value={formatNumber(stats.total)} icon={Layers} />
          <MetricCard
            label="Active Sessions"
            value={health?.active_sessions ?? liveSessions.filter((s) => s.status === "RUNNING").length}
            hint={health ? `Up to ${health.max_concurrent_sessions} parallel` : undefined}
            icon={Activity}
            tone="accent"
          />
          <MetricCard
            label="Completed"
            value={formatNumber(stats.passed)}
            hint={runs.length > 0 ? `${stats.successRate}% success rate` : undefined}
            icon={CheckCircle2}
            tone="success"
          />
          <MetricCard label="Failed" value={formatNumber(stats.failed)} icon={AlertCircle} tone="error" />
          <MetricCard label="Avg Duration" value={formatDurationMs(stats.avgLatency)} icon={Clock} />
        </div>

        {/* Active Sessions */}
        <section className="space-y-2.5">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-textPrimary">Active Agent Sessions</h2>
            <span className="text-xs text-textSecondary">Live tasks in progress</span>
          </div>
          <ActiveSessionsTable sessions={liveSessions} onCancel={cancelSession} />
        </section>

        {/* Execution Activity Area Chart */}
        <section className="surface-card rounded-xl p-5 space-y-3">
          <div>
            <h2 className="text-sm font-semibold text-textPrimary">Execution Activity</h2>
            <p className="text-xs text-textSecondary">Completed vs. failed tasks over time</p>
          </div>
          {activityData.length === 0 ? (
            <div className="h-44 flex items-center justify-center text-xs text-textSecondary border border-dashed border-border rounded-lg">
              No execution data recorded yet.
            </div>
          ) : (
            <div className="h-56 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={activityData}>
                  <defs>
                    <linearGradient id="gradSuccess" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#22C55E" stopOpacity={0.35} />
                      <stop offset="95%" stopColor="#22C55E" stopOpacity={0} />
                    </linearGradient>
                    <linearGradient id="gradFail" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#EF4444" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="#EF4444" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border-subtle)" />
                  <XAxis dataKey="date" stroke="var(--text-secondary)" fontSize={11} />
                  <YAxis stroke="var(--text-secondary)" fontSize={11} allowDecimals={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "var(--bg-card)",
                      borderColor: "var(--border-subtle)",
                      borderRadius: "8px",
                      fontSize: "12px",
                    }}
                  />
                  <Area type="monotone" dataKey="completed" name="Completed" stroke="#22C55E" strokeWidth={2} fill="url(#gradSuccess)" />
                  <Area type="monotone" dataKey="failed" name="Failed" stroke="#EF4444" strokeWidth={2} fill="url(#gradFail)" />
                </AreaChart>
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

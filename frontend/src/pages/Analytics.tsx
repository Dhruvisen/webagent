import React, { useMemo } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { BarChart3 } from "lucide-react";
import { AppLayout } from "@/components/layout/AppLayout";
import { EmptyState } from "@/components/common/EmptyState";
import { ErrorState } from "@/components/common/ErrorState";
import { LoadingSkeleton } from "@/components/common/LoadingSkeleton";
import { useRunHistory } from "@/hooks/useRunHistory";

export const Analytics: React.FC = () => {
  const { data, isLoading, isError, error, refetch } = useRunHistory({ limit: 100 });
  const runs = data?.items ?? [];

  const { byDate, outcomePie, latencySeries, failureReasons } = useMemo(() => {
    const dateMap: Record<string, { date: string; total: number; tokens: number }> = {};
    let ok = 0;
    let fail = 0;
    let cancelled = 0;
    const reasonCounts: Record<string, number> = {};

    const latList = runs.slice(0, 20).reverse().map((r) => ({
      run: r.run_id.slice(-6),
      latencySec: Number((r.total_latency_ms / 1000).toFixed(2)),
      tokens: r.total_tokens,
    }));

    for (const r of runs) {
      const day = r.started_at ? r.started_at.slice(0, 10) : "Unknown";
      if (!dateMap[day]) dateMap[day] = { date: day, total: 0, tokens: 0 };
      dateMap[day].total += 1;
      dateMap[day].tokens += r.total_tokens;

      if (r.status === "CANCELLED") cancelled += 1;
      else if (r.success) ok += 1;
      else {
        fail += 1;
        const reason = (r.failure_reason || "Unknown error").slice(0, 40);
        reasonCounts[reason] = (reasonCounts[reason] || 0) + 1;
      }
    }

    return {
      byDate: Object.values(dateMap).sort((a, b) => a.date.localeCompare(b.date)),
      outcomePie: [
        { name: "Success", value: ok, color: "#22C55E" },
        { name: "Failed", value: fail, color: "#EF4444" },
        { name: "Cancelled", value: cancelled, color: "#64748B" },
      ].filter((x) => x.value > 0),
      latencySeries: latList,
      failureReasons: Object.entries(reasonCounts)
        .map(([reason, count]) => ({ reason, count }))
        .sort((a, b) => b.count - a.count)
        .slice(0, 6),
    };
  }, [runs]);

  return (
    <AppLayout
      title="Analytics"
      subtitle="Aggregated execution metrics from backend run logs."
      breadcrumb="Control Center / Analytics"
    >
      <div className="max-w-7xl mx-auto">
        {isLoading ? (
          <LoadingSkeleton rows={5} />
        ) : isError ? (
          <ErrorState message={(error as Error).message} onRetry={() => refetch()} />
        ) : runs.length === 0 ? (
          <EmptyState
            icon={BarChart3}
            title="No analytics data yet"
            description="Run at least one agent task to populate execution, latency, and token charts."
          />
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className="bg-card border border-border rounded-lg p-4 space-y-2">
              <h2 className="text-xs font-semibold text-textPrimary">Executions Over Time</h2>
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={byDate}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--border-subtle)" />
                    <XAxis dataKey="date" stroke="var(--text-secondary)" fontSize={11} />
                    <YAxis stroke="var(--text-secondary)" fontSize={11} allowDecimals={false} />
                    <Tooltip contentStyle={{ backgroundColor: "var(--bg-card)", borderColor: "var(--border-subtle)", fontSize: "12px" }} />
                    <Bar dataKey="total" name="Runs" fill="#8B7CFF" radius={[3, 3, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="bg-card border border-border rounded-lg p-4 space-y-2">
              <h2 className="text-xs font-semibold text-textPrimary">Success vs Failure Rate</h2>
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={outcomePie} dataKey="value" nameKey="name" outerRadius={80} label>
                      {outcomePie.map((entry) => (
                        <Cell key={entry.name} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip contentStyle={{ backgroundColor: "var(--bg-card)", borderColor: "var(--border-subtle)", fontSize: "12px" }} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="bg-card border border-border rounded-lg p-4 space-y-2">
              <h2 className="text-xs font-semibold text-textPrimary">Recent Run Latency (seconds)</h2>
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={latencySeries}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--border-subtle)" />
                    <XAxis dataKey="run" stroke="var(--text-secondary)" fontSize={11} />
                    <YAxis stroke="var(--text-secondary)" fontSize={11} />
                    <Tooltip contentStyle={{ backgroundColor: "var(--bg-card)", borderColor: "var(--border-subtle)", fontSize: "12px" }} />
                    <Line type="monotone" dataKey="latencySec" name="Latency (s)" stroke="#8B7CFF" strokeWidth={2} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="bg-card border border-border rounded-lg p-4 space-y-2">
              <h2 className="text-xs font-semibold text-textPrimary">Top Failure Reasons</h2>
              {failureReasons.length === 0 ? (
                <div className="h-60 flex items-center justify-center text-xs text-textSecondary">
                  No failures recorded.
                </div>
              ) : (
                <div className="space-y-2 pt-2">
                  {failureReasons.map((f) => (
                    <div key={f.reason} className="flex items-center justify-between text-xs p-2 rounded bg-bg border border-border">
                      <span className="truncate text-textPrimary max-w-xs">{f.reason}</span>
                      <span className="font-mono text-error">{f.count}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </AppLayout>
  );
};

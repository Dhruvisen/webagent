import React from "react";
import { Link } from "react-router-dom";
import { ArrowUpRight, History } from "lucide-react";
import { EmptyState } from "@/components/common/EmptyState";
import { StatusBadge } from "@/components/common/StatusBadge";
import type { RunSummary } from "@/types/api.types";
import { formatDurationMs, formatTimestamp } from "@/utils/format";

export const RecentExecutions: React.FC<{ runs: RunSummary[] }> = ({ runs }) => {
  if (runs.length === 0) {
    return (
      <EmptyState
        icon={History}
        title="No execution history yet"
        description="Completed, failed, and cancelled runs recorded in logs/ will appear here."
      />
    );
  }

  return (
    <div className="border border-border rounded-lg bg-card overflow-x-auto">
      <table className="w-full text-left text-xs">
        <thead className="border-b border-border bg-elevated/40 text-textSecondary">
          <tr>
            <th className="py-2.5 px-3 font-medium">Task</th>
            <th className="py-2.5 px-3 font-medium">Status</th>
            <th className="py-2.5 px-3 font-medium">Steps</th>
            <th className="py-2.5 px-3 font-medium">Duration</th>
            <th className="py-2.5 px-3 font-medium">Date</th>
            <th className="py-2.5 px-3 font-medium text-right">Details</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-border">
          {runs.map((run) => (
            <tr key={run.run_id} className="hover:bg-elevated/30 transition-colors">
              <td className="py-2.5 px-3 text-textPrimary max-w-sm truncate">{run.task}</td>
              <td className="py-2.5 px-3 whitespace-nowrap">
                <StatusBadge status={run.status} pulse={false} />
              </td>
              <td className="py-2.5 px-3 font-mono text-textSecondary">{run.steps_taken}</td>
              <td className="py-2.5 px-3 font-mono text-textSecondary whitespace-nowrap">
                {formatDurationMs(run.total_latency_ms)}
              </td>
              <td className="py-2.5 px-3 text-textSecondary whitespace-nowrap">
                {formatTimestamp(run.started_at)}
              </td>
              <td className="py-2.5 px-3 text-right whitespace-nowrap">
                <Link
                  to={`/history/${run.run_id}`}
                  className="inline-flex items-center gap-1 px-2 py-1 rounded border border-border hover:bg-elevated text-textPrimary"
                >
                  View
                  <ArrowUpRight className="h-3 w-3" />
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};

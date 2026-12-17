import React from "react";
import type { LiveSessionState } from "@/types/agent.types";
import { formatDurationMs, formatTimestamp } from "@/utils/format";

export const AgentMetrics: React.FC<{ session: LiveSessionState }> = ({ session }) => {
  const rows = [
    { label: "Current Step", value: String(session.current_step), mono: true },
    { label: "Time Elapsed", value: formatDurationMs(session.total_latency_ms), mono: true },
    { label: "Browser Mode", value: session.headless ? "Background" : "Visible Window" },
    { label: "Started", value: formatTimestamp(session.started_at, "relative") },
  ];

  return (
    <div className="bg-card border border-border rounded-lg p-4 space-y-4">
      <div>
        <div className="text-xs font-semibold text-textPrimary mb-1">Task Details</div>
        <p className="text-xs text-textSecondary line-clamp-4">{session.task}</p>
      </div>

      <dl className="divide-y divide-border text-xs">
        {rows.map((r) => (
          <div key={r.label} className="py-2 flex items-center justify-between gap-2">
            <dt className="text-textSecondary">{r.label}</dt>
            <dd className={`text-textPrimary text-right truncate max-w-[180px] ${r.mono ? "font-mono text-[11px]" : ""}`}>
              {r.value}
            </dd>
          </div>
        ))}
      </dl>
    </div>
  );
};

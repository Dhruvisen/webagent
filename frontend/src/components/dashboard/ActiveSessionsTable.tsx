import React from "react";
import { Link } from "react-router-dom";
import { Activity, ExternalLink, StopCircle } from "lucide-react";
import { EmptyState } from "@/components/common/EmptyState";
import { StatusBadge } from "@/components/common/StatusBadge";
import type { LiveSessionState } from "@/types/agent.types";
import { formatDurationMs, formatTimestamp } from "@/utils/format";

interface ActiveSessionsTableProps {
  sessions: LiveSessionState[];
  onCancel?: (sessionId: string) => void;
}

export const ActiveSessionsTable: React.FC<ActiveSessionsTableProps> = ({ sessions, onCancel }) => {
  if (sessions.length === 0) {
    return (
      <EmptyState
        icon={Activity}
        title="No active browser sessions"
        description="Start a new task to watch an autonomous agent navigate and stream steps in real time."
        action={
          <Link
            to="/new-task"
            className="px-3 py-1.5 rounded-md text-xs font-medium bg-accent text-white hover:bg-accent/90"
          >
            Create New Task
          </Link>
        }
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
            <th className="py-2.5 px-3 font-medium">Step</th>
            <th className="py-2.5 px-3 font-medium">Started</th>
            <th className="py-2.5 px-3 font-medium">Duration</th>
            <th className="py-2.5 px-3 font-medium text-right">Actions</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-border">
          {sessions.map((s) => {
            const isActive =
              s.status === "RUNNING" ||
              s.status === "STARTING" ||
              s.status === "WAITING_FOR_CONFIRMATION" ||
              s.status === "WAITING_FOR_USER";
            return (
              <tr key={s.session_id} className="hover:bg-elevated/30 transition-colors">
                <td className="py-2.5 px-3 text-textPrimary max-w-sm truncate">{s.task}</td>
                <td className="py-2.5 px-3 whitespace-nowrap">
                  <StatusBadge status={s.status} />
                </td>
                <td className="py-2.5 px-3 font-mono text-textSecondary">{s.current_step}</td>
                <td className="py-2.5 px-3 text-textSecondary whitespace-nowrap">
                  {formatTimestamp(s.started_at)}
                </td>
                <td className="py-2.5 px-3 font-mono text-textSecondary whitespace-nowrap">
                  {formatDurationMs(s.total_latency_ms)}
                </td>
                <td className="py-2.5 px-3 text-right whitespace-nowrap">
                  <div className="inline-flex items-center gap-1.5">
                    <Link
                      to={`/sessions/${s.session_id}`}
                      className="inline-flex items-center gap-1 px-2 py-1 rounded border border-border hover:bg-elevated text-textPrimary"
                    >
                      <ExternalLink className="h-3 w-3" />
                      Open
                    </Link>
                    {isActive && onCancel && (
                      <button
                        onClick={() => onCancel(s.session_id)}
                        className="inline-flex items-center gap-1 px-2 py-1 rounded border border-error/40 text-error hover:bg-error/10"
                      >
                        <StopCircle className="h-3 w-3" />
                        Cancel
                      </button>
                    )}
                  </div>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
};

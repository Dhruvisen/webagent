import React, { useMemo, useState } from "react";
import { Search } from "lucide-react";
import { AppLayout } from "@/components/layout/AppLayout";
import { ActiveSessionsTable } from "@/components/dashboard/ActiveSessionsTable";
import { useAgentSocket } from "@/hooks/useAgentSocket";
import { useSessionStore } from "@/stores/session.store";

const FILTERS = [
  "ALL",
  "RUNNING",
  "WAITING_FOR_CONFIRMATION",
  "WAITING_FOR_USER",
  "COMPLETED",
  "FAILED",
  "CANCELLED",
];

export const Sessions: React.FC = () => {
  const sessionsMap = useSessionStore((s) => s.sessions);
  const { cancelSession } = useAgentSocket();
  const [filter, setFilter] = useState("ALL");
  const [query, setQuery] = useState("");

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return Object.values(sessionsMap).filter((s) => {
      if (filter !== "ALL" && s.status !== filter) return false;
      if (!q) return true;
      return (
        s.task.toLowerCase().includes(q) ||
        s.session_id.toLowerCase().includes(q) ||
        s.run_id.toLowerCase().includes(q)
      );
    });
  }, [sessionsMap, filter, query]);

  return (
    <AppLayout
      title="Live Sessions"
      subtitle="Monitor active and recent WebSocket agent sessions."
      breadcrumb="Control Center / Live Sessions"
    >
      <div className="max-w-7xl mx-auto space-y-4">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
          <div className="flex flex-wrap gap-1.5">
            {FILTERS.map((f) => (
              <button
                key={f}
                onClick={() => setFilter(f)}
                className={`px-2.5 py-1 rounded-md text-xs font-medium border transition-colors ${
                  filter === f
                    ? "bg-accent/15 border-accent/40 text-textPrimary"
                    : "bg-card border-border text-textSecondary hover:text-textPrimary"
                }`}
              >
                {f.replace(/_/g, " ")}
              </button>
            ))}
          </div>

          <div className="relative w-full md:w-72">
            <Search className="h-3.5 w-3.5 text-textSecondary absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search task, session, or run ID..."
              className="w-full pl-8 pr-3 py-1.5 rounded-md border border-border bg-card text-xs text-textPrimary focus:outline-none focus:border-accent"
            />
          </div>
        </div>

        <ActiveSessionsTable sessions={filtered} onCancel={cancelSession} />
      </div>
    </AppLayout>
  );
};

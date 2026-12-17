import React, { useMemo, useState } from "react";
import { RefreshCw, Search } from "lucide-react";
import { AppLayout } from "@/components/layout/AppLayout";
import { ErrorState } from "@/components/common/ErrorState";
import { LoadingSkeleton } from "@/components/common/LoadingSkeleton";
import { RecentExecutions } from "@/components/dashboard/RecentExecutions";
import { useRunHistory } from "@/hooks/useRunHistory";

export const History: React.FC = () => {
  const [limit] = useState(15);
  const [offset, setOffset] = useState(0);
  const [status, setStatus] = useState("");
  const [search, setSearch] = useState("");

  const { data, isLoading, isError, error, refetch, isFetching } = useRunHistory({
    limit,
    offset,
    status: status || undefined,
  });

  const filtered = useMemo(() => {
    const items = data?.items ?? [];
    const q = search.trim().toLowerCase();
    if (!q) return items;
    return items.filter(
      (r) =>
        r.task.toLowerCase().includes(q) ||
        r.run_id.toLowerCase().includes(q) ||
        r.session_id.toLowerCase().includes(q)
    );
  }, [data?.items, search]);

  const total = data?.total ?? 0;

  return (
    <AppLayout
      title="Execution History"
      subtitle="Browse persisted agent runs from logs/."
      breadcrumb="Control Center / Execution History"
      actions={
        <button
          onClick={() => refetch()}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md border border-border bg-card hover:bg-elevated text-xs text-textPrimary"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${isFetching ? "animate-spin" : ""}`} />
          Refresh
        </button>
      }
    >
      <div className="max-w-7xl mx-auto space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            {["", "COMPLETED", "FAILED", "CANCELLED"].map((st) => (
              <button
                key={st || "ALL"}
                onClick={() => {
                  setStatus(st);
                  setOffset(0);
                }}
                className={`px-2.5 py-1 rounded-md text-xs font-medium border ${
                  status === st
                    ? "bg-accent/15 border-accent/40 text-textPrimary"
                    : "bg-card border-border text-textSecondary hover:text-textPrimary"
                }`}
              >
                {st || "All"}
              </button>
            ))}
          </div>

          <div className="relative w-full sm:w-72">
            <Search className="h-3.5 w-3.5 text-textSecondary absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Filter visible runs..."
              className="w-full pl-8 pr-3 py-1.5 rounded-md border border-border bg-card text-xs text-textPrimary focus:outline-none focus:border-accent"
            />
          </div>
        </div>

        {isLoading ? (
          <LoadingSkeleton rows={6} />
        ) : isError ? (
          <ErrorState message={(error as Error).message} onRetry={() => refetch()} />
        ) : (
          <>
            <RecentExecutions runs={filtered} />
            <div className="flex items-center justify-between text-xs text-textSecondary pt-2">
              <span>
                Showing {total === 0 ? 0 : offset + 1}–{Math.min(offset + limit, total)} of {total}
              </span>
              <div className="flex items-center gap-2">
                <button
                  disabled={offset === 0}
                  onClick={() => setOffset((o) => Math.max(0, o - limit))}
                  className="px-3 py-1 rounded border border-border bg-card disabled:opacity-40 hover:bg-elevated text-textPrimary"
                >
                  Previous
                </button>
                <button
                  disabled={offset + limit >= total}
                  onClick={() => setOffset((o) => o + limit)}
                  className="px-3 py-1 rounded border border-border bg-card disabled:opacity-40 hover:bg-elevated text-textPrimary"
                >
                  Next
                </button>
              </div>
            </div>
          </>
        )}
      </div>
    </AppLayout>
  );
};

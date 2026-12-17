import React, { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Check, Copy, ExternalLink } from "lucide-react";
import { AppLayout } from "@/components/layout/AppLayout";
import { ErrorState } from "@/components/common/ErrorState";
import { JsonViewer } from "@/components/common/JsonViewer";
import { LoadingSkeleton } from "@/components/common/LoadingSkeleton";
import { StatusBadge } from "@/components/common/StatusBadge";
import { useRunDetail } from "@/hooks/useRunHistory";
import { formatDurationMs, formatNumber, formatTimestamp } from "@/utils/format";

export const RunDetails: React.FC = () => {
  const { runId = "" } = useParams<{ runId: string }>();
  const { data: run, isLoading, isError, error, refetch } = useRunDetail(runId);
  const [copiedKey, setCopiedKey] = useState<string | null>(null);

  const copyText = (key: string, text: string) => {
    navigator.clipboard.writeText(text);
    setCopiedKey(key);
    setTimeout(() => setCopiedKey(null), 1500);
  };

  return (
    <AppLayout
      title={run ? run.task : `Run ${runId}`}
      breadcrumb={`Execution History / ${runId}`}
      actions={
        <Link
          to="/history"
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md border border-border bg-card hover:bg-elevated text-xs text-textPrimary"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to History
        </Link>
      }
    >
      <div className="max-w-6xl mx-auto space-y-5">
        {isLoading ? (
          <LoadingSkeleton rows={5} />
        ) : isError || !run ? (
          <ErrorState message={(error as Error)?.message || "Run not found"} onRetry={() => refetch()} />
        ) : (
          <>
            {/* Overview Header */}
            <div className="bg-card border border-border rounded-lg p-4 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 text-xs">
              <div>
                <div className="text-textSecondary mb-1">Status</div>
                <StatusBadge status={run.status} pulse={false} />
              </div>
              <div>
                <div className="text-textSecondary mb-1">Run ID</div>
                <div className="flex items-center gap-1.5 font-mono text-textPrimary">
                  <span className="truncate">{run.run_id}</span>
                  <button onClick={() => copyText("run_id", run.run_id)} className="text-textSecondary hover:text-textPrimary">
                    {copiedKey === "run_id" ? <Check className="h-3 w-3 text-success" /> : <Copy className="h-3 w-3" />}
                  </button>
                </div>
              </div>
              <div>
                <div className="text-textSecondary mb-1">Model</div>
                <div className="font-mono text-textPrimary truncate">
                  {run.provider || "—"} / {run.model || "—"}
                </div>
              </div>
              <div>
                <div className="text-textSecondary mb-1">Metrics</div>
                <div className="font-mono text-textPrimary">
                  {run.steps_taken} steps · {formatDurationMs(run.total_latency_ms)} · {formatNumber(run.total_tokens)} tok
                </div>
              </div>
            </div>

            {/* Final Answer */}
            <div className="bg-card border border-border rounded-lg p-4 space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold text-textPrimary">Final Answer</h2>
                {run.final_answer && (
                  <button
                    onClick={() => copyText("answer", run.final_answer)}
                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded border border-border bg-bg hover:bg-elevated text-xs text-textPrimary"
                  >
                    {copiedKey === "answer" ? <Check className="h-3 w-3 text-success" /> : <Copy className="h-3 w-3" />}
                    Copy
                  </button>
                )}
              </div>
              {run.failure_reason && (
                <div className="p-3 rounded border border-error/40 bg-error/10 text-xs text-error">
                  {run.failure_reason}
                </div>
              )}
              <div className="text-xs text-textPrimary whitespace-pre-wrap bg-bg border border-border rounded-md p-3">
                {run.final_answer || "(no final answer recorded)"}
              </div>
              {run.sources.length > 0 && (
                <div className="flex flex-wrap gap-2 pt-1">
                  {run.sources.map((src) => (
                    <a
                      key={src}
                      href={src}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-bg border border-border hover:border-accent text-[11px] font-mono text-accent max-w-xs truncate"
                    >
                      <span className="truncate">{src}</span>
                      <ExternalLink className="h-3 w-3 shrink-0" />
                    </a>
                  ))}
                </div>
              )}
            </div>

            {/* Step-by-Step Timeline */}
            <div className="bg-card border border-border rounded-lg p-4 space-y-3">
              <h2 className="text-sm font-semibold text-textPrimary">
                Step Timeline ({run.steps.length})
              </h2>
              <div className="space-y-3">
                {run.steps.map((s) => (
                  <div key={s.step} className="border border-border rounded-md bg-bg p-3 space-y-2 text-xs">
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-2 font-mono">
                        <span className="text-textSecondary">#{s.step}</span>
                        <span className="text-accent font-medium">{s.tool}</span>
                      </div>
                      <span className="font-mono text-[11px] text-textSecondary">
                        {formatDurationMs(s.latency_ms)} · {s.tokens} tok
                      </span>
                    </div>
                    {s.thought && <p className="text-textPrimary">{s.thought}</p>}
                    <div className="text-[11px] font-mono text-textSecondary truncate">URL: {s.url}</div>
                    <JsonViewer data={s.args} title="Tool Arguments" />
                    <div className="p-2 rounded bg-card border border-border font-mono text-[11px] text-textSecondary whitespace-pre-wrap break-words max-h-40 overflow-y-auto">
                      {s.tool_output}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <JsonViewer data={run} title={`Raw Trace (${formatTimestamp(run.started_at, "absolute")})`} />
          </>
        )}
      </div>
    </AppLayout>
  );
};

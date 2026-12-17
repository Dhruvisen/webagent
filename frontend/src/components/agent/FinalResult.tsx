import React, { useState } from "react";
import { Check, CheckCircle2, Copy, ExternalLink, XCircle } from "lucide-react";
import type { LiveSessionState } from "@/types/agent.types";
import { formatDurationMs, formatNumber } from "@/utils/format";

export const FinalResult: React.FC<{ session: LiveSessionState }> = ({ session }) => {
  const [copied, setCopied] = useState(false);
  const res = session.final_result;
  if (!res) return null;

  const handleCopy = () => {
    navigator.clipboard.writeText(res.final_answer || res.failure_reason || "");
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  return (
    <div
      className={`border rounded-lg p-4 space-y-3 ${
        res.success ? "border-success/40 bg-success/5" : "border-error/40 bg-error/5"
      }`}
    >
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          {res.success ? (
            <CheckCircle2 className="h-4 w-4 text-success" />
          ) : (
            <XCircle className="h-4 w-4 text-error" />
          )}
          <span className="text-sm font-semibold text-textPrimary">
            {res.success ? "Execution Completed" : "Execution Failed"}
          </span>
        </div>

        <button
          onClick={handleCopy}
          className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded border border-border bg-card hover:bg-elevated text-xs text-textPrimary"
        >
          {copied ? <Check className="h-3.5 w-3.5 text-success" /> : <Copy className="h-3.5 w-3.5" />}
          {copied ? "Copied" : "Copy Result"}
        </button>
      </div>

      {res.failure_reason && (
        <div className="text-xs text-error bg-bg/60 border border-error/30 rounded p-2.5">
          {res.failure_reason}
        </div>
      )}

      {res.final_answer && (
        <div className="text-xs text-textPrimary whitespace-pre-wrap leading-relaxed bg-card border border-border rounded-md p-3">
          {res.final_answer}
        </div>
      )}

      {res.sources.length > 0 && (
        <div className="space-y-1.5">
          <div className="text-[11px] font-medium text-textSecondary">Sources ({res.sources.length})</div>
          <div className="flex flex-wrap gap-2">
            {res.sources.map((src) => (
              <a
                key={src}
                href={src}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-card border border-border hover:border-accent text-[11px] font-mono text-accent max-w-xs truncate"
              >
                <span className="truncate">{src}</span>
                <ExternalLink className="h-3 w-3 shrink-0" />
              </a>
            ))}
          </div>
        </div>
      )}

      <div className="flex flex-wrap gap-4 pt-1 text-[11px] text-textSecondary font-mono">
        <span>Steps: {res.steps_taken}</span>
        <span>Duration: {formatDurationMs(res.total_latency_ms)}</span>
        <span>Tokens: {formatNumber(res.total_tokens)}</span>
      </div>
    </div>
  );
};

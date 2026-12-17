import React, { useState } from "react";
import { CheckCircle2, ChevronDown, ChevronRight, Globe, Terminal } from "lucide-react";
import type { TimelineItem } from "@/types/agent.types";
import { formatDurationMs, formatTimestamp } from "@/utils/format";

export const AgentStep: React.FC<{ item: TimelineItem }> = ({ item }) => {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="border border-border rounded-lg bg-card overflow-hidden transition-colors">
      <button
        type="button"
        onClick={() => setExpanded((e) => !e)}
        className="w-full text-left px-3 py-2.5 flex items-start gap-2.5 hover:bg-elevated/40"
      >
        <CheckCircle2 className="h-4 w-4 text-success shrink-0 mt-0.5" />
        <div className="flex-1 min-w-0">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2 min-w-0">
              <span className="text-[11px] font-mono text-textSecondary">#{item.step}</span>
              <span className="text-xs font-mono font-medium text-accent truncate">{item.tool}</span>
            </div>
            <div className="flex items-center gap-2 shrink-0 text-[11px] text-textSecondary font-mono">
              <span>{formatDurationMs(item.latency_ms)}</span>
              {expanded ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
            </div>
          </div>
          {item.thought && (
            <p className="text-xs text-textPrimary mt-1 line-clamp-2">{item.thought}</p>
          )}
          {item.url && item.url !== "about:blank" && (
            <div className="flex items-center gap-1 text-[11px] text-textSecondary mt-1 truncate">
              <Globe className="h-3 w-3 shrink-0" />
              <span className="truncate font-mono">{item.url}</span>
            </div>
          )}
        </div>
      </button>

      {expanded && (
        <div className="border-t border-border bg-bg/70 p-3 space-y-2.5 text-xs">
          <div className="flex items-center justify-between text-[11px] text-textSecondary">
            <span>Timestamp: {formatTimestamp(item.timestamp, "absolute")}</span>
            <span className="font-mono">{item.tokens} tokens</span>
          </div>
          <div>
            <div className="text-[11px] font-medium text-textSecondary mb-1 flex items-center gap-1">
              <Terminal className="h-3 w-3" />
              Arguments
            </div>
            <pre className="p-2 rounded bg-card border border-border font-mono text-[11px] text-textPrimary overflow-x-auto">
              {JSON.stringify(item.args, null, 2)}
            </pre>
          </div>
          <div>
            <div className="text-[11px] font-medium text-textSecondary mb-1">Tool Result</div>
            <pre className="p-2 rounded bg-card border border-border font-mono text-[11px] text-textSecondary whitespace-pre-wrap break-words max-h-48 overflow-y-auto">
              {item.tool_output || "(empty)"}
            </pre>
          </div>
        </div>
      )}
    </div>
  );
};

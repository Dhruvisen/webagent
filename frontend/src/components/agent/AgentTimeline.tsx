import React, { useEffect, useRef, useState } from "react";
import { Loader2, PauseCircle } from "lucide-react";
import { AgentStep } from "@/components/agent/AgentStep";
import type { LiveSessionState } from "@/types/agent.types";

export const AgentTimeline: React.FC<{ session: LiveSessionState }> = ({ session }) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const [autoScroll, setAutoScroll] = useState(true);

  useEffect(() => {
    if (autoScroll && containerRef.current) {
      containerRef.current.scrollTop = containerRef.current.scrollHeight;
    }
  }, [session.timeline.length, session.active_tool, session.status, autoScroll]);

  const handleScroll = () => {
    const el = containerRef.current;
    if (!el) return;
    const nearBottom = el.scrollHeight - el.scrollTop - el.clientHeight < 60;
    setAutoScroll(nearBottom);
  };

  const isPaused =
    session.status === "WAITING_FOR_CONFIRMATION" || session.status === "WAITING_FOR_USER";

  return (
    <div className="flex flex-col h-full bg-card border border-border rounded-lg overflow-hidden">
      <div className="px-3.5 py-2.5 border-b border-border flex items-center justify-between">
        <span className="text-xs font-semibold text-textPrimary">Execution Timeline</span>
        <span className="text-[11px] font-mono text-textSecondary">
          {session.timeline.length} step{session.timeline.length === 1 ? "" : "s"}
        </span>
      </div>

      <div ref={containerRef} onScroll={handleScroll} className="flex-1 overflow-y-auto p-3 space-y-2.5">
        {session.timeline.length === 0 && !session.active_tool && (
          <div className="text-xs text-textSecondary text-center py-8">
            Waiting for first agent observation...
          </div>
        )}

        {session.timeline.map((item) => (
          <AgentStep key={item.id} item={item} />
        ))}

        {session.active_tool && (
          <div className="border border-accent/40 bg-accent/10 rounded-lg p-3 flex items-center gap-2.5 text-xs">
            <Loader2 className="h-4 w-4 text-accent animate-spin shrink-0" />
            <div className="min-w-0">
              <div className="font-mono font-medium text-textPrimary">
                Step #{session.active_tool.step}: {session.active_tool.tool}
              </div>
              <div className="text-[11px] text-textSecondary truncate">
                {JSON.stringify(session.active_tool.args)}
              </div>
            </div>
          </div>
        )}

        {isPaused && (
          <div className="border border-warning/40 bg-warning/10 rounded-lg p-3 flex items-center gap-2.5 text-xs">
            <PauseCircle className="h-4 w-4 text-warning shrink-0" />
            <div>
              <div className="font-medium text-warning">Execution Paused</div>
              <div className="text-[11px] text-textSecondary">
                {session.pause_reason || "Waiting for human interaction"}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

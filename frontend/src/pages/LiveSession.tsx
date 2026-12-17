import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { StopCircle, Wifi } from "lucide-react";
import { AppLayout } from "@/components/layout/AppLayout";
import { EmptyState } from "@/components/common/EmptyState";
import { StatusBadge } from "@/components/common/StatusBadge";
import { AgentMetrics } from "@/components/agent/AgentMetrics";
import { AgentTimeline } from "@/components/agent/AgentTimeline";
import { BrowserPreview } from "@/components/agent/BrowserPreview";
import { FinalResult } from "@/components/agent/FinalResult";
import { ApprovalDialog } from "@/components/approvals/ApprovalDialog";
import { UserInputDialog } from "@/components/approvals/UserInputDialog";
import { useAgentSocket } from "@/hooks/useAgentSocket";
import { useSessionStore } from "@/stores/session.store";
import { formatDurationMs } from "@/utils/format";

export const LiveSession: React.FC = () => {
  const { sessionId } = useParams<{ sessionId: string }>();
  const session = useSessionStore((s) => (sessionId ? s.sessions[sessionId] : undefined));
  const connectionState = useSessionStore((s) => s.connectionState);
  const { sendConfirmation, sendUserReply, cancelSession } = useAgentSocket();
  const [elapsedMs, setElapsedMs] = useState(0);
  const [mobileTab, setMobileTab] = useState<"timeline" | "browser" | "details">("timeline");

  const isActive =
    session?.status === "RUNNING" ||
    session?.status === "STARTING" ||
    session?.status === "WAITING_FOR_CONFIRMATION" ||
    session?.status === "WAITING_FOR_USER";

  useEffect(() => {
    if (!session) return;
    const start = new Date(session.started_at).getTime();
    const update = () => {
      const end = session.completed_at ? new Date(session.completed_at).getTime() : Date.now();
      setElapsedMs(Math.max(0, end - start));
    };
    update();
    if (!isActive) return;
    const id = window.setInterval(update, 1000);
    return () => clearInterval(id);
  }, [session, isActive]);

  if (!session) {
    return (
      <AppLayout title="Live Session" breadcrumb="Sessions / Not Found">
        <EmptyState
          icon={Wifi}
          title="Session not found in active memory"
          description="Live WebSocket sessions are tracked for the current browser tab. Completed runs can be inspected in Execution History."
          action={
            <Link
              to="/history"
              className="px-3 py-1.5 rounded-md text-xs font-medium bg-accent text-white"
            >
              View Execution History
            </Link>
          }
        />
      </AppLayout>
    );
  }

  return (
    <AppLayout
      title={session.task}
      breadcrumb={`Live Session / ${session.session_id}`}
      actions={
        <div className="flex items-center gap-2">
          <span className="hidden sm:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md border border-border bg-card text-[11px] text-textSecondary">
            <span
              className={`h-1.5 w-1.5 rounded-full ${
                connectionState === "connected" || connectionState === "completed"
                  ? "bg-success"
                  : connectionState === "reconnecting"
                  ? "bg-warning animate-pulse"
                  : "bg-error"
              }`}
            />
            {connectionState}
          </span>
          {isActive && (
            <button
              onClick={() => cancelSession(session.session_id)}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium border border-error/40 text-error hover:bg-error/10"
            >
              <StopCircle className="h-3.5 w-3.5" />
              Cancel
            </button>
          )}
        </div>
      }
    >
      <div className="max-w-[1600px] mx-auto space-y-4">
        {/* Execution Header Bar */}
        <div className="bg-card border border-border rounded-lg px-4 py-3 flex flex-wrap items-center justify-between gap-3 text-xs">
          <div className="flex flex-wrap items-center gap-3">
            <StatusBadge status={session.status} />
            <span className="text-textSecondary truncate max-w-md">{session.progress_message}</span>
          </div>
          <div className="font-mono text-textPrimary">Elapsed: {formatDurationMs(elapsedMs)}</div>
        </div>

        {/* Final Result or Error */}
        {session.final_result && <FinalResult session={session} />}
        {session.error && (
          <div className="border border-error/40 bg-error/10 rounded-lg p-4 text-xs text-error">
            <div className="font-semibold mb-1">{session.error.error_code}</div>
            <div>{session.error.message}</div>
          </div>
        )}

        {/* Mobile / Tablet Tabs */}
        <div className="flex lg:hidden border-b border-border gap-2 text-xs">
          {(["timeline", "browser", "details"] as const).map((tab) => (
            <button
              key={tab}
              onClick={() => setMobileTab(tab)}
              className={`px-3 py-2 font-medium capitalize border-b-2 ${
                mobileTab === tab
                  ? "border-accent text-textPrimary"
                  : "border-transparent text-textSecondary"
              }`}
            >
              {tab}
            </button>
          ))}
        </div>

        {/* 3-Panel Execution Workspace */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 lg:h-[calc(100vh-15rem)] min-h-[460px]">
          <div className={`lg:col-span-4 h-full ${mobileTab === "timeline" ? "block" : "hidden lg:block"}`}>
            <AgentTimeline session={session} />
          </div>
          <div className={`lg:col-span-5 h-full ${mobileTab === "browser" ? "block" : "hidden lg:block"}`}>
            <BrowserPreview session={session} />
          </div>
          <div className={`lg:col-span-3 h-full overflow-y-auto ${mobileTab === "details" ? "block" : "hidden lg:block"}`}>
            <AgentMetrics session={session} />
          </div>
        </div>
      </div>

      {/* HITL Modals */}
      {session.pending_confirmation && (
        <ApprovalDialog
          confirmation={session.pending_confirmation}
          currentUrl={session.current_url}
          onApprove={() =>
            sendConfirmation(session.session_id, session.pending_confirmation!.interaction_id, true)
          }
          onReject={() =>
            sendConfirmation(session.session_id, session.pending_confirmation!.interaction_id, false)
          }
        />
      )}

      {session.pending_clarification && (
        <UserInputDialog
          clarification={session.pending_clarification}
          onSubmit={(ans) =>
            sendUserReply(session.session_id, session.pending_clarification!.interaction_id, ans)
          }
          onCancel={() => cancelSession(session.session_id)}
        />
      )}
    </AppLayout>
  );
};

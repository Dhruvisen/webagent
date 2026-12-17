import React, { useEffect, useState } from "react";
import { ShieldAlert } from "lucide-react";
import type { PendingConfirmation } from "@/types/agent.types";

interface ApprovalDialogProps {
  confirmation: PendingConfirmation;
  currentUrl: string;
  onApprove: () => void;
  onReject: () => void;
}

export const ApprovalDialog: React.FC<ApprovalDialogProps> = ({
  confirmation,
  currentUrl,
  onApprove,
  onReject,
}) => {
  const [remaining, setRemaining] = useState(confirmation.timeout_seconds);

  useEffect(() => {
    const id = window.setInterval(() => {
      const elapsed = Math.floor((Date.now() - confirmation.received_at) / 1000);
      setRemaining(Math.max(0, confirmation.timeout_seconds - elapsed));
    }, 1000);
    return () => clearInterval(id);
  }, [confirmation.received_at, confirmation.timeout_seconds]);

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
      <div
        role="dialog"
        aria-modal="true"
        className="w-full max-w-lg bg-card border border-warning/50 rounded-lg shadow-2xl overflow-hidden"
      >
        <div className="px-5 py-4 border-b border-border bg-warning/10 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <ShieldAlert className="h-5 w-5 text-warning" />
            <div>
              <h2 className="text-sm font-semibold text-textPrimary">Agent Approval Required</h2>
              <p className="text-[11px] text-textSecondary">
                The agent is requesting permission to perform a sensitive action.
              </p>
            </div>
          </div>
          <span className="text-xs font-mono px-2 py-0.5 rounded bg-bg border border-border text-warning">
            {remaining}s
          </span>
        </div>

        <div className="p-5 space-y-3 text-xs">
          <div className="p-3 rounded-md bg-bg border border-border space-y-2">
            <div className="flex justify-between gap-2">
              <span className="text-textSecondary">Risk Category</span>
              <span className="font-mono uppercase text-warning font-medium">
                {confirmation.risk_category}
              </span>
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-textSecondary">Website</span>
              <span className="font-mono text-textPrimary truncate max-w-[280px]">{currentUrl}</span>
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-textSecondary">Session ID</span>
              <span className="font-mono text-textSecondary">{confirmation.session_id}</span>
            </div>
          </div>

          <div>
            <div className="text-[11px] font-medium text-textSecondary mb-1">Action Description</div>
            <div className="p-3 rounded-md bg-elevated/60 border border-border text-textPrimary font-mono">
              {confirmation.action_description}
            </div>
          </div>

          <p className="text-[11px] text-textSecondary">{confirmation.reason}</p>
        </div>

        <div className="px-5 py-3.5 border-t border-border bg-elevated/30 flex items-center justify-end gap-2.5">
          <button
            type="button"
            disabled={confirmation.submitted}
            onClick={onReject}
            className="px-3.5 py-1.5 rounded-md text-xs font-medium border border-error/40 text-error hover:bg-error/10 disabled:opacity-50"
          >
            Reject Action
          </button>
          <button
            type="button"
            disabled={confirmation.submitted}
            onClick={onApprove}
            className="px-3.5 py-1.5 rounded-md text-xs font-medium bg-success hover:bg-success/90 text-white disabled:opacity-50"
          >
            {confirmation.submitted ? "Submitting..." : "Approve Action"}
          </button>
        </div>
      </div>
    </div>
  );
};

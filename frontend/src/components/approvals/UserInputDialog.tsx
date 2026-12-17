import React, { useState } from "react";
import { MessageSquare } from "lucide-react";
import type { PendingClarification } from "@/types/agent.types";

interface UserInputDialogProps {
  clarification: PendingClarification;
  onSubmit: (answer: string) => void;
  onCancel: () => void;
}

export const UserInputDialog: React.FC<UserInputDialogProps> = ({
  clarification,
  onSubmit,
  onCancel,
}) => {
  const [answer, setAnswer] = useState("");

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!answer.trim()) return;
    onSubmit(answer.trim());
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
      <form
        onSubmit={handleSubmit}
        role="dialog"
        aria-modal="true"
        className="w-full max-w-lg bg-card border border-accent/50 rounded-lg shadow-2xl overflow-hidden"
      >
        <div className="px-5 py-4 border-b border-border bg-accent/10 flex items-center gap-2.5">
          <MessageSquare className="h-5 w-5 text-accent" />
          <div>
            <h2 className="text-sm font-semibold text-textPrimary">Agent Needs Your Input</h2>
            <p className="text-[11px] text-textSecondary">Provide clarification to resume execution.</p>
          </div>
        </div>

        <div className="p-5 space-y-3 text-xs">
          <div className="p-3 rounded-md bg-bg border border-border text-sm text-textPrimary">
            {clarification.question}
          </div>
          {clarification.context && (
            <p className="text-[11px] text-textSecondary">{clarification.context}</p>
          )}
          <textarea
            value={answer}
            onChange={(e) => setAnswer(e.target.value)}
            rows={3}
            placeholder="Type your answer..."
            className="w-full rounded-md border border-border bg-bg p-2.5 text-xs text-textPrimary focus:outline-none focus:border-accent"
            required
          />
        </div>

        <div className="px-5 py-3.5 border-t border-border bg-elevated/30 flex items-center justify-end gap-2.5">
          <button
            type="button"
            onClick={onCancel}
            className="px-3.5 py-1.5 rounded-md text-xs font-medium border border-error/40 text-error hover:bg-error/10"
          >
            Cancel Execution
          </button>
          <button
            type="submit"
            disabled={clarification.submitted || !answer.trim()}
            className="px-3.5 py-1.5 rounded-md text-xs font-medium bg-accent hover:bg-accent/90 text-white disabled:opacity-50"
          >
            {clarification.submitted ? "Submitting..." : "Submit Answer"}
          </button>
        </div>
      </form>
    </div>
  );
};

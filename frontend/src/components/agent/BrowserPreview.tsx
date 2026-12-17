import React from "react";
import { Globe, Monitor, Lock, Sparkles } from "lucide-react";
import type { LiveSessionState } from "@/types/agent.types";

export const BrowserPreview: React.FC<{ session: LiveSessionState }> = ({ session }) => {
  const isHttps = session.current_url.startsWith("https://");
  const isRunning = session.status === "RUNNING" || session.status === "STARTING";

  return (
    <div className="flex flex-col h-full surface-card rounded-xl overflow-hidden">
      {/* Browser chrome */}
      <div className="px-3.5 py-2.5 border-b border-border bg-elevated/60 flex items-center gap-3">
        <div className="flex items-center gap-1.5 shrink-0">
          <span className="h-2.5 w-2.5 rounded-full bg-error/70" />
          <span className="h-2.5 w-2.5 rounded-full bg-warning/70" />
          <span className="h-2.5 w-2.5 rounded-full bg-success/70" />
        </div>
        <div className="flex-1 flex items-center gap-2 px-3 py-1 rounded-md bg-bg border border-border min-w-0">
          {isHttps ? (
            <Lock className="h-3 w-3 text-success shrink-0" />
          ) : (
            <Globe className="h-3 w-3 text-textSecondary shrink-0" />
          )}
          <span className="text-xs font-mono text-textPrimary truncate">
            {session.current_url || "about:blank"}
          </span>
        </div>
        <span className="text-[10px] font-medium px-2 py-0.5 rounded-md bg-bg border border-border text-textSecondary shrink-0">
          {session.headless ? "Background" : "Visible"}
        </span>
      </div>

      {/* Preview body */}
      <div className="flex-1 flex flex-col items-center justify-center p-6 text-center bg-bg/40 relative overflow-hidden">
        <div
          className={`h-14 w-14 rounded-2xl border flex items-center justify-center mb-4 transition-all ${
            isRunning
              ? "bg-accent/15 border-accent/40 text-accent shadow-[0_0_24px_rgba(124,107,255,0.2)]"
              : "bg-card border-border text-textSecondary"
          }`}
        >
          <Monitor className="h-6 w-6" />
        </div>
        <h3 className="text-sm font-semibold text-textPrimary mb-1">
          {isRunning ? "Agent Navigating Browser" : "Browser Activity Summary"}
        </h3>
        <p className="text-xs text-textSecondary max-w-md mb-5 leading-relaxed">
          {session.headless
            ? "Running silently in the background. Live URL, step, and tool updates stream here in real time."
            : "Running in a visible Chrome window on your machine. Live URL, step, and tool updates stream here in real time."}
        </p>

        <div className="w-full max-w-md surface-card rounded-xl p-3.5 text-left space-y-2.5 text-xs">
          <div className="flex items-center justify-between gap-3">
            <span className="text-textSecondary flex items-center gap-1.5">
              <Sparkles className="h-3.5 w-3.5 text-accent" />
              Current Action
            </span>
            <span className="text-textPrimary font-medium truncate max-w-[230px]">
              {session.progress_message || "Idle"}
            </span>
          </div>
          <div className="flex items-center justify-between gap-3 pt-2 border-t border-border">
            <span className="text-textSecondary">Current Page</span>
            <span className="font-mono text-[11px] text-accent truncate max-w-[230px]">
              {session.current_url || "about:blank"}
            </span>
          </div>
        </div>
      </div>
    </div>
  );
};

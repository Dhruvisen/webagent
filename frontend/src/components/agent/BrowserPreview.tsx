import React from "react";
import { Globe, Monitor, Lock } from "lucide-react";
import type { LiveSessionState } from "@/types/agent.types";

export const BrowserPreview: React.FC<{ session: LiveSessionState }> = ({ session }) => {
  const isHttps = session.current_url.startsWith("https://");

  return (
    <div className="flex flex-col h-full bg-card border border-border rounded-lg overflow-hidden">
      {/* Browser chrome */}
      <div className="px-3 py-2 border-b border-border bg-elevated/50 flex items-center gap-2.5">
        <div className="flex items-center gap-1.5 shrink-0">
          <span className="h-2.5 w-2.5 rounded-full bg-error/60" />
          <span className="h-2.5 w-2.5 rounded-full bg-warning/60" />
          <span className="h-2.5 w-2.5 rounded-full bg-success/60" />
        </div>
        <div className="flex-1 flex items-center gap-2 px-2.5 py-1 rounded bg-bg border border-border min-w-0">
          {isHttps ? (
            <Lock className="h-3 w-3 text-success shrink-0" />
          ) : (
            <Globe className="h-3 w-3 text-textSecondary shrink-0" />
          )}
          <span className="text-xs font-mono text-textPrimary truncate">
            {session.current_url || "about:blank"}
          </span>
        </div>
        <span className="text-[10px] px-2 py-0.5 rounded bg-bg border border-border text-textSecondary shrink-0">
          {session.headless ? "Headless" : "Visible Window"}
        </span>
      </div>

      {/* Preview body */}
      <div className="flex-1 flex flex-col items-center justify-center p-6 text-center bg-bg/50">
        <div className="h-12 w-12 rounded-xl bg-card border border-border flex items-center justify-center mb-3 text-textSecondary">
          <Monitor className="h-6 w-6" />
        </div>
        <h3 className="text-sm font-medium text-textPrimary mb-1">
          Live Browser Preview Not Connected
        </h3>
        <p className="text-xs text-textSecondary max-w-md mb-4">
          {session.headless
            ? "This session is running in headless Chromium. The backend streams structured URL, tool, and step telemetry over WebSockets without screenshot frames."
            : "This session is running in a visible Chromium window on the host machine. The backend streams structured URL, tool, and step telemetry here."}
        </p>
        <div className="w-full max-w-md border border-border rounded-md bg-card p-3 text-left space-y-1.5 text-xs">
          <div className="flex justify-between">
            <span className="text-textSecondary">Current Activity</span>
            <span className="text-textPrimary font-medium truncate max-w-[240px]">
              {session.progress_message || "Idle"}
            </span>
          </div>
          <div className="flex justify-between">
            <span className="text-textSecondary">Active URL</span>
            <span className="font-mono text-[11px] text-accent truncate max-w-[240px]">
              {session.current_url || "about:blank"}
            </span>
          </div>
        </div>
      </div>
    </div>
  );
};

import React from "react";
import { AppLayout } from "@/components/layout/AppLayout";

export const Documentation: React.FC = () => (
  <AppLayout
    title="Documentation"
    subtitle="Quick reference for WebAgent REST & WebSocket contracts."
    breadcrumb="Control Center / Documentation"
  >
    <div className="max-w-4xl mx-auto space-y-5 text-xs">
      <section className="bg-card border border-border rounded-lg p-5 space-y-2">
        <h2 className="text-sm font-semibold text-textPrimary">Starting the Backend</h2>
        <pre className="p-3 rounded bg-bg border border-border font-mono text-textPrimary overflow-x-auto">
          uv run main.py --api --host 0.0.0.0 --port 8000
        </pre>
      </section>

      <section className="bg-card border border-border rounded-lg p-5 space-y-2">
        <h2 className="text-sm font-semibold text-textPrimary">REST Endpoints</h2>
        <ul className="space-y-1.5 font-mono text-textSecondary">
          <li>GET /api/health — Service status, provider, model, session capacity</li>
          <li>GET /api/health/ready — Dependency readiness checks</li>
          <li>GET /api/runs?limit=20&offset=0&status=COMPLETED — Paginated run logs</li>
          <li>GET /api/runs/&#123;run_id&#125; — Full execution trace</li>
          <li>POST /api/runs/&#123;session_id&#125;/cancel — Cooperative session cancellation</li>
        </ul>
      </section>

      <section className="bg-card border border-border rounded-lg p-5 space-y-2">
        <h2 className="text-sm font-semibold text-textPrimary">WebSocket Protocol (WS /ws/agent)</h2>
        <p className="text-textSecondary">
          Events streamed from server: <code className="font-mono text-accent">session_started</code>,{" "}
          <code className="font-mono text-accent">tool_started</code>,{" "}
          <code className="font-mono text-accent">tool_completed</code>,{" "}
          <code className="font-mono text-accent">step</code>,{" "}
          <code className="font-mono text-accent">progress</code>,{" "}
          <code className="font-mono text-accent">confirm_request</code>,{" "}
          <code className="font-mono text-accent">ask_user</code>,{" "}
          <code className="font-mono text-accent">done</code>,{" "}
          <code className="font-mono text-accent">cancelled</code>,{" "}
          <code className="font-mono text-accent">error</code>.
        </p>
      </section>
    </div>
  </AppLayout>
);

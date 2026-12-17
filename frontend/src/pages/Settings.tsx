import React, { useState } from "react";
import { CheckCircle2, RefreshCw, ShieldCheck, XCircle } from "lucide-react";
import { AppLayout } from "@/components/layout/AppLayout";
import { useBackendHealth, useBackendReadiness } from "@/hooks/useRunHistory";
import { API_CONFIG } from "@/services/endpoints";
import { useSettingsStore } from "@/stores/settings.store";

export const Settings: React.FC = () => {
  const { theme, setTheme, timeFormat, setTimeFormat } = useSettingsStore();
  const { data: health, refetch: refetchHealth } = useBackendHealth();
  const { data: ready, refetch: refetchReady } = useBackendReadiness();

  const [apiUrl, setApiUrl] = useState(localStorage.getItem("webagent_api_base_url") || API_CONFIG.baseUrl);
  const [wsUrl, setWsUrl] = useState(localStorage.getItem("webagent_ws_url") || API_CONFIG.wsUrl);
  const [token, setToken] = useState(localStorage.getItem("webagent_api_token") || "");
  const [savedNotice, setSavedNotice] = useState(false);

  const saveConnection = (e: React.FormEvent) => {
    e.preventDefault();
    localStorage.setItem("webagent_api_base_url", apiUrl.trim());
    localStorage.setItem("webagent_ws_url", wsUrl.trim());
    if (token.trim()) localStorage.setItem("webagent_api_token", token.trim());
    else localStorage.removeItem("webagent_api_token");
    setSavedNotice(true);
    refetchHealth();
    refetchReady();
    setTimeout(() => setSavedNotice(false), 2000);
  };

  return (
    <AppLayout
      title="Settings"
      subtitle="Appearance, backend connection, safety policy, and readiness."
      breadcrumb="Control Center / Settings"
    >
      <div className="max-w-4xl mx-auto space-y-5 text-xs">
        {/* General */}
        <section className="bg-card border border-border rounded-lg p-5 space-y-4">
          <h2 className="text-sm font-semibold text-textPrimary">General</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-textSecondary mb-1">Theme</label>
              <select
                value={theme}
                onChange={(e) => setTheme(e.target.value as "dark" | "light")}
                className="w-full rounded-md border border-border bg-bg px-3 py-2 text-textPrimary"
              >
                <option value="dark">Dark (Default)</option>
                <option value="light">Light</option>
              </select>
            </div>
            <div>
              <label className="block text-textSecondary mb-1">Timestamp Display</label>
              <select
                value={timeFormat}
                onChange={(e) => setTimeFormat(e.target.value as "relative" | "absolute")}
                className="w-full rounded-md border border-border bg-bg px-3 py-2 text-textPrimary"
              >
                <option value="relative">Relative (e.g. 2m ago)</option>
                <option value="absolute">Absolute Local Time</option>
              </select>
            </div>
          </div>
        </section>

        {/* Backend Connection */}
        <form onSubmit={saveConnection} className="bg-card border border-border rounded-lg p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-textPrimary">Backend Connection</h2>
            <button
              type="button"
              onClick={() => {
                refetchHealth();
                refetchReady();
              }}
              className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded border border-border bg-bg hover:bg-elevated text-textPrimary"
            >
              <RefreshCw className="h-3 w-3" />
              Test Connection
            </button>
          </div>
          <div className="grid grid-cols-1 gap-3">
            <div>
              <label className="block text-textSecondary mb-1">API Base URL</label>
              <input
                value={apiUrl}
                onChange={(e) => setApiUrl(e.target.value)}
                className="w-full rounded-md border border-border bg-bg px-3 py-2 font-mono text-textPrimary"
              />
            </div>
            <div>
              <label className="block text-textSecondary mb-1">WebSocket URL</label>
              <input
                value={wsUrl}
                onChange={(e) => setWsUrl(e.target.value)}
                className="w-full rounded-md border border-border bg-bg px-3 py-2 font-mono text-textPrimary"
              />
            </div>
            <div>
              <label className="block text-textSecondary mb-1">
                Optional API Bearer Token (if backend `auth_mode: token`)
              </label>
              <input
                type="password"
                value={token}
                onChange={(e) => setToken(e.target.value)}
                placeholder="Leave blank in dev mode"
                className="w-full rounded-md border border-border bg-bg px-3 py-2 font-mono text-textPrimary"
              />
            </div>
          </div>
          <div className="flex items-center gap-3">
            <button
              type="submit"
              className="px-3.5 py-1.5 rounded-md bg-accent hover:bg-accent/90 text-white font-medium"
            >
              Save Connection
            </button>
            {savedNotice && <span className="text-success">Saved & re-checked</span>}
          </div>
        </form>

        {/* Safety */}
        <section className="bg-card border border-border rounded-lg p-5 space-y-3">
          <h2 className="text-sm font-semibold text-textPrimary flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-success" />
            Safety & Privacy
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div className="p-3 rounded bg-bg border border-border flex justify-between">
              <span className="text-textSecondary">Sensitive Action Approval</span>
              <span className="text-success font-medium">Always Ask</span>
            </div>
            <div className="p-3 rounded bg-bg border border-border flex justify-between">
              <span className="text-textSecondary">Private / Local URLs</span>
              <span className="text-success font-medium">Blocked</span>
            </div>
          </div>
        </section>

        {/* Connection Status */}
        <section className="bg-card border border-border rounded-lg p-5 space-y-3">
          <h2 className="text-sm font-semibold text-textPrimary">System Status</h2>
          {ready ? (
            <div className="flex items-center justify-between p-3 rounded bg-bg border border-border">
              <span className="text-textSecondary">WebAgent Backend</span>
              <span className="inline-flex items-center gap-1.5 text-success font-medium">
                <CheckCircle2 className="h-4 w-4" />
                {ready.ready ? "Ready" : "Initializing"}
              </span>
            </div>
          ) : (
            <div className="flex items-center gap-2 text-error">
              <XCircle className="h-4 w-4" />
              Backend unreachable.
            </div>
          )}
        </section>
      </div>
    </AppLayout>
  );
};

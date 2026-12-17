import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Eraser, Eye, EyeOff, Play, Sparkles } from "lucide-react";
import { AppLayout } from "@/components/layout/AppLayout";
import { useAgentSocket } from "@/hooks/useAgentSocket";
import { useBackendHealth } from "@/hooks/useRunHistory";
import { useSessionStore } from "@/stores/session.store";

const EXAMPLE_TASKS = [
  {
    label: "Research solar panels",
    prompt: "Research solar panels (monocrystalline vs polycrystalline) and summarize pros and cons with 3+ source links.",
  },
  {
    label: "Compare tools",
    prompt: "Search for the latest Playwright vs Selenium comparison for browser automation and summarize key differences with sources.",
  },
  {
    label: "Top Hacker News stories",
    prompt: "Open https://news.ycombinator.com and report the top 3 story titles with their URLs.",
  },
  {
    label: "Explain RAG in AI",
    prompt: "Research how Retrieval-Augmented Generation (RAG) works in LLMs and summarize with at least 3 distinct sources.",
  },
  {
    label: "Find vegetarian restaurants",
    prompt: "Find the best vegetarian restaurants in Ahmedabad, compare ratings, and list recommended dishes.",
  },
  {
    label: "Chandrayaan-3 summary",
    prompt: "Open Wikipedia and navigate to the article on Chandrayaan-3 and summarize key mission milestones.",
  },
];

export const NewTask: React.FC = () => {
  const navigate = useNavigate();
  const { data: health } = useBackendHealth();
  const { startTask } = useAgentSocket();
  const activeSessionId = useSessionStore((s) => s.activeSessionId);

  const [task, setTask] = useState("");
  const [headless, setHeadless] = useState<boolean>(false);
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [awaitingSessionNav, setAwaitingSessionNav] = useState(false);

  useEffect(() => {
    if (health) {
      setHeadless(health.headless);
    }
  }, [health]);

  useEffect(() => {
    if (awaitingSessionNav && activeSessionId) {
      setAwaitingSessionNav(false);
      navigate(`/sessions/${activeSessionId}`);
    }
  }, [awaitingSessionNav, activeSessionId, navigate]);

  const handleStart = async (e: React.FormEvent) => {
    e.preventDefault();
    const cleaned = task.trim();
    if (!cleaned) {
      setErrorMsg("Please describe what you want WebAgent to do.");
      return;
    }
    setErrorMsg(null);
    setSubmitting(true);
    setAwaitingSessionNav(true);
    try {
      await startTask({
        task: cleaned,
        headless,
      });
    } catch (err) {
      setAwaitingSessionNav(false);
      setErrorMsg((err as Error).message || "Could not connect to WebAgent backend.");
      setSubmitting(false);
    }
  };

  return (
    <AppLayout
      title="Create New Agent Task"
      subtitle="Tell WebAgent what you want done on the web."
      breadcrumb="Control Center / New Task"
    >
      <div className="max-w-3xl mx-auto space-y-6">
        <form onSubmit={handleStart} className="bg-card border border-border rounded-lg p-5 space-y-5">
          <div>
            <div className="flex items-center justify-between mb-2">
              <label htmlFor="task-input" className="text-xs font-medium text-textPrimary">
                What would you like me to do?
              </label>
              <span className="text-[11px] text-textSecondary">{task.length} / 2000</span>
            </div>
            <textarea
              id="task-input"
              value={task}
              onChange={(e) => setTask(e.target.value)}
              maxLength={2000}
              rows={5}
              placeholder="Example: Research the top 10 AI companies in India, compare their products and create a summary with source links."
              className="w-full rounded-md border border-border bg-bg p-3 text-sm text-textPrimary placeholder:text-textSecondary/60 focus:outline-none focus:border-accent resize-y"
            />
          </div>

          {/* Example Suggestions */}
          <div className="space-y-2">
            <div className="flex items-center gap-1.5 text-xs font-medium text-textSecondary">
              <Sparkles className="h-3.5 w-3.5 text-accent" />
              Try an example
            </div>
            <div className="flex flex-wrap gap-2">
              {EXAMPLE_TASKS.map((ex) => (
                <button
                  key={ex.label}
                  type="button"
                  onClick={() => setTask(ex.prompt)}
                  className="px-2.5 py-1 rounded-md text-xs border border-border bg-elevated/50 hover:bg-elevated text-textSecondary hover:text-textPrimary transition-colors"
                >
                  {ex.label}
                </button>
              ))}
            </div>
          </div>

          {/* Simple Browser Visibility Toggle */}
          <div className="flex items-center justify-between p-3 rounded-md border border-border bg-bg/60 text-xs">
            <div className="flex items-center gap-2.5">
              {headless ? (
                <EyeOff className="h-4 w-4 text-textSecondary" />
              ) : (
                <Eye className="h-4 w-4 text-accent" />
              )}
              <div>
                <div className="font-medium text-textPrimary">Browser Window</div>
                <div className="text-[11px] text-textSecondary">
                  {headless ? "Runs silently in the background" : "Opens Chrome so you can watch it navigate"}
                </div>
              </div>
            </div>
            <div className="flex rounded-md border border-border overflow-hidden bg-card">
              <button
                type="button"
                onClick={() => setHeadless(false)}
                className={`px-3 py-1.5 font-medium transition-colors ${
                  !headless ? "bg-accent text-white" : "text-textSecondary hover:text-textPrimary"
                }`}
              >
                Visible
              </button>
              <button
                type="button"
                onClick={() => setHeadless(true)}
                className={`px-3 py-1.5 font-medium transition-colors ${
                  headless ? "bg-accent text-white" : "text-textSecondary hover:text-textPrimary"
                }`}
              >
                Background
              </button>
            </div>
          </div>

          {errorMsg && (
            <div className="p-3 rounded-md border border-error/40 bg-error/10 text-xs text-error">
              {errorMsg}
            </div>
          )}

          <div className="flex items-center justify-between pt-1">
            <button
              type="button"
              onClick={() => {
                setTask("");
                setErrorMsg(null);
              }}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-md text-xs font-medium border border-border bg-card hover:bg-elevated text-textSecondary hover:text-textPrimary"
            >
              <Eraser className="h-3.5 w-3.5" />
              Clear
            </button>

            <button
              type="submit"
              disabled={submitting || !task.trim()}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-md text-xs font-medium bg-accent hover:bg-accent/90 disabled:opacity-50 text-white transition-colors"
            >
              <Play className="h-3.5 w-3.5" />
              {submitting ? "Starting..." : "Start Agent"}
            </button>
          </div>
        </form>
      </div>
    </AppLayout>
  );
};

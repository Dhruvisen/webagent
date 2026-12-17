import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Compass,
  Eraser,
  Eye,
  EyeOff,
  FileText,
  Globe,
  Play,
  Search,
  Sparkles,
  Utensils,
} from "lucide-react";
import { AppLayout } from "@/components/layout/AppLayout";
import { useAgentSocket } from "@/hooks/useAgentSocket";
import { useBackendHealth } from "@/hooks/useRunHistory";
import { useSessionStore } from "@/stores/session.store";

const EXAMPLE_TASKS = [
  {
    label: "Research solar panels",
    desc: "Compare types with 3+ sources",
    icon: Search,
    prompt: "Research solar panels (monocrystalline vs polycrystalline) and summarize pros and cons with 3+ source links.",
  },
  {
    label: "Compare automation tools",
    desc: "Playwright vs Selenium",
    icon: Compass,
    prompt: "Search for the latest Playwright vs Selenium comparison for browser automation and summarize key differences with sources.",
  },
  {
    label: "Top Hacker News stories",
    desc: "Extract live headlines",
    icon: Globe,
    prompt: "Open https://news.ycombinator.com and report the top 3 story titles with their URLs.",
  },
  {
    label: "Explain RAG in AI",
    desc: "Research & synthesize",
    icon: FileText,
    prompt: "Research how Retrieval-Augmented Generation (RAG) works in LLMs and summarize with at least 3 distinct sources.",
  },
  {
    label: "Vegetarian restaurants",
    desc: "Local places & ratings",
    icon: Utensils,
    prompt: "Find the best vegetarian restaurants in Ahmedabad, compare ratings, and list recommended dishes.",
  },
  {
    label: "Chandrayaan-3 milestones",
    desc: "Wikipedia navigation",
    icon: Sparkles,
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
      await startTask({ task: cleaned, headless });
    } catch (err) {
      setAwaitingSessionNav(false);
      setErrorMsg((err as Error).message || "Could not connect to WebAgent backend.");
      setSubmitting(false);
    }
  };

  return (
    <AppLayout
      title="Create New Agent Task"
      subtitle="Describe what you want WebAgent to accomplish on the web."
      breadcrumb="Control Center / New Task"
    >
      <div className="max-w-4xl mx-auto space-y-6">
        <form onSubmit={handleStart} className="surface-card rounded-xl p-6 space-y-6">
          <div>
            <div className="flex items-center justify-between mb-2">
              <label htmlFor="task-input" className="text-xs font-semibold text-textPrimary">
                What would you like WebAgent to do?
              </label>
              <span className="text-[11px] font-mono text-textSecondary tabular-nums">
                {task.length} / 2000
              </span>
            </div>
            <textarea
              id="task-input"
              value={task}
              onChange={(e) => setTask(e.target.value)}
              maxLength={2000}
              rows={4}
              placeholder="Example: Research the top 10 AI companies in India, compare their products and create a summary with source links."
              className="w-full rounded-xl border border-border bg-bg p-3.5 text-sm text-textPrimary placeholder:text-textSecondary/60 focus:outline-none focus:border-accent focus:ring-1 focus:ring-accent/40 resize-y transition-all"
            />
          </div>

          {/* Rich Example Grid */}
          <div className="space-y-2.5">
            <div className="text-xs font-medium text-textSecondary">Quick-start templates</div>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
              {EXAMPLE_TASKS.map((ex) => {
                const Icon = ex.icon;
                return (
                  <button
                    key={ex.label}
                    type="button"
                    onClick={() => setTask(ex.prompt)}
                    className="text-left p-3 rounded-xl border border-border bg-bg/60 hover:bg-elevated/80 hover:border-accent/40 transition-all group"
                  >
                    <div className="flex items-center gap-2 mb-1">
                      <Icon className="h-3.5 w-3.5 text-accent" />
                      <span className="text-xs font-medium text-textPrimary group-hover:text-white">
                        {ex.label}
                      </span>
                    </div>
                    <p className="text-[11px] text-textSecondary truncate">{ex.desc}</p>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Browser Mode Selector */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <button
              type="button"
              onClick={() => setHeadless(false)}
              className={`p-3.5 rounded-xl border text-left flex items-start gap-3 transition-all ${
                !headless
                  ? "border-accent bg-accent/10"
                  : "border-border bg-bg/50 hover:bg-elevated/50"
              }`}
            >
              <Eye className={`h-4 w-4 mt-0.5 ${!headless ? "text-accent" : "text-textSecondary"}`} />
              <div>
                <div className="text-xs font-semibold text-textPrimary">Visible Browser</div>
                <div className="text-[11px] text-textSecondary mt-0.5">
                  Watch Chrome open and navigate live on your screen
                </div>
              </div>
            </button>

            <button
              type="button"
              onClick={() => setHeadless(true)}
              className={`p-3.5 rounded-xl border text-left flex items-start gap-3 transition-all ${
                headless
                  ? "border-accent bg-accent/10"
                  : "border-border bg-bg/50 hover:bg-elevated/50"
              }`}
            >
              <EyeOff className={`h-4 w-4 mt-0.5 ${headless ? "text-accent" : "text-textSecondary"}`} />
              <div>
                <div className="text-xs font-semibold text-textPrimary">Background Mode</div>
                <div className="text-[11px] text-textSecondary mt-0.5">
                  Run silently in the background without opening a window
                </div>
              </div>
            </button>
          </div>

          {errorMsg && (
            <div className="p-3 rounded-lg border border-error/40 bg-error/10 text-xs text-error">
              {errorMsg}
            </div>
          )}

          <div className="flex items-center justify-between pt-2 border-t border-border">
            <button
              type="button"
              onClick={() => {
                setTask("");
                setErrorMsg(null);
              }}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-medium border border-border bg-bg hover:bg-elevated text-textSecondary hover:text-textPrimary transition-colors"
            >
              <Eraser className="h-3.5 w-3.5" />
              Clear
            </button>

            <button
              type="submit"
              disabled={submitting || !task.trim()}
              className="inline-flex items-center gap-2 px-5 py-2 rounded-lg text-xs font-medium bg-accent hover:bg-accent/90 disabled:opacity-50 text-white shadow-[0_1px_14px_rgba(124,107,255,0.35)] transition-all"
            >
              <Play className="h-3.5 w-3.5" />
              {submitting ? "Starting Agent..." : "Start Agent"}
            </button>
          </div>
        </form>
      </div>
    </AppLayout>
  );
};

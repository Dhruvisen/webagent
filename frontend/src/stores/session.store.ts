import { create } from "zustand";
import type { LiveSessionState, SocketConnectionState, TimelineItem } from "@/types/agent.types";
import type {
  AskUserData,
  ConfirmRequestData,
  DoneEventData,
  ErrorEventData,
  ServerEventEnvelope,
  SessionStartedData,
  StepEventData,
  ToolCompletedData,
  ToolStartedData,
} from "@/types/websocket.types";

interface SessionStore {
  sessions: Record<string, LiveSessionState>;
  activeSessionId: string | null;
  connectionState: SocketConnectionState;
  setConnectionState: (state: SocketConnectionState) => void;
  setActiveSession: (sessionId: string | null) => void;
  handleServerEvent: (event: ServerEventEnvelope, defaultHeadless?: boolean) => void;
  markConfirmationSubmitted: (sessionId: string) => void;
  markClarificationSubmitted: (sessionId: string) => void;
  clearSessions: () => void;
}

export const useSessionStore = create<SessionStore>((set) => ({
  sessions: {},
  activeSessionId: null,
  connectionState: "disconnected",

  setConnectionState: (connectionState) => set({ connectionState }),
  setActiveSession: (activeSessionId) => set({ activeSessionId }),

  markConfirmationSubmitted: (sessionId) =>
    set((state) => {
      const s = state.sessions[sessionId];
      if (!s?.pending_confirmation) return state;
      return {
        sessions: {
          ...state.sessions,
          [sessionId]: {
            ...s,
            pending_confirmation: { ...s.pending_confirmation, submitted: true },
          },
        },
      };
    }),

  markClarificationSubmitted: (sessionId) =>
    set((state) => {
      const s = state.sessions[sessionId];
      if (!s?.pending_clarification) return state;
      return {
        sessions: {
          ...state.sessions,
          [sessionId]: {
            ...s,
            pending_clarification: { ...s.pending_clarification, submitted: true },
          },
        },
      };
    }),

  clearSessions: () => set({ sessions: {}, activeSessionId: null }),

  handleServerEvent: (event, defaultHeadless = false) =>
    set((state) => {
      const sid = event.session_id;
      if (!sid) return state;

      if (event.type === "session_started") {
        const d = event.data as unknown as SessionStartedData;
        const next: LiveSessionState = {
          session_id: sid,
          run_id: d.run_id,
          task: d.task,
          provider: d.provider,
          model: d.model,
          headless: defaultHeadless,
          status: "RUNNING",
          started_at: event.timestamp,
          current_url: "about:blank",
          current_step: 0,
          total_tokens: 0,
          total_latency_ms: 0,
          progress_message: "Session initialized",
          timeline: [],
        };
        return {
          activeSessionId: sid,
          sessions: { ...state.sessions, [sid]: next },
        };
      }

      const existing = state.sessions[sid];
      if (!existing) return state;

      const updated = { ...existing };

      if (event.type === "tool_started") {
        const d = event.data as unknown as ToolStartedData;
        updated.active_tool = { step: d.step, tool: d.tool, args: d.args };
        updated.progress_message = `Running ${d.tool}...`;
      } else if (event.type === "tool_completed") {
        const d = event.data as unknown as ToolCompletedData;
        updated.active_tool = undefined;
        updated.progress_message = `${d.tool} finished (${d.latency_ms.toFixed(0)} ms)`;
      } else if (event.type === "step") {
        const d = event.data as unknown as StepEventData;
        const item: TimelineItem = {
          id: `${sid}-step-${d.step}-${event.sequence}`,
          step: d.step,
          timestamp: event.timestamp,
          url: d.url,
          thought: d.thought,
          tool: d.tool,
          args: d.args,
          tool_output: d.tool_output,
          latency_ms: d.latency_ms,
          tokens: d.tokens,
          status: "completed",
        };
        updated.current_step = d.step;
        updated.current_url = d.url || updated.current_url;
        updated.total_tokens += d.tokens || 0;
        updated.total_latency_ms += d.latency_ms || 0;
        updated.timeline = [...updated.timeline, item];
      } else if (event.type === "progress") {
        const msg = String(event.data?.message || "");
        if (msg) updated.progress_message = msg;
      } else if (event.type === "confirm_request") {
        const d = event.data as unknown as ConfirmRequestData;
        updated.status = "WAITING_FOR_CONFIRMATION";
        updated.pause_reason = d.reason;
        updated.pending_confirmation = {
          ...d,
          session_id: sid,
          received_at: Date.now(),
        };
      } else if (event.type === "ask_user") {
        const d = event.data as unknown as AskUserData;
        updated.status = "WAITING_FOR_USER";
        updated.pause_reason = "Agent needs clarification";
        updated.pending_clarification = {
          ...d,
          session_id: sid,
          received_at: Date.now(),
        };
      } else if (event.type === "session_resumed") {
        updated.status = "RUNNING";
        updated.pause_reason = undefined;
        updated.pending_confirmation = undefined;
        updated.pending_clarification = undefined;
      } else if (event.type === "done") {
        const d = event.data as unknown as DoneEventData;
        updated.status = d.success ? "COMPLETED" : "FAILED";
        updated.completed_at = event.timestamp;
        updated.total_latency_ms = d.total_latency_ms;
        updated.total_tokens = d.total_tokens;
        updated.pending_confirmation = undefined;
        updated.pending_clarification = undefined;
        updated.final_result = {
          success: d.success,
          final_answer: d.final_answer,
          sources: d.sources || [],
          steps_taken: d.steps_taken,
          total_latency_ms: d.total_latency_ms,
          total_tokens: d.total_tokens,
          failure_reason: d.failure_reason,
          log_path: d.log_path,
        };
      } else if (event.type === "cancelled") {
        updated.status = "CANCELLED";
        updated.completed_at = event.timestamp;
        updated.pending_confirmation = undefined;
        updated.pending_clarification = undefined;
        updated.progress_message = "Execution cancelled";
      } else if (event.type === "error") {
        const d = event.data as unknown as ErrorEventData;
        updated.status = "FAILED";
        updated.completed_at = event.timestamp;
        updated.error = {
          error_code: d.error_code,
          message: d.message,
          retryable: d.retryable,
        };
      }

      return {
        sessions: { ...state.sessions, [sid]: updated },
      };
    }),
}));

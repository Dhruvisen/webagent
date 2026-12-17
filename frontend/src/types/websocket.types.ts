export type ClientMessage =
  | {
      type: "start";
      request_id?: string;
      task: string;
      provider?: string;
      model?: string;
      headless?: boolean;
    }
  | {
      type: "confirm_response";
      session_id: string;
      interaction_id: string;
      approved: boolean;
    }
  | {
      type: "user_reply";
      session_id: string;
      interaction_id: string;
      answer: string;
    }
  | {
      type: "cancel";
      session_id: string;
    }
  | {
      type: "ping";
    };

export type ServerEventType =
  | "session_started"
  | "tool_started"
  | "tool_completed"
  | "step"
  | "progress"
  | "confirm_request"
  | "ask_user"
  | "session_paused"
  | "session_resumed"
  | "done"
  | "cancelled"
  | "error"
  | "pong";

export interface ServerEventEnvelope<T = Record<string, unknown>> {
  type: ServerEventType;
  session_id: string;
  sequence: number;
  timestamp: string;
  data: T;
}

export interface SessionStartedData {
  session_id: string;
  run_id: string;
  task: string;
  provider: string;
  model: string;
  status: string;
}

export interface StepEventData {
  step: number;
  url: string;
  thought: string;
  tool: string;
  args: Record<string, unknown>;
  tool_output: string;
  latency_ms: number;
  tokens: number;
}

export interface ToolStartedData {
  step: number;
  tool: string;
  args: Record<string, unknown>;
}

export interface ToolCompletedData {
  step: number;
  tool: string;
  output: string;
  latency_ms: number;
  success: boolean;
}

export interface ConfirmRequestData {
  interaction_id: string;
  action_description: string;
  reason: string;
  risk_category: string;
  timeout_seconds: number;
}

export interface AskUserData {
  interaction_id: string;
  question: string;
  context: string;
  timeout_seconds: number;
}

export interface DoneEventData {
  session_id: string;
  run_id: string;
  success: boolean;
  final_answer: string;
  sources: string[];
  steps_taken: number;
  total_latency_ms: number;
  total_tokens: number;
  failure_reason: string;
  log_path: string;
}

export interface ErrorEventData {
  error_code: string;
  message: string;
  session_id: string;
  retryable: boolean;
}

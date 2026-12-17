export type SessionStatus =
  | "STARTING"
  | "RUNNING"
  | "WAITING_FOR_CONFIRMATION"
  | "WAITING_FOR_USER"
  | "COMPLETED"
  | "FAILED"
  | "CANCELLING"
  | "CANCELLED";

export type SocketConnectionState =
  | "disconnected"
  | "connecting"
  | "connected"
  | "reconnecting"
  | "completed";

export interface TimelineItem {
  id: string;
  step: number;
  timestamp: string;
  url: string;
  thought: string;
  tool: string;
  args: Record<string, unknown>;
  tool_output: string;
  latency_ms: number;
  tokens: number;
  status: "running" | "completed" | "failed" | "waiting";
}

export interface PendingConfirmation {
  interaction_id: string;
  session_id: string;
  action_description: string;
  reason: string;
  risk_category: string;
  timeout_seconds: number;
  received_at: number;
  submitted?: boolean;
}

export interface PendingClarification {
  interaction_id: string;
  session_id: string;
  question: string;
  context: string;
  timeout_seconds: number;
  received_at: number;
  submitted?: boolean;
}

export interface LiveSessionState {
  session_id: string;
  run_id: string;
  task: string;
  provider: string;
  model: string;
  headless: boolean;
  status: SessionStatus;
  started_at: string;
  completed_at?: string;
  current_url: string;
  current_step: number;
  total_tokens: number;
  total_latency_ms: number;
  progress_message: string;
  timeline: TimelineItem[];
  active_tool?: { step: number; tool: string; args: Record<string, unknown> };
  pending_confirmation?: PendingConfirmation;
  pending_clarification?: PendingClarification;
  pause_reason?: string;
  final_result?: {
    success: boolean;
    final_answer: string;
    sources: string[];
    steps_taken: number;
    total_latency_ms: number;
    total_tokens: number;
    failure_reason: string;
    log_path: string;
  };
  error?: {
    error_code: string;
    message: string;
    retryable: boolean;
  };
}

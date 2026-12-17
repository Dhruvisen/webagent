export interface HealthResponse {
  status: string;
  version: string;
  provider: string;
  model: string;
  headless: boolean;
  viewport: string;
  active_sessions: number;
  max_concurrent_sessions: number;
}

export interface ReadinessResponse {
  ready: boolean;
  checks: Record<string, boolean>;
}

export interface RunSummary {
  run_id: string;
  session_id: string;
  task: string;
  status: string;
  success: boolean;
  started_at: string;
  completed_at: string;
  steps_taken: number;
  total_latency_ms: number;
  total_tokens: number;
  failure_reason: string;
}

export interface StepLog {
  step: number;
  url: string;
  thought: string;
  tool: string;
  args: Record<string, unknown>;
  tool_output: string;
  latency_ms: number;
  tokens: number;
  invalid_json_retries?: number;
  blocked_by_safety?: boolean;
}

export interface RunDetail extends RunSummary {
  provider: string;
  model: string;
  final_answer: string;
  sources: string[];
  visited_urls: string[];
  invalid_json_count: number;
  loop_detected: boolean;
  timed_out: boolean;
  steps: StepLog[];
  log_path: string;
}

export interface RunListResponse {
  total: number;
  limit: number;
  offset: number;
  items: RunSummary[];
}

export interface CancelResponse {
  session_id: string;
  status: string;
  message: string;
}

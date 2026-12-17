"""Run history and detail schemas."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class RunSummary(BaseModel):
    run_id: str
    session_id: str = ""
    task: str
    status: str = "COMPLETED"
    success: bool
    started_at: str = ""
    completed_at: str = ""
    steps_taken: int = 0
    total_latency_ms: float = 0.0
    total_tokens: int = 0
    failure_reason: str = ""


class RunDetail(RunSummary):
    provider: str = ""
    model: str = ""
    final_answer: str = ""
    sources: List[str] = Field(default_factory=list)
    visited_urls: List[str] = Field(default_factory=list)
    invalid_json_count: int = 0
    loop_detected: bool = False
    timed_out: bool = False
    steps: List[Dict[str, Any]] = Field(default_factory=list)
    log_path: str = ""

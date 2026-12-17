"""Session lifecycle states and runtime metadata."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class SessionStatus(str, Enum):
    CREATED = "CREATED"
    STARTING = "STARTING"
    RUNNING = "RUNNING"
    WAITING_FOR_CONFIRMATION = "WAITING_FOR_CONFIRMATION"
    WAITING_FOR_USER = "WAITING_FOR_USER"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLING = "CANCELLING"
    CANCELLED = "CANCELLED"


TERMINAL_STATES = {
    SessionStatus.COMPLETED,
    SessionStatus.FAILED,
    SessionStatus.CANCELLED,
}


class SessionMetrics(BaseModel):
    steps_taken: int = 0
    total_latency_ms: float = 0.0
    total_tokens: int = 0
    llm_requests: int = 0
    invalid_json_retries: int = 0
    confirmation_requests: int = 0
    approved_actions: int = 0
    rejected_actions: int = 0
    clarification_requests: int = 0
    interaction_timeouts: int = 0


class SessionInfo(BaseModel):
    session_id: str
    run_id: str = ""
    task: str
    provider: str
    model: str
    headless: bool
    status: SessionStatus = SessionStatus.CREATED
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None
    owner_id: str = "default"
    metrics: SessionMetrics = Field(default_factory=SessionMetrics)

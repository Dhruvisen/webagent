"""REST API request and response schemas."""

from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field

from backend.models.run import RunSummary


class HealthResponse(BaseModel):
    status: str = "ok"
    version: str
    provider: str
    model: str
    headless: bool
    viewport: str
    active_sessions: int
    max_concurrent_sessions: int


class ReadinessResponse(BaseModel):
    ready: bool
    checks: dict[str, bool] = Field(default_factory=dict)


class RunListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: List[RunSummary]


class CancelResponse(BaseModel):
    session_id: str
    status: str
    message: str

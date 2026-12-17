"""Typed Pydantic v2 WebSocket protocol schemas (Client <-> Server)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional, Union

from pydantic import BaseModel, Field


# ----------------------------------------------------------------------
# Client -> Server Messages
# ----------------------------------------------------------------------
class StartTaskMessage(BaseModel):
    type: Literal["start"] = "start"
    request_id: Optional[str] = None
    task: str = Field(..., min_length=1, max_length=2000)
    provider: Optional[str] = None
    model: Optional[str] = None
    headless: Optional[bool] = None


class ConfirmResponseMessage(BaseModel):
    type: Literal["confirm_response"] = "confirm_response"
    session_id: str = Field(..., min_length=1)
    interaction_id: str = Field(..., min_length=1)
    approved: bool


class UserReplyMessage(BaseModel):
    type: Literal["user_reply"] = "user_reply"
    session_id: str = Field(..., min_length=1)
    interaction_id: str = Field(..., min_length=1)
    answer: str = Field(..., max_length=2000)


class CancelMessage(BaseModel):
    type: Literal["cancel"] = "cancel"
    session_id: str = Field(..., min_length=1)


class PingMessage(BaseModel):
    type: Literal["ping"] = "ping"


ClientMessage = Union[
    StartTaskMessage,
    ConfirmResponseMessage,
    UserReplyMessage,
    CancelMessage,
    PingMessage,
]


# ----------------------------------------------------------------------
# Server -> Client Event Envelope
# ----------------------------------------------------------------------
class ServerEvent(BaseModel):
    type: str
    session_id: str = ""
    sequence: int = 0
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    data: Dict[str, Any] = Field(default_factory=dict)

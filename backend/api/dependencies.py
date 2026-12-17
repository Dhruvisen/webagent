"""FastAPI dependency injection and pluggable authentication."""

from __future__ import annotations

import hmac
import os
from typing import Optional

from fastapi import Header, HTTPException, Query, Request, WebSocket

from backend.core.config import AppSettings
from backend.services.agent_service import AgentService
from backend.services.session_manager import SessionManager


def get_settings(request: Request) -> AppSettings:
    return request.app.state.settings


def get_session_manager(request: Request) -> SessionManager:
    return request.app.state.session_manager


def get_agent_service(request: Request) -> AgentService:
    return request.app.state.agent_service


def _verify_token(settings: AppSettings, token: Optional[str]) -> str:
    """Validate API token when auth_mode == 'token'; allow local dev mode explicitly."""
    if settings.api.auth_mode == "dev":
        return "dev-user"
    expected = os.getenv("WEBAGENT_API_TOKEN", "")
    if not expected or not token or not hmac.compare_digest(token, expected):
        raise HTTPException(status_code=401, detail="Invalid or missing API token.")
    return "authenticated-user"


def require_rest_auth(
    request: Request,
    authorization: Optional[str] = Header(default=None),
) -> str:
    settings: AppSettings = request.app.state.settings
    token = None
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
    return _verify_token(settings, token)


def verify_ws_auth(
    websocket: WebSocket,
    token: Optional[str] = Query(default=None),
) -> Optional[str]:
    """Validate WebSocket authentication before admitting a session."""
    settings: AppSettings = websocket.app.state.settings
    if settings.api.auth_mode == "dev":
        return "dev-user"
    auth_header = websocket.headers.get("authorization", "")
    bearer = auth_header[7:].strip() if auth_header.lower().startswith("bearer ") else None
    candidate = token or bearer
    expected = os.getenv("WEBAGENT_API_TOKEN", "")
    if not expected or not candidate or not hmac.compare_digest(candidate, expected):
        return None
    return "authenticated-user"

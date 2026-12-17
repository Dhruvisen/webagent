"""Bidirectional WebSocket handler for WS /ws/agent."""

from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from backend.api.dependencies import verify_ws_auth
from backend.api.websocket.connection_manager import ConnectionManager
from backend.api.websocket.protocol import parse_client_message
from backend.core.config import AppSettings
from backend.core.exceptions import WebAgentPlatformError
from backend.models.websocket_schemas import (
    CancelMessage,
    ConfirmResponseMessage,
    PingMessage,
    ServerEvent,
    StartTaskMessage,
    UserReplyMessage,
)
from backend.services.agent_service import AgentService
from backend.services.event_publisher import EventPublisher
from backend.services.session_manager import SessionManager

router = APIRouter(tags=["websocket"])


async def _send_error(websocket: WebSocket, code: str, message: str, session_id: str = "", retryable: bool = False) -> None:
    evt = ServerEvent(
        type="error",
        session_id=session_id,
        sequence=0,
        timestamp=datetime.now(timezone.utc).isoformat(),
        data={"error_code": code, "message": message, "session_id": session_id, "retryable": retryable},
    )
    await websocket.send_text(evt.model_dump_json())


@router.websocket("/ws/agent")
async def agent_websocket(websocket: WebSocket) -> None:
    """Handle real-time WebAgent execution, step streaming, and HITL interactions."""
    settings: AppSettings = websocket.app.state.settings
    session_manager: SessionManager = websocket.app.state.session_manager
    agent_service: AgentService = websocket.app.state.agent_service
    conn_mgr: ConnectionManager = websocket.app.state.connection_manager

    user_id = verify_ws_auth(websocket)
    if user_id is None:
        await websocket.close(code=1008, reason="Unauthorized")
        return

    await conn_mgr.connect(websocket)
    active_session_id: Optional[str] = None
    sender_task: Optional[asyncio.Task[None]] = None

    async def forward_events(publisher: EventPublisher) -> None:
        try:
            while True:
                evt = await publisher.next_event()
                if evt is None:
                    break
                await websocket.send_text(evt.model_dump_json())
        except Exception:
            pass

    try:
        while True:
            raw_text = await websocket.receive_text()
            try:
                msg = parse_client_message(raw_text, max_bytes=settings.api.max_ws_message_bytes)
            except WebAgentPlatformError as exc:
                await _send_error(websocket, exc.code, exc.message, session_id=active_session_id or "", retryable=exc.retryable)
                continue

            if isinstance(msg, PingMessage):
                pong = ServerEvent(
                    type="pong",
                    session_id=active_session_id or "",
                    sequence=0,
                    data={"status": "alive"},
                )
                await websocket.send_text(pong.model_dump_json())
                continue

            if isinstance(msg, StartTaskMessage):
                if active_session_id is not None:
                    await _send_error(
                        websocket,
                        "DUPLICATE_SESSION",
                        "This WebSocket already has an active session.",
                        session_id=active_session_id,
                    )
                    continue

                loop = asyncio.get_running_loop()
                sid = f"sess_{uuid.uuid4().hex[:12]}"
                publisher = EventPublisher(
                    session_id=sid,
                    loop=loop,
                    max_queue_size=settings.api.event_queue_size,
                )
                try:
                    managed = agent_service.start_session(
                        task=msg.task,
                        publisher=publisher,
                        provider=msg.provider,
                        model=msg.model,
                        headless=msg.headless,
                        session_id=sid,
                        owner_id=user_id,
                    )
                    active_session_id = managed.info.session_id
                    conn_mgr.bind_session(active_session_id, websocket)
                    sender_task = asyncio.create_task(forward_events(publisher))
                except WebAgentPlatformError as exc:
                    await _send_error(websocket, exc.code, exc.message, retryable=exc.retryable)
                continue

            if isinstance(msg, ConfirmResponseMessage):
                if not active_session_id or msg.session_id != active_session_id:
                    await _send_error(websocket, "FORBIDDEN_SESSION", "Cannot approve another session's action.")
                    continue
                ok = session_manager.hitl.submit_confirmation(msg.session_id, msg.interaction_id, msg.approved)
                if not ok:
                    await _send_error(
                        websocket,
                        "INVALID_INTERACTION",
                        "No matching pending confirmation for interaction_id.",
                        session_id=active_session_id,
                    )
                continue

            if isinstance(msg, UserReplyMessage):
                if not active_session_id or msg.session_id != active_session_id:
                    await _send_error(websocket, "FORBIDDEN_SESSION", "Cannot reply to another session's prompt.")
                    continue
                ok = session_manager.hitl.submit_user_reply(msg.session_id, msg.interaction_id, msg.answer)
                if not ok:
                    await _send_error(
                        websocket,
                        "INVALID_INTERACTION",
                        "No matching pending clarification for interaction_id.",
                        session_id=active_session_id,
                    )
                continue

            if isinstance(msg, CancelMessage):
                if not active_session_id or msg.session_id != active_session_id:
                    await _send_error(websocket, "FORBIDDEN_SESSION", "Cannot cancel another session.")
                    continue
                session_manager.cancel_session(active_session_id)
                continue

    except WebSocketDisconnect:
        if active_session_id:
            if settings.api.disconnect_policy == "cancel":
                try:
                    session_manager.cancel_session(active_session_id)
                except Exception:
                    pass
            else:
                # Even if continuing, deny any pending HITL wait on disconnect
                session_manager.hitl.cancel_pending(active_session_id)
    finally:
        if active_session_id:
            conn_mgr.unbind_session(active_session_id)
        if sender_task and not sender_task.done():
            sender_task.cancel()

"""WebSocket connection registry and session ownership tracking."""

from __future__ import annotations

import threading
from typing import Dict, Optional

from fastapi import WebSocket


class ConnectionManager:
    """Tracks active WebSocket connections mapped to session IDs."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._connections: Dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()

    def bind_session(self, session_id: str, websocket: WebSocket) -> None:
        with self._lock:
            self._connections[session_id] = websocket

    def unbind_session(self, session_id: str) -> None:
        with self._lock:
            self._connections.pop(session_id, None)

    def get_socket(self, session_id: str) -> Optional[WebSocket]:
        with self._lock:
            return self._connections.get(session_id)

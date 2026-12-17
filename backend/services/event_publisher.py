"""Thread-safe event publisher bridging worker threads to asyncio WebSocket queues."""

from __future__ import annotations

import asyncio
import queue
import re
import threading
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from backend.models.websocket_schemas import ServerEvent


_SECRET_PATTERN = re.compile(r"(nvapi-|sk-|gsk_)[A-Za-z0-9_\-]{8,}")


def sanitize_text(text: str, max_len: int = 1200) -> str:
    """Redact potential API keys/tokens and bound output length."""
    if not text:
        return ""
    cleaned = _SECRET_PATTERN.sub("[REDACTED_TOKEN]", str(text))
    if len(cleaned) > max_len:
        return cleaned[:max_len].rstrip() + "...[truncated]"
    return cleaned


def sanitize_args(args: Dict[str, Any]) -> Dict[str, Any]:
    """Return a sanitized shallow copy of tool arguments."""
    safe: Dict[str, Any] = {}
    for k, v in (args or {}).items():
        if any(s in str(k).lower() for s in ("password", "secret", "token", "key")):
            safe[k] = "[REDACTED]"
        elif isinstance(v, str):
            safe[k] = sanitize_text(v, max_len=400)
        else:
            safe[k] = v
    return safe


class EventPublisher:
    """Bridges synchronous worker-thread callbacks into a bounded asyncio.Queue."""

    def __init__(
        self,
        session_id: str,
        loop: Optional[asyncio.AbstractEventLoop] = None,
        max_queue_size: int = 500,
    ) -> None:
        self.session_id = session_id
        self._loop = loop
        self._async_queue: Optional[asyncio.Queue[Optional[ServerEvent]]] = (
            asyncio.Queue(maxsize=max_queue_size) if loop is not None else None
        )
        self._sync_queue: queue.Queue[Optional[ServerEvent]] = queue.Queue(maxsize=max_queue_size)
        self._seq = 0
        self._seq_lock = threading.Lock()
        self._closed = False

    def emit(self, event_type: str, data: Optional[Dict[str, Any]] = None) -> ServerEvent:
        """Emit a typed ServerEvent from any thread."""
        with self._seq_lock:
            self._seq += 1
            seq = self._seq

        event = ServerEvent(
            type=event_type,
            session_id=self.session_id,
            sequence=seq,
            timestamp=datetime.now(timezone.utc).isoformat(),
            data=data or {},
        )
        self._enqueue(event)
        return event

    def close(self) -> None:
        """Signal end-of-stream to consumers (idempotent)."""
        if self._closed:
            return
        self._closed = True
        self._enqueue(None)

    def _enqueue(self, item: Optional[ServerEvent]) -> None:
        try:
            self._sync_queue.put_nowait(item)
        except queue.Full:
            pass

        if self._loop is not None and self._async_queue is not None:
            try:
                self._loop.call_soon_threadsafe(self._put_async_nowait, item)
            except RuntimeError:
                # Event loop already closed during shutdown
                pass

    def _put_async_nowait(self, item: Optional[ServerEvent]) -> None:
        if self._async_queue is None:
            return
        try:
            self._async_queue.put_nowait(item)
        except asyncio.QueueFull:
            # Drop oldest non-terminal event under backpressure
            try:
                self._async_queue.get_nowait()
                self._async_queue.put_nowait(item)
            except Exception:
                pass

    async def next_event(self, timeout: Optional[float] = None) -> Optional[ServerEvent]:
        """Await the next ServerEvent on the asyncio event loop."""
        if self._async_queue is None:
            return None
        if timeout is None:
            return await self._async_queue.get()
        return await asyncio.wait_for(self._async_queue.get(), timeout=timeout)

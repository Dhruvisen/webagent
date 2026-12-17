"""Session lifecycle management, concurrency limits, and cleanup."""

from __future__ import annotations

import threading
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from backend.core.exceptions import (
    DuplicateSessionError,
    SessionLimitError,
    SessionNotFoundError,
)
from backend.models.session import SessionInfo, SessionMetrics, SessionStatus, TERMINAL_STATES
from backend.services.event_publisher import EventPublisher
from backend.services.hitl_manager import HITLManager


@dataclass
class ManagedSession:
    """Internal runtime state for a single isolated agent session."""

    info: SessionInfo
    publisher: EventPublisher
    cancel_event: threading.Event = field(default_factory=threading.Event)
    worker_thread: Optional[threading.Thread] = None
    cleaned_up: bool = False


class SessionManager:
    """Thread-safe in-memory session registry with concurrency & retention controls."""

    def __init__(
        self,
        max_concurrent_sessions: int = 3,
        retention_seconds: int = 3600,
        hitl_manager: Optional[HITLManager] = None,
    ) -> None:
        self.max_concurrent_sessions = max_concurrent_sessions
        self.retention_seconds = retention_seconds
        self.hitl = hitl_manager or HITLManager()
        self._lock = threading.Lock()
        self._sessions: Dict[str, ManagedSession] = {}

    def active_count(self) -> int:
        with self._lock:
            return sum(1 for s in self._sessions.values() if s.info.status not in TERMINAL_STATES)

    def create_session(
        self,
        task: str,
        provider: str,
        model: str,
        headless: bool,
        publisher: EventPublisher,
        session_id: Optional[str] = None,
        owner_id: str = "default",
    ) -> ManagedSession:
        """Admit a new session if capacity allows and ID is unique."""
        self.purge_expired()
        sid = session_id or f"sess_{uuid.uuid4().hex[:12]}"
        run_id = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_") + uuid.uuid4().hex[:6]

        with self._lock:
            if sid in self._sessions:
                raise DuplicateSessionError(sid)
            active = sum(1 for s in self._sessions.values() if s.info.status not in TERMINAL_STATES)
            if active >= self.max_concurrent_sessions:
                raise SessionLimitError(
                    f"Maximum concurrent sessions ({self.max_concurrent_sessions}) reached. Try again later."
                )

            info = SessionInfo(
                session_id=sid,
                run_id=run_id,
                task=task,
                provider=provider,
                model=model,
                headless=headless,
                status=SessionStatus.CREATED,
                owner_id=owner_id,
            )
            managed = ManagedSession(info=info, publisher=publisher)
            self._sessions[sid] = managed
            return managed

    def get_session(self, session_id: str) -> ManagedSession:
        with self._lock:
            sess = self._sessions.get(session_id)
            if not sess:
                raise SessionNotFoundError(session_id)
            return sess

    def update_status(self, session_id: str, status: SessionStatus) -> None:
        with self._lock:
            sess = self._sessions.get(session_id)
            if not sess:
                return
            sess.info.status = status
            if status in TERMINAL_STATES and sess.info.completed_at is None:
                sess.info.completed_at = datetime.now(timezone.utc)

    def cancel_session(self, session_id: str) -> ManagedSession:
        """Request cooperative cancellation and unblock any pending HITL waits."""
        sess = self.get_session(session_id)
        with self._lock:
            if sess.info.status not in TERMINAL_STATES:
                sess.info.status = SessionStatus.CANCELLING
            sess.cancel_event.set()
        self.hitl.cancel_pending(session_id)
        return sess

    def cleanup_session(self, session_id: str) -> None:
        """Idempotently release HITL waits and close the event stream."""
        with self._lock:
            sess = self._sessions.get(session_id)
            if not sess or sess.cleaned_up:
                return
            sess.cleaned_up = True
        self.hitl.cancel_pending(session_id)
        sess.publisher.close()

    def purge_expired(self) -> int:
        """Remove terminal sessions older than ``retention_seconds``."""
        now = datetime.now(timezone.utc)
        removed = 0
        with self._lock:
            to_delete = [
                sid
                for sid, sess in self._sessions.items()
                if sess.info.status in TERMINAL_STATES
                and sess.info.completed_at is not None
                and (now - sess.info.completed_at).total_seconds() > self.retention_seconds
            ]
            for sid in to_delete:
                self._sessions.pop(sid, None)
                removed += 1
        return removed

    def list_sessions(self) -> List[SessionInfo]:
        with self._lock:
            return [s.info.model_copy() for s in self._sessions.values()]

    def shutdown_all(self, join_timeout: float = 5.0) -> None:
        """Cancel all active sessions and join worker threads on server shutdown."""
        with self._lock:
            sids = list(self._sessions.keys())
        for sid in sids:
            try:
                sess = self.cancel_session(sid)
                if sess.worker_thread and sess.worker_thread.is_alive():
                    sess.worker_thread.join(timeout=join_timeout)
                self.cleanup_session(sid)
            except Exception:
                continue

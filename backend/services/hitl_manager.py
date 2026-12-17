"""Human-in-the-loop (HITL) interaction manager for confirmations and user clarifications."""

from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Optional


@dataclass
class PendingInteraction:
    """Represents one active HITL wait point inside a worker thread."""

    interaction_id: str
    session_id: str
    kind: str  # "confirm" or "ask_user"
    event: threading.Event = field(default_factory=threading.Event)
    approved: Optional[bool] = None
    answer: Optional[str] = None
    resolved: bool = False
    cancelled: bool = False


class HITLManager:
    """Coordinates thread-safe, session-scoped HITL pauses and approvals."""

    def __init__(self, default_timeout: int = 120) -> None:
        self.default_timeout = default_timeout
        self._lock = threading.Lock()
        self._pending: Dict[str, PendingInteraction] = {}
        self.metrics: Dict[str, int] = {
            "confirmation_requests": 0,
            "approved_actions": 0,
            "rejected_actions": 0,
            "clarification_requests": 0,
            "interaction_timeouts": 0,
        }

    def request_confirmation(
        self,
        session_id: str,
        description: str,
        risk_category: str,
        emit_event: Callable[[str, Dict[str, Any]], None],
        timeout: Optional[int] = None,
    ) -> bool:
        """Pause worker thread, emit confirm_request, and wait for approval.

        Defaults to False (deny) on timeout, disconnect, or cancellation.
        """
        wait_sec = timeout or self.default_timeout
        interaction_id = f"int_{uuid.uuid4().hex[:10]}"
        pending = PendingInteraction(
            interaction_id=interaction_id,
            session_id=session_id,
            kind="confirm",
        )

        with self._lock:
            self._pending[session_id] = pending
            self.metrics["confirmation_requests"] += 1

        emit_event(
            "confirm_request",
            {
                "interaction_id": interaction_id,
                "action_description": description,
                "reason": f"Sensitive action requires confirmation ({risk_category}).",
                "risk_category": risk_category,
                "timeout_seconds": wait_sec,
            },
        )
        emit_event("session_paused", {"session_id": session_id, "reason": "waiting_for_confirmation"})

        signaled = pending.event.wait(timeout=wait_sec)
        with self._lock:
            self._pending.pop(session_id, None)
            if not signaled or pending.cancelled or pending.approved is None:
                if not signaled:
                    self.metrics["interaction_timeouts"] += 1
                self.metrics["rejected_actions"] += 1
                approved = False
            else:
                approved = bool(pending.approved)
                if approved:
                    self.metrics["approved_actions"] += 1
                else:
                    self.metrics["rejected_actions"] += 1

        emit_event("session_resumed", {"session_id": session_id, "interaction_type": "confirm"})
        return approved

    def request_user_input(
        self,
        session_id: str,
        question: str,
        emit_event: Callable[[str, Dict[str, Any]], None],
        context: Optional[str] = None,
        timeout: Optional[int] = None,
    ) -> str:
        """Pause worker thread, emit ask_user, and wait for user's answer."""
        wait_sec = timeout or self.default_timeout
        interaction_id = f"int_{uuid.uuid4().hex[:10]}"
        pending = PendingInteraction(
            interaction_id=interaction_id,
            session_id=session_id,
            kind="ask_user",
        )

        with self._lock:
            self._pending[session_id] = pending
            self.metrics["clarification_requests"] += 1

        emit_event(
            "ask_user",
            {
                "interaction_id": interaction_id,
                "question": question,
                "context": context or "",
                "timeout_seconds": wait_sec,
            },
        )
        emit_event("session_paused", {"session_id": session_id, "reason": "waiting_for_user"})

        signaled = pending.event.wait(timeout=wait_sec)
        with self._lock:
            self._pending.pop(session_id, None)
            if not signaled:
                self.metrics["interaction_timeouts"] += 1
                answer = "User did not respond before timeout; proceed with best judgment."
            elif pending.cancelled:
                answer = "Interaction cancelled."
            else:
                answer = pending.answer or ""

        emit_event("session_resumed", {"session_id": session_id, "interaction_type": "ask_user"})
        return answer

    def submit_confirmation(self, session_id: str, interaction_id: str, approved: bool) -> bool:
        """Validate and resolve a pending confirmation for ``session_id``."""
        with self._lock:
            pending = self._pending.get(session_id)
            if not pending or pending.kind != "confirm":
                return False
            if pending.resolved or pending.interaction_id != interaction_id:
                return False
            pending.approved = bool(approved)
            pending.resolved = True
            pending.event.set()
            return True

    def submit_user_reply(self, session_id: str, interaction_id: str, answer: str) -> bool:
        """Validate and resolve a pending user clarification for ``session_id``."""
        with self._lock:
            pending = self._pending.get(session_id)
            if not pending or pending.kind != "ask_user":
                return False
            if pending.resolved or pending.interaction_id != interaction_id:
                return False
            pending.answer = answer
            pending.resolved = True
            pending.event.set()
            return True

    def cancel_pending(self, session_id: str) -> None:
        """Unblock any pending HITL wait for ``session_id`` with deny/cancel."""
        with self._lock:
            pending = self._pending.get(session_id)
            if pending and not pending.resolved:
                pending.cancelled = True
                pending.approved = False
                pending.resolved = True
                pending.event.set()

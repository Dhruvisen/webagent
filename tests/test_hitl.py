"""Unit tests for HITLManager confirmation, ask_user, timeouts, and security checks."""

from __future__ import annotations

import threading
import time
from typing import Any, Dict, List

from backend.services.hitl_manager import HITLManager


def test_hitl_confirm_approve_and_reject_stale() -> None:
    mgr = HITLManager(default_timeout=5)
    events: List[tuple[str, Dict[str, Any]]] = []
    result_holder: Dict[str, bool] = {}

    def worker() -> None:
        result_holder["approved"] = mgr.request_confirmation(
            session_id="s1",
            description="Click Checkout",
            risk_category="purchase",
            emit_event=lambda t, d: events.append((t, d)),
        )

    t = threading.Thread(target=worker)
    t.start()
    time.sleep(0.05)

    req_data = next(d for typ, d in events if typ == "confirm_request")
    iid = req_data["interaction_id"]

    # Wrong session cannot approve
    assert mgr.submit_confirmation("other_session", iid, True) is False
    # Wrong interaction_id rejected
    assert mgr.submit_confirmation("s1", "wrong_id", True) is False
    # Valid approval succeeds
    assert mgr.submit_confirmation("s1", iid, True) is True
    # Duplicate approval rejected
    assert mgr.submit_confirmation("s1", iid, False) is False

    t.join(timeout=2)
    assert result_holder["approved"] is True


def test_hitl_timeout_defaults_to_deny() -> None:
    mgr = HITLManager(default_timeout=1)
    approved = mgr.request_confirmation(
        session_id="s2",
        description="Delete account",
        risk_category="deletion",
        emit_event=lambda _t, _d: None,
        timeout=0.1,  # type: ignore[arg-type]
    )
    assert approved is False
    assert mgr.metrics["interaction_timeouts"] == 1
    assert mgr.metrics["rejected_actions"] == 1


def test_hitl_ask_user_and_cancel_pending() -> None:
    mgr = HITLManager(default_timeout=5)
    ans_holder: Dict[str, str] = {}

    def worker() -> None:
        ans_holder["ans"] = mgr.request_user_input(
            session_id="s3",
            question="Diet?",
            emit_event=lambda _t, _d: None,
        )

    t = threading.Thread(target=worker)
    t.start()
    time.sleep(0.05)
    mgr.cancel_pending("s3")
    t.join(timeout=2)
    assert ans_holder["ans"] == "Interaction cancelled."

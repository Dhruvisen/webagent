"""Unit tests for SessionManager lifecycle, capacity limits, and retention cleanup."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from backend.core.exceptions import DuplicateSessionError, SessionLimitError, SessionNotFoundError
from backend.models.session import SessionStatus
from backend.services.event_publisher import EventPublisher
from backend.services.session_manager import SessionManager


def test_session_manager_limits_and_duplicates() -> None:
    mgr = SessionManager(max_concurrent_sessions=2, retention_seconds=60)
    s1 = mgr.create_session("t1", "nvidia", "m", True, EventPublisher("s1"), session_id="s1")
    s2 = mgr.create_session("t2", "nvidia", "m", True, EventPublisher("s2"), session_id="s2")
    assert mgr.active_count() == 2

    with pytest.raises(DuplicateSessionError):
        mgr.create_session("t1", "nvidia", "m", True, EventPublisher("s1"), session_id="s1")

    with pytest.raises(SessionLimitError):
        mgr.create_session("t3", "nvidia", "m", True, EventPublisher("s3"), session_id="s3")

    mgr.update_status(s1.info.session_id, SessionStatus.COMPLETED)
    assert mgr.active_count() == 1

    # Now a new session can be admitted
    s3 = mgr.create_session("t3", "nvidia", "m", True, EventPublisher("s3"), session_id="s3")
    assert s3.info.session_id == "s3"
    assert mgr.get_session(s2.info.session_id).info.task == "t2"


def test_session_manager_purge_expired() -> None:
    mgr = SessionManager(max_concurrent_sessions=2, retention_seconds=10)
    s1 = mgr.create_session("t1", "nvidia", "m", True, EventPublisher("s1"), session_id="s1")
    mgr.update_status("s1", SessionStatus.COMPLETED)
    s1.info.completed_at = datetime.now(timezone.utc) - timedelta(seconds=30)

    removed = mgr.purge_expired()
    assert removed == 1
    with pytest.raises(SessionNotFoundError):
        mgr.get_session("s1")

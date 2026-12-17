"""Unit tests for AgentService."""

from __future__ import annotations

import os
from typing import Any

from backend.agent.agent import AgentRunResult
from backend.core.config import APIConfig, AppSettings
from backend.models.session import SessionStatus
from backend.services.agent_service import AgentService
from backend.services.event_publisher import EventPublisher
from backend.services.session_manager import SessionManager


class QuickAgent:
    def __init__(self, **kwargs: Any) -> None:
        self.sid = kwargs.get("session_id", "")

    def run(self, task: str, run_id: str = "run_1") -> AgentRunResult:
        return AgentRunResult(
            run_id=run_id,
            task=task,
            success=True,
            final_answer="Quick answer",
            steps_taken=1,
            session_id=self.sid,
        )


def test_agent_service_executes_session(tmp_path: Any) -> None:
    logs_dir = str(tmp_path / "logs")
    os.makedirs(logs_dir, exist_ok=True)
    settings = AppSettings(
        provider="nvidia",
        model="nvidia/nemotron-3.5-lightning-30b-a3b",
        headless=True,
        logs_dir=logs_dir,
        raw_config={"llm": {"provider": "nvidia", "model": "nvidia/nemotron-3.5-lightning-30b-a3b"}},
        api=APIConfig(),
        allowed_models_by_provider={"nvidia": ["nvidia/nemotron-3.5-lightning-30b-a3b"]},
    )
    mgr = SessionManager(max_concurrent_sessions=2)
    svc = AgentService(settings=settings, session_manager=mgr, agent_factory=lambda **kw: QuickAgent(**kw))

    pub = EventPublisher("sess_test")
    managed = svc.start_session("Test task", publisher=pub, session_id="sess_test")
    assert managed.worker_thread is not None
    managed.worker_thread.join(timeout=3)

    assert managed.info.status == SessionStatus.COMPLETED
    events = []
    while not pub._sync_queue.empty():
        item = pub._sync_queue.get_nowait()
        if item is not None:
            events.append(item.type)
    assert "session_started" in events
    assert "done" in events

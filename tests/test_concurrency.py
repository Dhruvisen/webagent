"""Concurrency tests: simultaneous sessions, isolation, capacity limits, and independent cancellation."""

from __future__ import annotations

import os
import time
from typing import Any

from fastapi.testclient import TestClient

from backend.agent.agent import AgentRunResult, StepRecord
from backend.api.server import create_app
from backend.core.config import APIConfig, AppSettings


class ConcurrentStubAgent:
    def __init__(self, **kwargs: Any) -> None:
        self.step_callback = kwargs.get("step_callback")
        self.cancellation_callback = kwargs.get("cancellation_callback")
        self.session_id = kwargs.get("session_id", "")

    def run(self, task: str, run_id: str = "run_c") -> AgentRunResult:
        for i in range(1, 5):
            if self.cancellation_callback and self.cancellation_callback():
                return AgentRunResult(
                    run_id=run_id,
                    task=task,
                    success=False,
                    final_answer="",
                    cancelled=True,
                    failure_reason="Cancelled",
                    session_id=self.session_id,
                )
            if self.step_callback:
                self.step_callback(
                    StepRecord(
                        step=i,
                        url=f"https://example.com/{self.session_id}/{i}",
                        thought=f"Working on {task}",
                        tool="scroll",
                        args={},
                        tool_output=f"output-{self.session_id}",
                        latency_ms=5.0,
                        tokens=10,
                    )
                )
            time.sleep(0.05)

        return AgentRunResult(
            run_id=run_id,
            task=task,
            success=True,
            final_answer=f"Done:{task}",
            steps_taken=4,
            session_id=self.session_id,
        )


def test_parallel_sessions_isolated_and_capped(tmp_path: Any) -> None:
    logs_dir = str(tmp_path / "logs")
    os.makedirs(logs_dir, exist_ok=True)
    settings = AppSettings(
        provider="nvidia",
        model="nvidia/nemotron-3.5-lightning-30b-a3b",
        headless=True,
        logs_dir=logs_dir,
        raw_config={"llm": {"provider": "nvidia", "model": "nvidia/nemotron-3.5-lightning-30b-a3b"}},
        api=APIConfig(max_concurrent_sessions=2),
        allowed_models_by_provider={"nvidia": ["nvidia/nemotron-3.5-lightning-30b-a3b"]},
    )
    app = create_app(settings=settings, agent_factory=lambda **kw: ConcurrentStubAgent(**kw))
    client = TestClient(app)

    with client.websocket_connect("/ws/agent") as ws1, client.websocket_connect("/ws/agent") as ws2, client.websocket_connect("/ws/agent") as ws3:
        ws1.send_json({"type": "start", "task": "TaskA"})
        ws2.send_json({"type": "start", "task": "TaskB"})

        e1_start = ws1.receive_json()
        e2_start = ws2.receive_json()
        assert e1_start["type"] == "session_started"
        assert e2_start["type"] == "session_started"
        assert e1_start["session_id"] != e2_start["session_id"]

        # 3rd concurrent session exceeds max_concurrent_sessions=2
        ws3.send_json({"type": "start", "task": "TaskC"})
        e3_err = ws3.receive_json()
        assert e3_err["type"] == "error"
        assert e3_err["data"]["error_code"] == "SESSION_LIMIT_REACHED"

        # Cancel ws1 independently; ws2 must still finish successfully
        ws1.send_json({"type": "cancel", "session_id": e1_start["session_id"]})

        ws1_events = []
        for _ in range(20):
            ev = ws1.receive_json()
            ws1_events.append(ev)
            assert ev["session_id"] == e1_start["session_id"]
            if ev["type"] in {"cancelled", "done"}:
                break

        ws2_events = []
        for _ in range(20):
            ev = ws2.receive_json()
            ws2_events.append(ev)
            assert ev["session_id"] == e2_start["session_id"]
            if ev["type"] == "done":
                break

        assert ws1_events[-1]["type"] == "cancelled"
        assert ws2_events[-1]["type"] == "done"
        assert ws2_events[-1]["data"]["final_answer"] == "Done:TaskB"

"""WebSocket integration tests for streaming, HITL confirmation, ask_user, and cancellation."""

from __future__ import annotations

import os
import time
from typing import Any, Dict, List

from fastapi.testclient import TestClient

from backend.agent.agent import AgentRunResult, StepRecord
from backend.api.server import create_app
from backend.core.config import APIConfig, AppSettings


class StubAgent:
    """Deterministic stub replacing WebAgent for WebSocket protocol tests."""

    def __init__(self, mode: str = "normal", **kwargs: Any) -> None:
        self.mode = mode
        self.step_callback = kwargs.get("step_callback")
        self.ask_user_callback = kwargs.get("ask_user_callback")
        self.confirm_callback = kwargs.get("confirm_callback")
        self.cancellation_callback = kwargs.get("cancellation_callback")
        self.tool_started_callback = kwargs.get("tool_started_callback")
        self.tool_completed_callback = kwargs.get("tool_completed_callback")
        self.session_id = kwargs.get("session_id", "")

    def run(self, task: str, run_id: str = "run_stub") -> AgentRunResult:
        if self.tool_started_callback:
            self.tool_started_callback(1, "search_web", {"query": task})
        if self.tool_completed_callback:
            self.tool_completed_callback(1, "search_web", "Found results", 15.0, True)
        if self.step_callback:
            self.step_callback(
                StepRecord(
                    step=1,
                    url="https://example.com",
                    thought="Searching",
                    tool="search_web",
                    args={"query": task},
                    tool_output="Found results",
                    latency_ms=20.0,
                    tokens=50,
                )
            )

        if self.mode == "confirm":
            approved = self.confirm_callback("Click Place Order") if self.confirm_callback else False
            return AgentRunResult(
                run_id=run_id,
                task=task,
                success=approved,
                final_answer="Order placed" if approved else "",
                failure_reason="" if approved else "User denied confirmation",
                steps_taken=1,
                session_id=self.session_id,
            )

        if self.mode == "ask_user":
            reply = self.ask_user_callback("Which city?") if self.ask_user_callback else ""
            return AgentRunResult(
                run_id=run_id,
                task=task,
                success=True,
                final_answer=f"Results for {reply}",
                steps_taken=1,
                session_id=self.session_id,
            )

        if self.mode == "cancellable":
            for _ in range(40):
                if self.cancellation_callback and self.cancellation_callback():
                    return AgentRunResult(
                        run_id=run_id,
                        task=task,
                        success=False,
                        final_answer="",
                        cancelled=True,
                        failure_reason="Cancelled by user.",
                        session_id=self.session_id,
                    )
                time.sleep(0.05)

        return AgentRunResult(
            run_id=run_id,
            task=task,
            success=True,
            final_answer="Solar summary",
            sources=["https://example.com"],
            steps_taken=1,
            total_latency_ms=25.0,
            total_tokens=50,
            session_id=self.session_id,
        )


def _make_app(tmp_path: Any, mode: str = "normal") -> Any:
    logs_dir = str(tmp_path / "logs")
    os.makedirs(logs_dir, exist_ok=True)
    settings = AppSettings(
        provider="nvidia",
        model="nvidia/nemotron-3.5-lightning-30b-a3b",
        headless=True,
        logs_dir=logs_dir,
        raw_config={"llm": {"provider": "nvidia", "model": "nvidia/nemotron-3.5-lightning-30b-a3b"}},
        api=APIConfig(auth_mode="dev", interaction_timeout=5),
        allowed_models_by_provider={"nvidia": ["nvidia/nemotron-3.5-lightning-30b-a3b"]},
    )
    return create_app(settings=settings, agent_factory=lambda **kw: StubAgent(mode=mode, **kw))


def _collect_until(ws: Any, stop_types: set[str]) -> List[Dict[str, Any]]:
    events: List[Dict[str, Any]] = []
    for _ in range(30):
        evt = ws.receive_json()
        events.append(evt)
        if evt["type"] in stop_types:
            break
    return events


def test_ws_ping_and_invalid_payload(tmp_path: Any) -> None:
    client = TestClient(_make_app(tmp_path))
    with client.websocket_connect("/ws/agent") as ws:
        ws.send_json({"type": "ping"})
        pong = ws.receive_json()
        assert pong["type"] == "pong"

        ws.send_json({"type": "start", "task": ""})
        err = ws.receive_json()
        assert err["type"] == "error"
        assert err["data"]["error_code"] == "INVALID_PAYLOAD"


def test_ws_normal_run_streams_events(tmp_path: Any) -> None:
    client = TestClient(_make_app(tmp_path, mode="normal"))
    with client.websocket_connect("/ws/agent") as ws:
        ws.send_json({"type": "start", "task": "Research solar panels"})
        events = _collect_until(ws, {"done", "error"})
        types = [e["type"] for e in events]
        assert "session_started" in types
        assert "tool_started" in types
        assert "tool_completed" in types
        assert "step" in types
        assert "progress" in types
        assert types[-1] == "done"
        assert events[-1]["data"]["success"] is True
        assert events[-1]["data"]["final_answer"] == "Solar summary"


def test_ws_confirm_approval_and_rejection(tmp_path: Any) -> None:
    client = TestClient(_make_app(tmp_path, mode="confirm"))
    # Approval
    with client.websocket_connect("/ws/agent") as ws:
        ws.send_json({"type": "start", "task": "Buy item"})
        events = _collect_until(ws, {"confirm_request"})
        req = events[-1]
        ws.send_json(
            {
                "type": "confirm_response",
                "session_id": req["session_id"],
                "interaction_id": req["data"]["interaction_id"],
                "approved": True,
            }
        )
        rest = _collect_until(ws, {"done"})
        assert rest[-1]["data"]["success"] is True
        assert rest[-1]["data"]["final_answer"] == "Order placed"

    # Rejection
    with client.websocket_connect("/ws/agent") as ws:
        ws.send_json({"type": "start", "task": "Buy item"})
        events = _collect_until(ws, {"confirm_request"})
        req = events[-1]
        ws.send_json(
            {
                "type": "confirm_response",
                "session_id": req["session_id"],
                "interaction_id": req["data"]["interaction_id"],
                "approved": False,
            }
        )
        rest = _collect_until(ws, {"done"})
        assert rest[-1]["data"]["success"] is False


def test_ws_ask_user_roundtrip(tmp_path: Any) -> None:
    client = TestClient(_make_app(tmp_path, mode="ask_user"))
    with client.websocket_connect("/ws/agent") as ws:
        ws.send_json({"type": "start", "task": "Find restaurants"})
        events = _collect_until(ws, {"ask_user"})
        req = events[-1]
        ws.send_json(
            {
                "type": "user_reply",
                "session_id": req["session_id"],
                "interaction_id": req["data"]["interaction_id"],
                "answer": "Ahmedabad",
            }
        )
        rest = _collect_until(ws, {"done"})
        assert rest[-1]["data"]["final_answer"] == "Results for Ahmedabad"


def test_ws_cancel_execution(tmp_path: Any) -> None:
    client = TestClient(_make_app(tmp_path, mode="cancellable"))
    with client.websocket_connect("/ws/agent") as ws:
        ws.send_json({"type": "start", "task": "Long task"})
        events = _collect_until(ws, {"step"})
        sid = events[0]["session_id"]
        ws.send_json({"type": "cancel", "session_id": sid})
        rest = _collect_until(ws, {"cancelled", "done"})
        assert rest[-1]["type"] == "cancelled"

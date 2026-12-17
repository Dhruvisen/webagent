"""Failure handling tests: agent exceptions, invalid provider/model, and disconnect cleanup."""

from __future__ import annotations

import os
import time
from typing import Any

from fastapi.testclient import TestClient

from backend.api.server import create_app
from backend.core.config import APIConfig, AppSettings


class CrashingAgent:
    def __init__(self, **kwargs: Any) -> None:
        pass

    def run(self, task: str, run_id: str = "run_err") -> Any:
        raise RuntimeError("Simulated Playwright crash with secret nvapi-1234567890abcdef")


def test_agent_exception_sanitized_in_error_event(tmp_path: Any) -> None:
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
    app = create_app(settings=settings, agent_factory=lambda **kw: CrashingAgent(**kw))
    client = TestClient(app)

    with client.websocket_connect("/ws/agent") as ws:
        ws.send_json({"type": "start", "task": "Crash test"})
        events = []
        for _ in range(5):
            ev = ws.receive_json()
            events.append(ev)
            if ev["type"] == "error":
                break
        assert events[-1]["type"] == "error"
        assert events[-1]["data"]["error_code"] == "AGENT_EXECUTION_ERROR"
        assert "nvapi-1234567890abcdef" not in events[-1]["data"]["message"]
        assert "[REDACTED_TOKEN]" in events[-1]["data"]["message"]


def test_invalid_provider_rejected(tmp_path: Any) -> None:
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
    app = create_app(settings=settings)
    client = TestClient(app)

    with client.websocket_connect("/ws/agent") as ws:
        ws.send_json({"type": "start", "task": "Hello", "provider": "unknown_provider"})
        ev = ws.receive_json()
        assert ev["type"] == "error"
        assert ev["data"]["error_code"] == "CONFIG_ERROR"


def test_disconnect_triggers_cleanup(tmp_path: Any) -> None:
    logs_dir = str(tmp_path / "logs")
    os.makedirs(logs_dir, exist_ok=True)
    settings = AppSettings(
        provider="nvidia",
        model="nvidia/nemotron-3.5-lightning-30b-a3b",
        headless=True,
        logs_dir=logs_dir,
        raw_config={"llm": {"provider": "nvidia", "model": "nvidia/nemotron-3.5-lightning-30b-a3b"}},
        api=APIConfig(disconnect_policy="cancel"),
        allowed_models_by_provider={"nvidia": ["nvidia/nemotron-3.5-lightning-30b-a3b"]},
    )

    class SlowAgent:
        def __init__(self, **kwargs: Any) -> None:
            self.cancel_cb = kwargs.get("cancellation_callback")

        def run(self, task: str, run_id: str = "run_slow") -> Any:
            for _ in range(30):
                if self.cancel_cb and self.cancel_cb():
                    break
                time.sleep(0.05)
            raise RuntimeError("cancelled")

    app = create_app(settings=settings, agent_factory=lambda **kw: SlowAgent(**kw))
    client = TestClient(app)

    with client.websocket_connect("/ws/agent") as ws:
        ws.send_json({"type": "start", "task": "Slow task"})
        ws.receive_json()  # session_started

    time.sleep(0.2)
    assert app.state.session_manager.active_count() == 0

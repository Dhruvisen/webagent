"""REST API tests for health, readiness, runs listing/pagination, detail, and auth."""

from __future__ import annotations

import json
import os
from typing import Any

from fastapi.testclient import TestClient

from backend.api.server import create_app
from backend.core.config import APIConfig, AppSettings


def _make_settings(tmp_path: Any, auth_mode: str = "dev") -> AppSettings:
    logs_dir = str(tmp_path / "logs")
    os.makedirs(logs_dir, exist_ok=True)
    return AppSettings(
        provider="nvidia",
        model="nvidia/nemotron-3.5-lightning-30b-a3b",
        headless=True,
        logs_dir=logs_dir,
        raw_config={"llm": {"provider": "nvidia", "model": "nvidia/nemotron-3.5-lightning-30b-a3b"}, "browser": {"viewport_width": 1280, "viewport_height": 800}},
        api=APIConfig(auth_mode=auth_mode, max_concurrent_sessions=2),
        allowed_models_by_provider={"nvidia": ["nvidia/nemotron-3.5-lightning-30b-a3b"]},
    )


def _seed_run(logs_dir: str, run_id: str, success: bool = True, status: str = "COMPLETED") -> None:
    payload = {
        "run_id": run_id,
        "session_id": f"sess_{run_id}",
        "task": f"Task {run_id}",
        "status": status,
        "success": success,
        "started_at": "2026-12-17T00:00:00+00:00",
        "completed_at": "2026-12-17T00:00:05+00:00",
        "steps_taken": 2,
        "total_latency_ms": 1500.0,
        "total_tokens": 300,
        "failure_reason": "" if success else "failed",
        "final_answer": "Done",
        "sources": ["https://example.com"],
        "steps": [],
    }
    with open(os.path.join(logs_dir, f"run_{run_id}.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f)


def test_health_and_readiness(tmp_path: Any) -> None:
    app = create_app(settings=_make_settings(tmp_path))
    client = TestClient(app)

    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["provider"] == "nvidia"
    assert body["max_concurrent_sessions"] == 2
    assert "api_key" not in res.text.lower()

    ready = client.get("/api/health/ready")
    assert ready.status_code == 200
    assert ready.json()["ready"] is True


def test_runs_list_pagination_and_detail(tmp_path: Any) -> None:
    settings = _make_settings(tmp_path)
    _seed_run(settings.logs_dir, "20261217_01", success=True, status="COMPLETED")
    _seed_run(settings.logs_dir, "20261217_02", success=False, status="FAILED")
    _seed_run(settings.logs_dir, "20261217_03", success=True, status="COMPLETED")

    client = TestClient(create_app(settings=settings))

    # Pagination
    page1 = client.get("/api/runs?limit=2&offset=0").json()
    assert page1["total"] == 3
    assert len(page1["items"]) == 2
    assert page1["items"][0]["run_id"] == "20261217_03"

    # Status filter
    failed = client.get("/api/runs?status=FAILED").json()
    assert failed["total"] == 1
    assert failed["items"][0]["run_id"] == "20261217_02"

    # Detail
    detail = client.get("/api/runs/20261217_01")
    assert detail.status_code == 200
    assert detail.json()["final_answer"] == "Done"

    # Missing run
    assert client.get("/api/runs/nonexistent_999").status_code == 404

    # Invalid run_id (path traversal attempt)
    assert client.get("/api/runs/..%2F..%2Fetc%2Fpasswd").status_code in (400, 404)
    assert client.get("/api/runs/bad.id!").status_code == 400


def test_token_auth_mode_enforced(tmp_path: Any, monkeypatch: Any) -> None:
    monkeypatch.setenv("WEBAGENT_API_TOKEN", "secret-token-123")
    settings = _make_settings(tmp_path, auth_mode="token")
    client = TestClient(create_app(settings=settings))

    assert client.get("/api/runs").status_code == 401
    ok = client.get("/api/runs", headers={"Authorization": "Bearer secret-token-123"})
    assert ok.status_code == 200

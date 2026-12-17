"""Health and readiness endpoints."""

from __future__ import annotations

import importlib.util
import os

from fastapi import APIRouter, Depends

from backend.api.dependencies import get_session_manager, get_settings
from backend.core.config import AppSettings
from backend.models.api_schemas import HealthResponse, ReadinessResponse
from backend.services.session_manager import SessionManager

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health(
    settings: AppSettings = Depends(get_settings),
    session_manager: SessionManager = Depends(get_session_manager),
) -> HealthResponse:
    browser_cfg = settings.raw_config.get("browser", {})
    w = browser_cfg.get("viewport_width", 1280)
    h = browser_cfg.get("viewport_height", 800)
    return HealthResponse(
        status="ok",
        version=settings.app_version,
        provider=settings.provider,
        model=settings.model,
        headless=settings.headless,
        viewport=f"{w}x{h}",
        active_sessions=session_manager.active_count(),
        max_concurrent_sessions=settings.api.max_concurrent_sessions,
    )


@router.get("/health/ready", response_model=ReadinessResponse)
def readiness(settings: AppSettings = Depends(get_settings)) -> ReadinessResponse:
    playwright_ok = importlib.util.find_spec("playwright") is not None
    openai_ok = importlib.util.find_spec("openai") is not None
    logs_writable = os.access(settings.logs_dir, os.W_OK) if os.path.exists(settings.logs_dir) else True
    checks = {
        "config_loaded": bool(settings.provider and settings.model),
        "playwright_installed": playwright_ok,
        "llm_sdk_installed": openai_ok,
        "logs_dir_writable": logs_writable,
    }
    return ReadinessResponse(ready=all(checks.values()), checks=checks)

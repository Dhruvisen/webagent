"""FastAPI application factory for WebAgent."""

from __future__ import annotations

from typing import Any, Callable, Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.agent.agent import WebAgent
from backend.api.routes.health import router as health_router
from backend.api.routes.runs import router as runs_router
from backend.api.websocket.connection_manager import ConnectionManager
from backend.api.websocket.handler import router as ws_router
from backend.core.config import AppSettings, load_app_settings
from backend.core.lifecycle import app_lifespan
from backend.services.agent_service import AgentService
from backend.services.hitl_manager import HITLManager
from backend.services.session_manager import SessionManager


def create_app(
    config_path: str = "config.yaml",
    settings: Optional[AppSettings] = None,
    agent_factory: Optional[Callable[..., WebAgent]] = None,
) -> FastAPI:
    """Create and configure the FastAPI application instance."""
    cfg = settings or load_app_settings(config_path)

    app = FastAPI(
        title="WebAgent Platform API",
        version=cfg.app_version,
        lifespan=app_lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.api.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )

    hitl = HITLManager(default_timeout=cfg.api.interaction_timeout)
    session_manager = SessionManager(
        max_concurrent_sessions=cfg.api.max_concurrent_sessions,
        retention_seconds=cfg.api.session_retention_seconds,
        hitl_manager=hitl,
    )
    agent_service = AgentService(
        settings=cfg,
        session_manager=session_manager,
        agent_factory=agent_factory,
    )

    app.state.settings = cfg
    app.state.session_manager = session_manager
    app.state.agent_service = agent_service
    app.state.connection_manager = ConnectionManager()

    app.include_router(health_router)
    app.include_router(runs_router)
    app.include_router(ws_router)
    return app

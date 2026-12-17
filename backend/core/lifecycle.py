"""FastAPI lifespan / startup and shutdown coordination."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI

logger = logging.getLogger("webagent.lifecycle")


@asynccontextmanager
async def app_lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Initialize platform services on startup and clean up all sessions on shutdown."""
    logger.info("WebAgent API starting up...")
    yield
    logger.info("WebAgent API shutting down; cleaning up active sessions...")
    session_manager = getattr(app.state, "session_manager", None)
    if session_manager is not None:
        session_manager.shutdown_all()
    logger.info("WebAgent API shutdown complete.")

# WebAgent Platform Architecture

## Overview
WebAgent is a modular, production-oriented browser automation platform built on FastAPI, WebSockets, sync Playwright, and OpenAI-compatible LLMs.

```mermaid
flowchart TB
    Frontend["Frontend (React / Next.js / Gradio / CLI)"]
    Frontend -->|"REST (/api/*)"| FastAPI["FastAPI Application (backend/api/server.py)"]
    Frontend -->|"WS (/ws/agent)"| WS["WebSocket Gateway (backend/api/websocket/handler.py)"]
    FastAPI --> AgentSvc["AgentService (backend/services/agent_service.py)"]
    WS --> AgentSvc
    AgentSvc --> SessMgr["SessionManager (backend/services/session_manager.py)"]
    SessMgr --> HITL["HITLManager (backend/services/hitl_manager.py)"]
    SessMgr -->|"Worker Thread"| Agent["WebAgent (backend/agent/agent.py)"]
    Agent --> Browser["BrowserController (Sync Playwright)"]
    Agent --> LLM["LLMClient (NVIDIA / Ollama / Groq / OpenRouter)"]
    Agent --> Safety["SafetyGuard (backend/safety/safety.py)"]
    Agent --> Tools["ToolDispatcher (backend/tools/tools.py)"]
    Agent -->|"step/tool events"| Pub["EventPublisher (queue.Queue -> asyncio.Queue)"]
    Pub --> WS
    Agent -->|"JSON trace"| Logs["logs/run_*.json"]
```

## Threading & Async Model
Because `BrowserController` uses **sync Playwright** (which is blocking and thread-affine), WebAgent never runs Playwright on FastAPI's `asyncio` event loop:
1. Each admitted session spawns a dedicated worker `threading.Thread`.
2. `WebAgent`, `BrowserController`, and Playwright live exclusively on that worker thread.
3. `EventPublisher` bridges worker callbacks into a bounded `asyncio.Queue` using `loop.call_soon_threadsafe()`.
4. `HITLManager` pauses the worker thread via `threading.Event.wait(timeout)` during `confirm_request` or `ask_user`, defaulting to **deny** on timeout, disconnect, or cancellation.
5. On WebSocket disconnect (`disconnect_policy: "cancel"`), `SessionManager.cancel_session()` sets the cooperative `cancel_event` and unblocks any pending `HITLManager` wait so Chromium closes cleanly.

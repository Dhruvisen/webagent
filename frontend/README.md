# WebAgent Frontend — Agent Control Center

React + TypeScript + Vite + Tailwind CSS frontend for the **WebAgent** FastAPI & WebSocket backend.

## Setup & Run

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

In a separate terminal at the project root, start the FastAPI backend:
```bash
uv run main.py --api --host 0.0.0.0 --port 8000
```

## Production Build
```bash
cd frontend
npm run build
```

## Architecture Notes
- **REST (`src/services/api.ts`)**: `GET /api/health`, `GET /api/health/ready`, `GET /api/runs`, `GET /api/runs/{run_id}`, `POST /api/runs/{session_id}/cancel`.
- **WebSocket (`src/services/websocket.ts`)**: Connects to `WS /ws/agent` with sequence deduplication, heartbeat `ping`/`pong`, exponential backoff reconnect (never auto-restarting tasks), and HITL approval/clarification round-trips.
- **Known Backend Gaps**: The backend does not yet provide a `GET /api/sessions` endpoint for listing in-memory active sessions across tabs or live browser screenshot frames; active sessions are tracked per browser tab via WebSocket events, and `BrowserPreview` displays live URL/activity telemetry with a placeholder ready for future screenshot streaming.

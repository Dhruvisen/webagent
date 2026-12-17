# WebAgent REST API Reference

Start the API server:
```bash
uv run main.py --api --host 0.0.0.0 --port 8000
```

Interactive OpenAPI docs are available at `http://localhost:8000/docs`.

---

## Authentication
- **`auth_mode: "dev"`** (default in `config.yaml`): Local development mode without token checks.
- **`auth_mode: "token"`**: Set `WEBAGENT_API_TOKEN` in `.env` and pass `Authorization: Bearer <token>` on REST requests (and `?token=<token>` or `Authorization` header on `WS /ws/agent`).

---

## Endpoints

### `GET /api/health`
Returns service health, active LLM/browser defaults, and session capacity (never exposes secrets).

```json
{
  "status": "ok",
  "version": "1.0.0",
  "provider": "nvidia",
  "model": "nvidia/nemotron-3.5-lightning-30b-a3b",
  "headless": false,
  "viewport": "1280x800",
  "active_sessions": 0,
  "max_concurrent_sessions": 3
}
```

### `GET /api/health/ready`
Verifies configuration, Playwright, LLM SDK, and writable `logs/` directory.

```json
{
  "ready": true,
  "checks": {
    "config_loaded": true,
    "playwright_installed": true,
    "llm_sdk_installed": true,
    "logs_dir_writable": true
  }
}
```

### `GET /api/runs?limit=20&offset=0&status=COMPLETED`
Lists recent execution traces from `logs/` sorted newest-first, with pagination and optional `status` filtering (`COMPLETED`, `FAILED`, `CANCELLED`).

### `GET /api/runs/{run_id}`
Returns the full execution trace (steps, tool calls, outputs, latency, tokens, final answer, sources). Rejects invalid/path-traversal `run_id` values with `400`.

### `POST /api/runs/{session_id}/cancel`
Requests cooperative cancellation of an active session and cleans up its browser resources.

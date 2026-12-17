# WebAgent WebSocket Protocol (`WS /ws/agent`)

All WebSocket messages use JSON with a `type` field validated by Pydantic v2 (`backend/models/websocket_schemas.py`).

## Server Event Envelope
```json
{
  "type": "step",
  "session_id": "sess_a1b2c3d4e5f6",
  "sequence": 4,
  "timestamp": "2026-12-17T04:45:00+00:00",
  "data": {}
}
```

---

## Client → Server Messages

### 1. Start Task (`start`)
```json
{
  "type": "start",
  "request_id": "req-001",
  "task": "Research solar panels and summarize findings with sources",
  "provider": "nvidia",
  "model": "nvidia/nemotron-3.5-lightning-30b-a3b",
  "headless": false
}
```
*(Note: `provider`, `model`, and `headless` are optional and validated against `config.yaml` allowlists.)*

### 2. Confirmation Response (`confirm_response`)
```json
{
  "type": "confirm_response",
  "session_id": "sess_a1b2c3d4e5f6",
  "interaction_id": "int_1234567890",
  "approved": true
}
```

### 3. User Clarification (`user_reply`)
```json
{
  "type": "user_reply",
  "session_id": "sess_a1b2c3d4e5f6",
  "interaction_id": "int_1234567890",
  "answer": "Use vegetarian options only"
}
```

### 4. Cancel (`cancel`) & Heartbeat (`ping`)
```json
{"type": "cancel", "session_id": "sess_a1b2c3d4e5f6"}
```
```json
{"type": "ping"}
```

---

## Server → Client Events
- `session_started`: `{session_id, run_id, task, provider, model, status}`
- `tool_started`: `{step, tool, args}`
- `tool_completed`: `{step, tool, output, latency_ms, success}`
- `step`: `{step, url, thought, tool, args, tool_output, latency_ms, tokens}`
- `progress`: `{current_step, status, message}`
- `confirm_request`: `{interaction_id, action_description, reason, risk_category, timeout_seconds}`
- `ask_user`: `{interaction_id, question, context, timeout_seconds}`
- `session_paused`: `{session_id, reason}`
- `session_resumed`: `{session_id, interaction_type}`
- `done`: `{session_id, run_id, success, final_answer, sources, steps_taken, total_latency_ms, total_tokens, failure_reason, log_path}`
- `cancelled`: `{session_id, status, cleanup_status}`
- `error`: `{error_code, message, session_id, retryable}`
- `pong`: `{status: "alive"}`

---

## Quick Test Example (Python)
```bash
uv run python -c '
import asyncio, json, websockets
async def main():
    async with websockets.connect("ws://localhost:8000/ws/agent") as ws:
        await ws.send(json.dumps({"type": "start", "task": "What is the capital of Japan?", "headless": True}))
        while True:
            ev = json.loads(await ws.recv())
            print(ev["type"], ev["data"])
            if ev["type"] in {"done", "error", "cancelled"}:
                break
asyncio.run(main())
'
```

# WebAgent

**WebAgent** is an autonomous browser automation platform powered by AI agents. Given a natural-language instruction (e.g., *"research the latest AI agent frameworks and summarize with sources"* or *"compare open-source LLMs for coding and cite benchmarks"*), it launches a Chromium browser via Playwright and runs an **Observe → Think → Safety Check → Act** loop until the task is complete:

- **Observe**: Extracts the current URL, title, ~3000 chars of sanitized page text, and numbered interactive elements (no vision model required).
- **Think**: Sends the observation to an OpenAI-compatible LLM (NVIDIA NIM, local Ollama, Groq, or OpenRouter) to choose one strict-JSON action (`search_web`, `open_url`, `click`, `type`, `scroll`, `go_back`, `ask_user`, or `done`).
- **Safety & HITL**: Blocks `file://` and private-network URLs, protects password/payment fields, filters prompt-injection attempts, and pauses for human `y/n` approval before sensitive actions.
- **Real-Time Control Center**: A FastAPI + WebSocket backend streams live steps, tool calls, and human-in-the-loop prompts to a React + TypeScript dashboard.

## Project Structure

```text
webagent/
├── backend/
│   ├── agent/          # Core agent loop & prompts
│   ├── api/            # FastAPI REST routes & WebSocket gateway
│   ├── browser/        # Sync Playwright Chromium controller
│   ├── core/           # Config loader, exceptions & lifecycle
│   ├── llm/            # OpenAI-compatible LLM client
│   ├── models/         # Pydantic schemas (API, WebSocket, session, run)
│   ├── safety/         # URL/SSRF blocker, HITL guards & injection filter
│   ├── services/       # AgentService, SessionManager, HITLManager, EventPublisher
│   ├── tools/          # Browser & DuckDuckGo search tools
│   └── ui/             # Gradio UI
├── frontend/
│   ├── src/
│   │   ├── components/ # Layout, dashboard, agent timeline & HITL dialogs
│   │   ├── hooks/      # WebSocket & query hooks
│   │   ├── pages/      # Overview, NewTask, LiveSession, Sessions, History, Analytics
│   │   ├── services/   # REST & WebSocket clients
│   │   ├── stores/     # Zustand state stores
│   │   ├── types/      # TypeScript interfaces
│   │   └── utils/      # Formatting helpers
│   ├── package.json
│   └── vite.config.ts
├── eval/               # 30-task benchmark & evaluation scripts
├── tests/              # Pytest unit, API, WebSocket & concurrency tests
├── docs/               # Architecture, API & WebSocket protocol docs
├── config.yaml
├── main.py
└── requirements.txt
```

## How to Start

### 1. Backend API (FastAPI + WebSocket)
```bash
uv run main.py --api --host 0.0.0.0 --port 8000
```

### 2. Frontend (React + Vite)
```bash
cd frontend
npm install
npm run dev
```

### 3. CLI Mode (Optional)
```bash
uv run main.py --task "research the latest AI agent frameworks and summarize with sources"
```

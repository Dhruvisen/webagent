# WebAgent

A 100% open-source, CPU-only autonomous browser agent that executes natural-language instructions using **Playwright**, **DuckDuckGo Search**, and **OpenAI-compatible LLMs** (local **Ollama** `qwen2.5:3b`/`7b` or free-tier **Groq / OpenRouter** `Llama 3.3 70B`) — with **no vision models** required.

## Architecture

```mermaid
flowchart LR
    User["CLI / Gradio UI / Voice (--voice)"] --> Agent["WebAgent Loop (backend/agent)"]
    Agent -->|"1. Observe (URL, title, ~3000 chars, numbered elements)"| Browser["Playwright Chromium (backend/browser)"]
    Agent -->|"2. Prompt + Untrusted Content Delimiters"| LLM["LLMClient (backend/llm): Ollama / Groq / OpenRouter"]
    LLM -->|"3. Strict JSON Action (2x retry)"| Agent
    Agent -->|"4. Policy Check (SSRF, y/n confirm, injection filter)"| Safety["SafetyGuard (backend/safety)"]
    Safety -->|"Approved"| Tools["ToolDispatcher (backend/tools): 9 tools + DDG + URL shortcuts"]
    Tools --> Browser
    Agent -->|"Trace JSON"| Logs["logs/*.json"]
```

## Key Features
- **CPU-Only & Open Source**: Runs locally on a standard laptop with Ollama (`qwen2.5:3b` / `qwen2.5:7b`) or via Groq/OpenRouter APIs.
- **Text-Only DOM Observation**: Extracts URL, title, cleaned main text (~3000 chars), and numbered interactive elements (`[1] <button> ...`).
- **Smart Tools & URL Shortcuts**: `open_url`, `search_web` (`duckduckgo_search`), `click`, `type`, `scroll`, `read_page`, `go_back`, `ask_user`, `done`, plus direct shortcuts for YouTube, Google Maps, and Wikipedia.
- **Safety & Prompt-Injection Defense**:
  - Blocks `file://`, `javascript:`, `data:`, and local/private network URLs.
  - `y/n` confirmation before logins, payments, purchases, messages, or deletions; blocks typing passwords/payment info.
  - Wraps page text in `<UNTRUSTED_PAGE_CONTENT>` delimiters and filters common injection phrases.
- **30-Task Evaluation Harness**: Automated benchmark (`eval/benchmark.yaml`), multi-model comparison (`eval/compare.py`) with `matplotlib` chart, ablation flags, and failure-mode analysis (`eval/failure_analysis.py`).

## Setup (Ollama + Playwright)

```bash
# 1. Clone and create virtual environment with uv
uv venv
source .venv/bin/activate

# 2. Install Python dependencies
uv pip install -r requirements.txt

# 3. Install Playwright Chromium
playwright install chromium

# 4. (Local LLM) Install Ollama and pull Qwen 2.5
ollama pull qwen2.5:7b
# Optional smaller model for comparison:
ollama pull qwen2.5:3b

# 5. (Optional Cloud Free Tier) Configure .env
cp .env.example .env
# Add GROQ_API_KEY or OPENROUTER_API_KEY in .env
```

## Usage

```bash
# CLI with live step logs
python main.py --task "research solar panels and summarize with sources"

# Switch to Groq Llama 3.3 70B profile
python main.py --profile groq_llama70b --task "find the best vegetarian restaurant in Ahmedabad"

# Voice input via faster-whisper (CPU)
python main.py --voice

# Launch Gradio Web UI (http://localhost:7860)
python main.py --ui
```

## Evaluation & Ablations

```bash
# Run 30-task benchmark (3 trials per task)
python -m eval.run_eval --profile ollama_7b --trials 3

# Run ablations
python -m eval.run_eval --profile ollama_7b --no-shortcuts --tag no_shortcuts
python -m eval.run_eval --profile ollama_7b --raw-text-only --tag raw_text_only
python -m eval.run_eval --profile ollama_7b --max-steps 8 --tag max_steps_8

# Compare qwen2.5:3b, qwen2.5:7b, and Llama 3.3 70B (outputs table + comparison.png)
python -m eval.compare --trials 3

# Categorize failures
python -m eval.failure_analysis
```

## Results

*(Fill in after running `python -m eval.compare` — see [docs/RESULTS_TEMPLATE.md](docs/RESULTS_TEMPLATE.md))*

| Provider | Model | Success Rate | Avg Steps | Avg Latency (ms) | Invalid JSON Rate | Loop/Timeout Rate |
|---|---|---:|---:|---:|---:|---:|
| Ollama | `qwen2.5:3b` | `[X]%` | `[X]` | `[X]` | `[X]%` | `[X]%` |
| Ollama | `qwen2.5:7b` | `[X]%` | `[X]` | `[X]` | `[X]%` | `[X]%` |
| Groq | `llama-3.3-70b-versatile` | `[X]%` | `[X]` | `[X]` | `[X]%` | `[X]%` |

## Limitations & Future Work
- **Limitations**: Text-only observation cannot interpret canvas/image-only CAPTCHAs or complex visual layouts; smaller 3B local models have higher invalid-JSON rates on multi-step research tasks.
- **Future Work**: Add optional lightweight vision fallback for CAPTCHA/chart detection, persistent session cookies for authenticated workflows, and parallel tab research.

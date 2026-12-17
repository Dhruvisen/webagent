"""Gradio web UI for WebAgent showing task input, live step log, and final answer."""

from __future__ import annotations

import queue
import threading
from typing import Any, Dict, Generator, Tuple

import gradio as gr
import yaml

from backend.agent.agent import StepRecord, WebAgent
from backend.safety.safety import SafetyGuard


def load_config(config_path: str = "config.yaml") -> Dict[str, Any]:
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def run_task_stream(
    task: str,
    provider: str,
    model: str,
    headless: bool,
    config_path: str = "config.yaml",
) -> Generator[Tuple[str, str], None, None]:
    """Run WebAgent in a background thread and stream step logs to Gradio."""
    if not task or not task.strip():
        yield "Please enter a task.", ""
        return

    cfg = load_config(config_path)
    cfg.setdefault("llm", {})["provider"] = provider
    cfg["llm"]["model"] = model
    if provider == "groq":
        cfg["llm"]["base_url"] = "https://api.groq.com/openai/v1"
    elif provider == "openrouter":
        cfg["llm"]["base_url"] = "https://openrouter.ai/api/v1"
    elif provider == "nvidia":
        cfg["llm"]["base_url"] = "https://integrate.api.nvidia.com/v1"
    else:
        cfg["llm"]["base_url"] = "http://localhost:11434/v1"
    cfg.setdefault("browser", {})["headless"] = headless

    q: queue.Queue[str | None] = queue.Queue()
    logs: list[str] = []
    final_holder: dict[str, str] = {"answer": ""}

    def on_step(rec: StepRecord) -> None:
        line = (
            f"[Step {rec.step}] ({rec.latency_ms:.0f}ms | {rec.tokens} tok) "
            f"{rec.tool}({rec.args})\n"
            f"  Thought: {rec.thought}\n"
            f"  Result:  {rec.tool_output[:240]}"
        )
        q.put(line)

    def worker() -> None:
        try:
            safety = SafetyGuard(interactive=False)
            agent = WebAgent(config=cfg, safety=safety, step_callback=on_step, interactive=False)
            res = agent.run(task.strip())
            if res.success:
                final_holder["answer"] = res.final_answer
            else:
                final_holder["answer"] = f"Task did not complete: {res.failure_reason}\n\n{res.final_answer}".strip()
            q.put(f"\n[Saved trace -> {res.log_path}]")
        except Exception as exc:
            final_holder["answer"] = f"Error: {exc}"
        finally:
            q.put(None)

    thread = threading.Thread(target=worker, daemon=True)
    thread.start()

    yield "Starting WebAgent...\n", ""
    while True:
        item = q.get()
        if item is None:
            break
        logs.append(item)
        yield "\n\n".join(logs), final_holder["answer"]

    yield "\n\n".join(logs), final_holder["answer"]


def build_ui(config_path: str = "config.yaml") -> gr.Blocks:
    """Construct the Gradio Blocks application."""
    cfg = load_config(config_path)
    default_provider = cfg.get("llm", {}).get("provider", "ollama")
    default_model = cfg.get("llm", {}).get("model", "qwen2.5:7b")
    default_headless = bool(cfg.get("browser", {}).get("headless", True))

    with gr.Blocks(title="WebAgent — Autonomous Browser Agent") as demo:
        gr.Markdown("# WebAgent\nCPU-only, open-source browser automation agent.")
        with gr.Row():
            task_box = gr.Textbox(
                label="Natural-Language Task",
                placeholder="e.g. research solar panels and summarize with sources",
                lines=2,
                scale=4,
            )
            run_btn = gr.Button("Run Agent", variant="primary", scale=1)

        with gr.Row():
            provider_dd = gr.Dropdown(
                choices=["ollama", "nvidia", "groq", "openrouter"],
                value=default_provider,
                label="LLM Provider",
            )
            model_tb = gr.Textbox(value=default_model, label="Model Name")
            headless_cb = gr.Checkbox(value=default_headless, label="Headless Browser")

        with gr.Row():
            step_log = gr.Textbox(label="Live Step Log", lines=16, interactive=False)
            final_answer = gr.Textbox(label="Final Answer & Sources", lines=16, interactive=False)

        run_btn.click(
            fn=run_task_stream,
            inputs=[task_box, provider_dd, model_tb, headless_cb],
            outputs=[step_log, final_answer],
        )

    return demo


def launch_ui(config_path: str = "config.yaml", server_port: int = 7860) -> None:
    demo = build_ui(config_path=config_path)
    demo.queue().launch(server_name="0.0.0.0", server_port=server_port)

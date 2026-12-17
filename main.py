"""CLI entrypoint for WebAgent with live step logs, --ui, and optional --voice (faster-whisper)."""

from __future__ import annotations

import argparse
from typing import Any, Dict

import yaml

from backend.agent.agent import StepRecord, WebAgent


def load_config(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def transcribe_voice_command(seconds: int = 6, model_size: str = "base") -> str:
    """Record audio from microphone and transcribe using faster-whisper on CPU."""
    import numpy as np
    import sounddevice as sd
    from faster_whisper import WhisperModel

    sample_rate = 16000
    print(f"[Voice] Recording for {seconds} seconds... Speak your task now.")
    recording = sd.rec(int(seconds * sample_rate), samplerate=sample_rate, channels=1, dtype="float32")
    sd.wait()
    audio = np.squeeze(recording)

    print("[Voice] Transcribing with faster-whisper (CPU)...")
    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    segments, _ = model.transcribe(audio, beam_size=1)
    text = " ".join(seg.text.strip() for seg in segments).strip()
    print(f"[Voice] Transcribed task: {text}")
    return text


def print_step(rec: StepRecord) -> None:
    """Print live step progress to stdout."""
    print(f"\n--- Step {rec.step} ({rec.latency_ms:.0f} ms | {rec.tokens} tokens) ---")
    print(f"URL:     {rec.url}")
    print(f"Thought: {rec.thought}")
    print(f"Action:  {rec.tool} {rec.args}")
    preview = rec.tool_output.replace("\n", " ")[:220]
    print(f"Output:  {preview}")


def main() -> None:
    parser = argparse.ArgumentParser(description="WebAgent: Natural-language browser automation agent")
    parser.add_argument("--task", "-t", type=str, default="", help="Natural-language task to run")
    parser.add_argument("--config", "-c", type=str, default="config.yaml", help="Path to config.yaml")
    parser.add_argument("--profile", "-p", type=str, default="", help="Optional LLM profile from config.yaml")
    parser.add_argument("--voice", action="store_true", help="Capture task via microphone (faster-whisper)")
    parser.add_argument("--ui", action="store_true", help="Launch Gradio web UI")
    parser.add_argument("--api", action="store_true", help="Launch FastAPI + WebSocket server")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="Host for API server")
    parser.add_argument("--headless", action="store_true", help="Run browser without visible window")
    parser.add_argument("--show", action="store_true", help="Show visible Chromium browser window")
    parser.add_argument("--port", type=int, default=None, help="Port for UI (default 7860) or API (default 8000)")
    args = parser.parse_args()

    if args.api:
        import uvicorn
        from backend.api.server import create_app

        port = args.port or 8000
        app = create_app(config_path=args.config)
        print(f"WebAgent API running on http://{args.host}:{port}")
        uvicorn.run(app, host=args.host, port=port, access_log=False)
        return

    if args.ui:
        from backend.ui.ui import launch_ui

        launch_ui(config_path=args.config, server_port=args.port or 7860)
        return

    cfg = load_config(args.config)
    if args.headless:
        cfg.setdefault("browser", {})["headless"] = True
    elif args.show:
        cfg.setdefault("browser", {})["headless"] = False
    if args.profile:
        profiles = cfg.get("llm", {}).get("profiles", {})
        if args.profile not in profiles:
            raise ValueError(f"Profile '{args.profile}' not found in {args.config}")
        cfg["llm"].update(profiles[args.profile])

    task = args.task.strip()
    if args.voice:
        task = transcribe_voice_command()
    elif not task:
        task = input("Enter task for WebAgent: ").strip()

    if not task:
        print("No task provided. Exiting.")
        return

    print(f"\n[WebAgent] Provider={cfg['llm']['provider']} Model={cfg['llm']['model']}")
    print(f"[WebAgent] Task: {task}\n")

    agent = WebAgent(config=cfg, step_callback=print_step, interactive=True)
    result = agent.run(task)

    print("\n================ FINAL RESULT ================")
    print(f"Success:       {result.success}")
    print(f"Steps taken:   {result.steps_taken}")
    print(f"Total latency: {result.total_latency_ms:.0f} ms")
    print(f"Total tokens:  {result.total_tokens}")
    print(f"Log saved:     {result.log_path}")
    if result.failure_reason:
        print(f"Failure info:  {result.failure_reason}")
    print("\nAnswer:")
    print(result.final_answer or "(no answer)")


if __name__ == "__main__":
    main()

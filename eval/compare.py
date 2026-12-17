"""Compare WebAgent across qwen2.5:3b, qwen2.5:7b, and Llama 3.3 70B (Groq)."""

from __future__ import annotations

import argparse
import json
import os
from typing import Any, Dict, List

import matplotlib.pyplot as plt

from eval.run_eval import run_benchmark


# Default to local Ollama models; pass --profiles ollama_3b ollama_7b groq_llama70b to include Groq
DEFAULT_PROFILES = ["ollama_3b", "ollama_7b"]


def plot_comparison(summaries: List[Dict[str, Any]], out_png: str) -> None:
    """Create a side-by-side matplotlib bar chart of Success Rate vs Avg Latency."""
    models = [s["model"] for s in summaries]
    success_rates = [s["success_rate"] for s in summaries]
    latencies_sec = [s["avg_latency_ms"] / 1000.0 for s in summaries]

    fig, ax1 = plt.subplots(figsize=(9, 5))
    x = range(len(models))
    width = 0.35

    bars1 = ax1.bar([i - width / 2 for i in x], success_rates, width, label="Success Rate (%)", color="#2563eb")
    ax1.set_ylabel("Success Rate (%)", color="#2563eb")
    ax1.set_ylim(0, 105)
    ax1.set_xticks(list(x))
    ax1.set_xticklabels(models, rotation=12, ha="right")

    ax2 = ax1.twinx()
    bars2 = ax2.bar([i + width / 2 for i in x], latencies_sec, width, label="Avg Latency (s)", color="#f59e0b")
    ax2.set_ylabel("Avg Latency (seconds)", color="#d97706")

    for b in bars1:
        ax1.annotate(f"{b.get_height():.1f}%", (b.get_x() + b.get_width() / 2, b.get_height()),
                     ha="center", va="bottom", fontsize=9)
    for b in bars2:
        ax2.annotate(f"{b.get_height():.1f}s", (b.get_x() + b.get_width() / 2, b.get_height()),
                     ha="center", va="bottom", fontsize=9)

    plt.title("WebAgent Model Comparison: Success Rate vs. Latency")
    fig.tight_layout()
    plt.savefig(out_png, dpi=150)
    plt.close(fig)


def write_comparison_table(summaries: List[Dict[str, Any]], out_md: str) -> None:
    lines = [
        "# Model Comparison",
        "",
        "| Provider | Model | Success Rate | Avg Steps | Avg Latency (ms) | Invalid JSON Rate | Loop/Timeout Rate | Total Tokens |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for s in summaries:
        lines.append(
            f"| {s['provider']} | {s['model']} | {s['success_rate']}% | {s['avg_steps']} | "
            f"{s['avg_latency_ms']:.0f} | {s['invalid_json_rate']}% | {s['loop_timeout_rate']}% | {s['total_tokens']} |"
        )
    with open(out_md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare WebAgent across models")
    parser.add_argument("--profiles", nargs="+", default=DEFAULT_PROFILES)
    parser.add_argument("--trials", type=int, default=3)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--from-json", nargs="+", default=None, help="Skip running and compare existing JSON files")
    parser.add_argument("--output-dir", default="eval/results")
    args = parser.parse_args()

    summaries: List[Dict[str, Any]] = []
    if args.from_json:
        for path in args.from_json:
            with open(path, "r", encoding="utf-8") as f:
                summaries.append(json.load(f))
    else:
        for prof in args.profiles:
            print(f"\n=== Running benchmark for profile: {prof} ===")
            summaries.append(
                run_benchmark(profile=prof, trials=args.trials, limit=args.limit, output_dir=args.output_dir)
            )

    os.makedirs(args.output_dir, exist_ok=True)
    md_path = os.path.join(args.output_dir, "comparison.md")
    png_path = os.path.join(args.output_dir, "comparison.png")
    write_comparison_table(summaries, md_path)
    plot_comparison(summaries, png_path)
    print(f"\n[Compare] Wrote {md_path} and {png_path}")


if __name__ == "__main__":
    main()

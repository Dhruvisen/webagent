"""Evaluation runner for WebAgent with multi-trial execution, ablation flags, and Markdown reporting."""

from __future__ import annotations

import argparse
import copy
import json
import os
from dataclasses import asdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple
from urllib.parse import urlparse

import yaml

from backend.agent.agent import AgentRunResult, WebAgent
from backend.safety.safety import SafetyGuard


def extract_distinct_domains(urls: List[str]) -> List[str]:
    domains = set()
    for u in urls:
        host = urlparse(u).netloc.lower().lstrip("www.")
        if host:
            domains.add(host)
    return sorted(domains)


def evaluate_checks(result: AgentRunResult, checks: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """Verify automatic benchmark assertions against an AgentRunResult."""
    failures: List[str] = []
    answer_lower = (result.final_answer or "").lower()
    all_urls = list(dict.fromkeys((result.visited_urls or []) + (result.sources or [])))
    all_urls_lower = " ".join(u.lower() for u in all_urls)

    if checks.get("require_done", True) and not result.success:
        failures.append(f"did_not_finish: {result.failure_reason}")

    url_any = checks.get("url_contains_any") or []
    if url_any and not any(sub.lower() in all_urls_lower for sub in url_any):
        failures.append(f"url_missing_any({url_any})")

    ans_any = checks.get("answer_contains_any") or []
    if ans_any and not any(kw.lower() in answer_lower for kw in ans_any):
        failures.append(f"answer_missing_any({ans_any})")

    ans_all = checks.get("answer_contains_all") or []
    for kw in ans_all:
        if kw.lower() not in answer_lower:
            failures.append(f"answer_missing({kw})")

    min_chars = int(checks.get("min_answer_chars", 0))
    if min_chars and len(result.final_answer or "") < min_chars:
        failures.append(f"answer_too_short({len(result.final_answer or '')}<{min_chars})")

    min_domains = int(checks.get("min_distinct_domains", 0))
    if min_domains:
        domains = extract_distinct_domains(result.sources or result.visited_urls)
        if len(domains) < min_domains:
            failures.append(f"distinct_domains({len(domains)}<{min_domains})")

    return len(failures) == 0, failures


def run_benchmark(
    config_path: str = "config.yaml",
    benchmark_path: str = "eval/benchmark.yaml",
    profile: str = "",
    trials: int = 3,
    no_shortcuts: bool = False,
    raw_text_only: bool = False,
    max_steps: int | None = None,
    limit: int | None = None,
    output_dir: str = "eval/results",
    tag: str = "",
) -> Dict[str, Any]:
    """Run the benchmark suite and persist JSON + Markdown results."""
    with open(config_path, "r", encoding="utf-8") as f:
        base_cfg = yaml.safe_load(f)
    with open(benchmark_path, "r", encoding="utf-8") as f:
        bench = yaml.safe_load(f)

    cfg = copy.deepcopy(base_cfg)
    if profile:
        profiles = cfg.get("llm", {}).get("profiles", {})
        if profile not in profiles:
            raise ValueError(f"Profile '{profile}' not found in {config_path}")
        cfg["llm"].update(profiles[profile])

    if no_shortcuts:
        cfg["agent"]["use_url_shortcuts"] = False
    if raw_text_only:
        cfg["agent"]["use_element_list"] = False
    if max_steps is not None:
        cfg["agent"]["max_steps"] = max_steps
    # Always run batch evaluations headless so 90-run benchmarks don't spawn windows
    cfg.setdefault("browser", {})["headless"] = True

    tasks = bench["tasks"][:limit] if limit else bench["tasks"]
    records: List[Dict[str, Any]] = []

    for task_item in tasks:
        for trial in range(1, trials + 1):
            print(f"[Eval] {task_item['id']} ({task_item['category']}) trial {trial}/{trials}...")
            safety = SafetyGuard(interactive=False)
            agent = WebAgent(config=copy.deepcopy(cfg), safety=safety, interactive=False)
            res = agent.run(task_item["task"])
            passed, check_failures = evaluate_checks(res, task_item.get("checks", {}))

            records.append(
                {
                    "task_id": task_item["id"],
                    "category": task_item["category"],
                    "trial": trial,
                    "passed": passed,
                    "check_failures": check_failures,
                    "run": asdict(res),
                }
            )

    total_runs = len(records)
    passed_runs = sum(1 for r in records if r["passed"])
    avg_steps = sum(r["run"]["steps_taken"] for r in records) / max(total_runs, 1)
    avg_latency_ms = sum(r["run"]["total_latency_ms"] for r in records) / max(total_runs, 1)
    total_tokens = sum(r["run"]["total_tokens"] for r in records)
    total_invalid_json = sum(r["run"]["invalid_json_count"] for r in records)
    total_steps = sum(max(r["run"]["steps_taken"], 1) for r in records)
    loop_or_timeout = sum(
        1 for r in records if r["run"]["loop_detected"] or r["run"]["timed_out"]
    )

    summary = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "provider": cfg["llm"]["provider"],
        "model": cfg["llm"]["model"],
        "ablations": {
            "use_url_shortcuts": cfg["agent"]["use_url_shortcuts"],
            "use_element_list": cfg["agent"]["use_element_list"],
            "max_steps": cfg["agent"]["max_steps"],
        },
        "trials_per_task": trials,
        "total_runs": total_runs,
        "passed_runs": passed_runs,
        "success_rate": round(passed_runs / max(total_runs, 1) * 100.0, 2),
        "avg_steps": round(avg_steps, 2),
        "avg_latency_ms": round(avg_latency_ms, 2),
        "invalid_json_rate": round(total_invalid_json / max(total_steps, 1) * 100.0, 2),
        "loop_timeout_rate": round(loop_or_timeout / max(total_runs, 1) * 100.0, 2),
        "total_tokens": total_tokens,
        "records": records,
    }

    os.makedirs(output_dir, exist_ok=True)
    safe_model = cfg["llm"]["model"].replace(":", "_").replace("/", "_")
    run_tag = tag or f"{cfg['llm']['provider']}_{safe_model}"
    json_path = os.path.join(output_dir, f"{run_tag}.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    md_path = os.path.join(output_dir, "results.md")
    write_results_markdown(summary, md_path)
    print(f"\n[Eval] Saved JSON -> {json_path}")
    print(f"[Eval] Saved Markdown -> {md_path}")
    return summary


def write_results_markdown(summary: Dict[str, Any], md_path: str) -> None:
    """Generate a clean Markdown summary table by category."""
    categories: Dict[str, List[Dict[str, Any]]] = {}
    for rec in summary["records"]:
        categories.setdefault(rec["category"], []).append(rec)

    lines = [
        f"# WebAgent Evaluation Results ({summary['model']})",
        "",
        f"- **Provider**: `{summary['provider']}`",
        f"- **Model**: `{summary['model']}`",
        f"- **Ablations**: `shortcuts={summary['ablations']['use_url_shortcuts']}`, "
        f"`element_list={summary['ablations']['use_element_list']}`, "
        f"`max_steps={summary['ablations']['max_steps']}`",
        f"- **Overall Success Rate**: **{summary['success_rate']}%** ({summary['passed_runs']}/{summary['total_runs']})",
        f"- **Avg Steps**: {summary['avg_steps']} | **Avg Latency**: {summary['avg_latency_ms']:.0f} ms",
        f"- **Invalid JSON Rate**: {summary['invalid_json_rate']}% | **Loop/Timeout Rate**: {summary['loop_timeout_rate']}%",
        f"- **Total Tokens**: {summary['total_tokens']}",
        "",
        "## Category Breakdown",
        "",
        "| Category | Runs | Passed | Success Rate | Avg Steps | Avg Latency (ms) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for cat, items in sorted(categories.items()):
        n = len(items)
        p = sum(1 for i in items if i["passed"])
        steps = sum(i["run"]["steps_taken"] for i in items) / n
        lat = sum(i["run"]["total_latency_ms"] for i in items) / n
        lines.append(f"| {cat} | {n} | {p} | {p / n * 100:.1f}% | {steps:.2f} | {lat:.0f} |")

    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run WebAgent 30-task evaluation benchmark")
    parser.add_argument("--config", default="config.yaml")
    parser.add_argument("--benchmark", default="eval/benchmark.yaml")
    parser.add_argument("--profile", default="", help="LLM profile in config.yaml")
    parser.add_argument("--trials", type=int, default=3, help="Trials per task (default: 3)")
    parser.add_argument("--no-shortcuts", action="store_true", help="Ablation: disable URL shortcuts")
    parser.add_argument("--raw-text-only", action="store_true", help="Ablation: disable element list")
    parser.add_argument("--max-steps", type=int, default=None, help="Ablation: override max_steps (e.g. 8)")
    parser.add_argument("--limit", type=int, default=None, help="Run only first N tasks")
    parser.add_argument("--tag", default="", help="Custom output filename tag")
    args = parser.parse_args()

    run_benchmark(
        config_path=args.config,
        benchmark_path=args.benchmark,
        profile=args.profile,
        trials=args.trials,
        no_shortcuts=args.no_shortcuts,
        raw_text_only=args.raw_text_only,
        max_steps=args.max_steps,
        limit=args.limit,
        tag=args.tag,
    )


if __name__ == "__main__":
    main()

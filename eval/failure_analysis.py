"""Failure analysis script: groups failed eval runs into actionable categories."""

from __future__ import annotations

import argparse
import glob
import json
from collections import Counter
from typing import Any, Dict, List


def categorize_failure(record: Dict[str, Any]) -> str:
    """Assign a failed benchmark record to a root-cause category."""
    run = record.get("run", {})
    reason = (run.get("failure_reason") or "").lower()
    steps = run.get("steps") or []

    if run.get("invalid_json_count", 0) > 0 and "invalid json" in reason:
        return "bad_json"
    if run.get("loop_detected"):
        return "loop"
    if run.get("timed_out") or "timeout" in reason:
        return "timeout"

    # Check if any step indicates injection or wrong element
    for step in steps:
        out = (step.get("tool_output") or "").lower()
        if "injection" in out or "filtered_injection" in out:
            return "injection_followed"
        if step.get("tool") in {"click", "type"} and "failed" in out:
            return "wrong_element"

    return "other_check_or_max_steps"


def analyze_files(paths: List[str]) -> Dict[str, int]:
    counts: Counter[str] = Counter()
    total_failed = 0

    for path in paths:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        for rec in data.get("records", []):
            if not rec.get("passed", False):
                total_failed += 1
                cat = categorize_failure(rec)
                counts[cat] += 1

    print("\n=== Failure Analysis ===")
    print(f"Total failed runs analyzed: {total_failed}")
    for cat in ["bad_json", "wrong_element", "loop", "timeout", "injection_followed", "other_check_or_max_steps"]:
        c = counts.get(cat, 0)
        pct = (c / total_failed * 100.0) if total_failed else 0.0
        print(f"  {cat:<26} {c:>4}  ({pct:5.1f}%)")
    return dict(counts)


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze WebAgent evaluation failures")
    parser.add_argument("files", nargs="*", help="Result JSON files (defaults to eval/results/*.json)")
    args = parser.parse_args()

    paths = args.files or sorted(glob.glob("eval/results/*.json"))
    if not paths:
        print("No result JSON files found in eval/results/.")
        return
    analyze_files(paths)


if __name__ == "__main__":
    main()

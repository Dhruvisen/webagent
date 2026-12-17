# Evaluation Results Template

Use this template to document your benchmark runs before updating `README.md`.

## 1. Model Comparison (30 Tasks × 3 Trials = 90 Runs per Model)

| Provider | Model | Success Rate (%) | Avg Steps | Avg Latency (ms) | Invalid JSON Rate (%) | Loop/Timeout Rate (%) | Total Tokens |
|---|---|---:|---:|---:|---:|---:|---:|
| Ollama (local) | `qwen2.5:3b` | `[X]%` | `[X]` | `[X]` | `[X]%` | `[X]%` | `[X]` |
| Ollama (local) | `qwen2.5:7b` | `[X]%` | `[X]` | `[X]` | `[X]%` | `[X]%` | `[X]` |
| Groq (cloud) | `llama-3.3-70b-versatile` | `[X]%` | `[X]` | `[X]` | `[X]%` | `[X]%` | `[X]` |

## 2. Category Breakdown (`qwen2.5:7b` / `llama-3.3-70b-versatile`)

| Category | Tasks | Trials | Passed | Success Rate (%) | Avg Steps |
|---|---:|---:|---:|---:|---:|
| Navigation | 10 | 30 | `[X]` | `[X]%` | `[X]` |
| Search / Lookup | 8 | 24 | `[X]` | `[X]%` | `[X]` |
| Research (3+ sources) | 6 | 18 | `[X]` | `[X]%` | `[X]` |
| Place Recommendation | 6 | 18 | `[X]` | `[X]%` | `[X]` |

## 3. Ablation Study

| Ablation Variant | Success Rate (%) | Avg Steps | Avg Latency (ms) | Delta vs. Baseline |
|---|---:|---:|---:|---:|
| Full System (Baseline) | `[X]%` | `[X]` | `[X]` | — |
| `--no-shortcuts` (URL shortcuts OFF) | `[X]%` | `[X]` | `[X]` | `[+/- X]%` |
| `--raw-text-only` (No element list) | `[X]%` | `[X]` | `[X]` | `[+/- X]%` |
| `--max-steps 8` (vs. 15) | `[X]%` | `[X]` | `[X]` | `[+/- X]%` |

## 4. Failure Analysis Counts

```text
bad_json:                  [X]
wrong_element:             [X]
loop:                      [X]
timeout:                   [X]
injection_followed:        [X]
other_check_or_max_steps:  [X]
```

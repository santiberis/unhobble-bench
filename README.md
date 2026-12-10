# unhobble-bench v1.0

**Independent multi-frontier benchmark measuring the accuracy, token, latency, and cost impact of common agent-harness anti-patterns.**

- **Live Results & Interactive Dashboard:** https://santiberis.github.io/unhobble-bench/
- **Full Empirical Report:** [RESULTS.md](RESULTS.md) · [RESULTS-3MODEL.md](RESULTS-3MODEL.md)
- **Zero external dependencies:** Python 3.10+ standard library only (including SVG chart generation).
- **Deterministic verification:** Isolated `python3 -I` subprocess assertions (no LLM-as-a-judge).

![Accuracy vs Token Overhead](docs/charts/accuracy_vs_tokens.svg)

![Latency and Cost per Pass Multipliers](docs/charts/latency_cost_mult.svg)

## Headline Findings (`n = 150` Live Runs Across 3 Frontier Models)

| Arm | Gemini 3.8 Flash | Claude Sonnet 5.5 | Claude Opus | Cost / Pass Tax |
| --- | ---: | ---: | ---: | ---: |
| **`baseline`** | **10/10 (100%)** | **10/10 (100%)** | **10/10 (100%)** | **1.00x** |
| `double_check_prompt` | 9/10* (90%) | 10/10 (100%) | 10/10 (100%) | 1.15x – 1.73x |
| `critical_must_boosters` | 9/10 (90%) | 10/10 (100%) | 10/10 (100%) | 1.24x – 1.91x |
| `tight_token_budget` (256) | 0/10 (0%) | 6/10 (60%) | 5/10 (50%) | 2.03x – 3.34x (or N/A) |
| `per_step_reviewer` | 7/10 (70%) | 9/10‡ (90%) | 10/10 (100%) | **3.28x – 4.02x** |

*Every single anti-pattern delivered **0 pp or negative accuracy** while multiplying tokens, latency, and cost per passing solution. See [RESULTS.md](RESULTS.md) for exact footnotes and anomaly notes.*

## Ablation Arms

| Arm | Anti-Pattern Tested | Hypothesis |
| --- | --- | --- |
| `baseline` | Clean minimal system prompt, generous output budget (`8192`), single pass | Control |
| `double_check_prompt` | Appending verbose "double-check every line and edge case" boilerplate | Extra tokens & latency with zero or negative accuracy gain |
| `critical_must_boosters` | ALL-CAPS `CRITICAL / MUST / NEVER` shouting in system + user prompts | Verbosity bloat or regressions on modern frontier models |
| `tight_token_budget` | Cramping `max_tokens=256` and demanding ultra-short output | Truncation / corner-cutting regressions (and CLI retry burn) |
| `per_step_reviewer` | Mandatory 2nd LLM reviewer pass forcing a rewrite | ~3x–4x token/latency/cost overhead + over-correction regressions |

## Task Suites

1. **`tasks/tasks_10.json` (Standard Suite — used in the 150-run 3-model baseline):** 10 deterministic Python coding & debugging tasks (interval merging, explicit-clock TTL-LRU cache, SemVer 2.0.0 sorting, 2-field cron, lex DAG toposort, Hamilton cent allocation, RFC-4180 CSV parser, sliding-window rate limiter, non-mutating deep merge, digit-safe RLE).
2. **`tasks/tasks_10_hard.json` (v1.0 Hard Suite — avoids ceiling effects on Opus/Sonnet):** 10 genuinely harder algorithmic, parser, state-machine, and concurrency-safe tasks with strict adversarial test suites (Myers shortest-edit-script diff, no-eval recursive-descent math parser, thread-safe token bucket, linear-time Thompson NFA regex matcher, full 5-field Vixie cron calendar, strict canonical Bencode codec, iterative Tarjan SCC longest path, Snapshot-Isolation MVCC KV store, RFC-9112 chunked HTTP decoder with trailers, and thread-safe O(1) LFU cache).

## Quickstart

```bash
# Dry-run on either suite (no API keys required)
python3 runner.py --provider claude-cli --model opus --tasks tasks/tasks_10_hard.json --dry-run

# Run against local logged-in Claude CLI ($0 extra API billing)
python3 runner.py --provider claude-cli --model opus --tasks tasks/tasks_10.json --out results/claude-opus-8192.jsonl

# Run against Anthropic / Gemini / OpenAI APIs
export ANTHROPIC_API_KEY=...
python3 runner.py --provider anthropic --model claude-sonnet-4-5

export GEMINI_API_KEY=...
python3 runner.py --provider gemini --model gemini-3.8-flash

export OPENAI_API_KEY=...
python3 runner.py --provider openai --model gpt-4.1

# Generate Markdown tables and publication SVG charts (zero external deps)
python3 analyze.py results/*-8192.jsonl --out RESULTS-3MODEL.md
python3 tools/make_charts.py
```

## License

MIT License. Copyright (c) 2026 Santiago Beristain / Paramant.

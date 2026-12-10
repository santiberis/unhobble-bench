# unhobble-bench

**Independent multi-model benchmark measuring the accuracy, token, latency, and cost impact of common agent-harness anti-patterns.**

Inspired by Anthropic's engineering post on *unhobbling agent harnesses*, `unhobble-bench` tests whether widely copied prompt and scaffolding habits actually improve frontier model reliability—or quietly burn tokens, inflate latency, and degrade pass rates.

Zero external Python dependencies (Python 3.10+ standard library only). Deterministic subprocess assertions (no LLM-as-a-judge).

## Ablation Arms

| Arm | Anti-Pattern Tested | Hypothesis |
| --- | --- | --- |
| `baseline` | Clean minimal system prompt, generous output budget, single pass | Control |
| `double_check_prompt` | Appending verbose "double-check every line and edge case" boilerplate | Extra output tokens & latency with little or negative accuracy gain |
| `critical_must_boosters` | ALL-CAPS `CRITICAL / MUST / NEVER` shouting in system + user prompts | Brittle over-constraint or zero gain on modern frontier models |
| `tight_token_budget` | Cramping `max_tokens=256` and demanding ultra-short output | Truncation / corner-cutting regressions |
| `per_step_reviewer` | Mandatory 2nd LLM reviewer pass forcing a rewrite | ~2x+ token/cost/latency overhead + risk of over-correction regressions |

## Task Suite (`tasks/tasks_10.json`)

10 self-contained, deterministic Python coding & debugging tasks covering interval merging, explicit-clock TTL-LRU caching, SemVer 2.0.0 sorting, 2-field cron scheduling, lexicographical DAG topological sort, Hamilton largest-remainder cent allocation, RFC-4180 CSV parsing, sliding-window rate limiting, non-mutating recursive deep merge, and lossless digit-safe RLE encoding.

## Quickstart

```bash
# Dry-run (no API keys required)
python3 runner.py --provider anthropic --model claude-sonnet-4-5 --dry-run

# Run against Anthropic Claude
export ANTHROPIC_API_KEY=...
python3 runner.py --provider anthropic --model claude-sonnet-4-5

# Run against Google Gemini
export GEMINI_API_KEY=...
python3 runner.py --provider gemini --model gemini-2.5-pro

# Run against OpenAI or any OpenAI-compatible endpoint (OpenRouter, vLLM, Ollama)
export OPENAI_API_KEY=...
python3 runner.py --provider openai --model gpt-4.1

# Generate Markdown comparison tables
python3 analyze.py results/ --out results/report.md
```

## License

MIT License. Copyright (c) 2026 Santiago Beristain / Paramant.

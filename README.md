# unhobble-bench v2.2

**Independent 450-run matched-budget (500 total archived records) 6-frontier benchmark measuring the accuracy, token, latency, and cost impact of common agent-harness anti-patterns.**

- **Live Results & Interactive Dashboard:** https://santiberis.github.io/unhobble-bench/
- **Full Empirical Report:** [RESULTS.md](RESULTS.md) · [RESULTS-HARD-3MODEL.md](RESULTS-HARD-3MODEL.md) · [RESULTS-3MODEL.md](RESULTS-3MODEL.md)
- **Zero external dependencies:** Python 3.10+ standard library only (including SVG chart generation).
- **Deterministic verification:** Isolated `python3 -I` subprocess assertions (no LLM-as-a-judge).

![Hard Suite Accuracy vs Token Overhead](docs/charts/hard_accuracy_vs_tokens.svg)

![Hard Suite Latency and Cost per Pass Multipliers](docs/charts/hard_latency_cost_mult.svg)

## Headline Findings (`n = 450` Matched-Budget Live Runs: 300 Hard Suite + 150 Standard Suite; `500` Total Records in `stats_summary.json`)

> **Suite Count Reconciliation (`150` vs. `200` Standard Suite):** The headline matched-budget (`max_tokens=8192`) dataset contains **450 runs** — **300 Hard Suite** (6 models × 50) + **150 Standard Suite** (3 models × 50: `claude-opus-8192.jsonl`, `claude-sonnet-8192.jsonl`, `gemini-3.8-flash-8192.jsonl`). `results/stats_summary.json` aggregates **500 total records** (**300 Hard** + **200 Standard**, `paired_n = 40` across 3 listed models) because `results/` also retains the earlier 50-run pre-`8192` `gemini-3.8-flash.jsonl` log (`5/10` baseline prior to raising `maxOutputTokens` to `8192`).

Across **the initial 3-model matched-budget runs** (`n = 300`: 150 Hard + 150 Standard, `0 / 24` anti-pattern arm-model pairs), **not a single harness anti-pattern beat clean `baseline`** — even on the Hard Suite where Gemini 3.8 Flash's baseline was **60%** (no ceiling effect).

### Hard Suite (`tasks/tasks_10_hard.json`, `n = 150` Live Runs)

| Arm | Gemini 3.8 Flash | Claude Sonnet 5.5 | Claude Opus | Cost / Pass Tax |
| --- | ---: | ---: | ---: | ---: |
| **`baseline`** | **6/10 (60%)** | **10/10 (100%)** | **10/10 (100%)** | **1.00x** |
| `double_check_prompt` | 5/10 (50%) | 10/10 (100%) | 9/10\* (90%) | 1.32x – 1.65x |
| `critical_must_boosters` | 4/10† (40%) | 10/10 (100%) | 9/10\* (90%) | 1.33x – 1.50x |
| `tight_token_budget` (256) | **0/10 (0%)** | **0/10 (0%)** | **0/10 (0%)** | N/A (total collapse) |
| `per_step_reviewer` | **1/10‡ (10%)** | 9/10\* (90%) | 10/10 (100%) | **3.05x – 10.96x** |

### Standard Suite (`tasks/tasks_10.json`, `n = 150` Live Runs)

| Arm | Gemini 3.8 Flash | Claude Sonnet 5.5 | Claude Opus | Cost / Pass Tax |
| --- | ---: | ---: | ---: | ---: |
| **`baseline`** | **10/10 (100%)** | **10/10 (100%)** | **10/10 (100%)** | **1.00x** |
| `double_check_prompt` | 9/10\* (90%) | 10/10 (100%) | 10/10 (100%) | 1.15x – 1.73x |
| `critical_must_boosters` | 9/10 (90%) | 10/10 (100%) | 10/10 (100%) | 1.24x – 1.91x |
| `tight_token_budget` (256) | 0/10 (0%) | 6/10 (60%) | 5/10 (50%) | 2.03x – 3.34x (or N/A) |
| `per_step_reviewer` | 7/10 (70%) | 9/10‡ (90%) | 10/10 (100%) | **3.28x – 4.02x** |

### 6-Model Hard Suite + Statistical Significance (Gemini 4 Carbon & Neon + Claude Fable 5.2 · Wilson 95% CIs & Exact McNemar Tests)

Adding **Claude Fable 5.2**, **Gemini 4 Carbon**, and **Gemini 4 Neon** (`results/hard-gemini-4-carbon.jsonl`, `results/hard-gemini-4-neon.jsonl`, `n = 50` Hard Suite runs each) brings the dataset to **450 total live runs** (`300` Hard Suite across 6 frontier models + `150` Standard Suite across 3 frontier models). Across all **5 non-starved frontier models (`0 / 32` anti-pattern arm-model pairs)**, not a single anti-pattern beat `baseline`; including the thinking-cap-starved Gemini 4 Neon run, **35 / 36** pairs failed to beat `baseline` (the sole `2/10` vs `1/10` exception on Neon `critical_must_boosters`, `p = 1.0000`, occurred on two tasks where baseline hit the 120s HTTP timeout).

- **Claude Fable 5.2 (`n = 50`):** `baseline` **10/10 (100.0%, 95% CI [72.2%, 100.0%], 2,980.8 tok, 18.92s)**; `double_check_prompt` **10/10** (`1.25x` tok, `p = 1.0000`); `critical_must_boosters` **10/10** (`1.33x` tok, `p = 1.0000`); `tight_token_budget` **0/10 (0.0%, `p = 0.0020`)**; `per_step_reviewer` **10/10** (`3.18x` tok, `59.41s`, `p = 1.0000`).
- **Gemini 4 Carbon (`n = 50`, non-ceiling 70% baseline):** `baseline` **7/10 (70.0%, 95% CI [39.7%, 89.2%], 1,013.4 tok, 46.89s)**; `double_check_prompt` **7/10** (`1.05x` tok, `p = 1.0000`, 0 rescues); `critical_must_boosters` **4/10 (40.0%, -30.0 pp, `p = 0.2500`)** (doubled 8,192 thinking-cap exhaustion from 3/10 to 6/10); `tight_token_budget` **0/10 (0.0%, `p = 0.0156`)**; `per_step_reviewer` **4/10 (40.0%, -30.0 pp, `2.52x` tok, `101.82s`, `p = 0.2500`)** *(note: 1 call, H09 pass 2, hit a GCP project spend-cap HTTP 403; excluding H09: 4/9 = 44.4% vs 7/10 baseline)*.
- **Gemini 4 Neon (`n = 50`, heavy-thinking model under shared `maxOutputTokens=8192`):** `baseline` **1/10 (10.0%, 95% CI [1.8%, 40.4%])** (5/10 exhausted the 8,192 output+thinking token cap with 0 visible code tokens + 4/10 hit 120s HTTP timeout); `double_check_prompt` **0/10** (10/10 thinking-cap exhaustion); `critical_must_boosters` **2/10** (`p = 1.0000`, passed H07/H08 where baseline timed out); `tight_token_budget` **0/10**; `per_step_reviewer` **0/10** *(4 calls hit GCP spend-cap HTTP 403)*. **Key finding:** on heavy-thinking models like Gemini 4 Neon, even `maxOutputTokens=8192` acts as a `tight_token_budget` anti-pattern because internal reasoning consumes the shared cap.

**Pooled 6-Model Hard Suite (`n = 300` runs; 60 paired task-model trials per arm; generated by `tools/wilson_mcnemar.py` → `results/stats_summary.json`):**

| Arm | Pooled Pass Rate | Wilson 95% CI | Δ vs Baseline | Avg Tokens (Mult) | Avg Latency | Exact McNemar vs Baseline (`b` base-only, `c` arm-only) |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| **`baseline`** | **44/60 (73.3%)** | **[61.0%, 82.9%]** | **control** | **1,656.5 (1.00x)** | **28.58s** | — |
| `double_check_prompt` | 41/60 (68.3%) | [55.8%, 78.7%] | -5.0 pp | 2,087.7 (1.26x) | 36.72s | `p = 0.2500` (`b=3, c=0`) |
| `critical_must_boosters` | 39/60 (65.0%) | [52.4%, 75.8%] | -8.3 pp | 2,122.2 (1.28x) | 36.88s | `p = 0.1797` (`b=7, c=2`*) |
| `tight_token_budget` (256) | **0/60 (0.0%)** | **[0.0%, 6.0%]** | **-73.3 pp** | 2,817.0 (1.70x) | 8.80s | **`p < 0.0001`** (`b=44, c=0`, sig.) |
| `per_step_reviewer` | **34/60 (56.7%)** | **[44.1%, 68.4%]** | **-16.6 pp** | 5,110.3 (3.08x) | 67.05s | **`p = 0.0020`** (`b=10, c=0`, sig.) |

Both `tight_token_budget` (`p < 0.0001`) and `per_step_reviewer` (`p = 0.0020`, `b=10, c=0`; still `p = 0.0039` excluding the single Carbon H09 spend-cap 403) caused statistically significant accuracy regressions (`p < 0.05`). *\*Both `c=2` discordant passes on `critical_must_boosters` were Gemini 4 Neon H07/H08 where baseline hit the 120s HTTP timeout.*

## Methodological Caveats

1. **Claude CLI system-prompt inheritance (`Sonnet`, `Opus`, `Fable`):** The three `claude-cli` arms execute via `claude -p --tools "" --safe-mode` and therefore inherit Claude Code's base system prompt and CLI wrapper. This makes them a valid **paired within-CLI ablation** relative to the CLI `baseline`, though not raw bare-API prompts.
2. **Token accounting on `tight_token_budget` (`256` cap → `1.70x` avg tokens):** Reported token totals (`2,817.0` avg on Hard Suite) include **input tokens + Claude CLI internal retries** triggered when outputs hit `max_output_tokens`, not just the 256-token output cap.
3. **Gemini 4 Neon `1/10` baseline & GCP HTTP 403 spend-cap failures:** Neon's `1/10` baseline reflects **shared `maxOutputTokens=8192` thinking-cap exhaustion (5/10) + 120s HTTP timeouts (4/10)** under the uniform harness budget, rather than pure coding inability. In addition, 5 calls at the end of the Carbon/Neon batch hit a GCP project HTTP 403 spend cap (4 Neon `per_step_reviewer` calls + 1 Carbon H09 `per_step_reviewer` call); excluding Carbon H09 keeps `per_step_reviewer` significant at **`p = 0.0039 < 0.005`**.
4. **Pooled pairing & ceiling structure:** The pooled Hard Suite table aggregates 60 model × task pairs (6 models × 10 shared tasks, single run per cell), so tasks are shared across models; all three Claude models scored 10/10 at baseline (ceiling), so accuracy variance comes primarily from the Gemini models.

*See [RESULTS.md](RESULTS.md) for exact footnotes, timeout/anomaly notes, and both Standard & Hard Suite SVG charts.*

## Ablation Arms

| Arm | Anti-Pattern Tested | Hypothesis |
| --- | --- | --- |
| `baseline` | Clean minimal system prompt, generous output budget (`8192`), single pass | Control |
| `double_check_prompt` | Appending verbose "double-check every line and edge case" boilerplate | Extra tokens & latency with zero or negative accuracy gain |
| `critical_must_boosters` | ALL-CAPS `CRITICAL / MUST / NEVER` shouting in system + user prompts | Verbosity bloat or regressions on modern frontier models |
| `tight_token_budget` | Cramping `max_tokens=256` and demanding ultra-short output | Truncation / corner-cutting regressions (and CLI retry burn) |
| `per_step_reviewer` | Mandatory 2nd LLM reviewer pass forcing a rewrite | ~3x–11x cost-per-pass tax + over-correction regressions |

## Task Suites

1. **`tasks/tasks_10_hard.json` (Hard Suite — 300 matched-budget runs across 6 models):** 10 genuinely harder algorithmic, parser, state-machine, and concurrency-safe tasks with strict adversarial test suites (Myers shortest-edit-script diff, no-eval recursive-descent math parser, thread-safe token bucket, linear-time Thompson NFA regex matcher, full 5-field Vixie cron calendar, strict canonical Bencode codec, iterative Tarjan SCC longest path, Snapshot-Isolation MVCC KV store, RFC-9112 chunked HTTP decoder with trailers, and thread-safe O(1) LFU cache).
2. **`tasks/tasks_10.json` (Standard Suite — 150 matched-budget `8192` runs across 3 models; 200 total archived records in `stats_summary.json` incl. 50-run pre-`8192` Gemini 3.8 Flash log):** 10 deterministic Python coding & debugging tasks (interval merging, explicit-clock TTL-LRU cache, SemVer 2.0.0 sorting, 2-field cron, lex DAG toposort, Hamilton cent allocation, RFC-4180 CSV parser, sliding-window rate limiter, non-mutating deep merge, digit-safe RLE).

## Quickstart

```bash
# Dry-run on either suite (no API keys required)
python3 runner.py --provider claude-cli --model opus --tasks tasks/tasks_10_hard.json --dry-run

# Run against local logged-in Claude CLI ($0 extra API billing)
python3 runner.py --provider claude-cli --model opus --tasks tasks/tasks_10_hard.json --out results/hard-claude-opus.jsonl

# Run against Anthropic / Gemini / OpenAI APIs
export ANTHROPIC_API_KEY=...
python3 runner.py --provider anthropic --model claude-sonnet-4-5 --tasks tasks/tasks_10_hard.json

export GEMINI_API_KEY=...
python3 runner.py --provider gemini --model gemini-3.8-flash --tasks tasks/tasks_10_hard.json

export OPENAI_API_KEY=...
python3 runner.py --provider openai --model gpt-4.1 --tasks tasks/tasks_10_hard.json

# Generate Markdown tables and all 4 publication SVG charts (zero external deps)
python3 analyze.py results/hard-*.jsonl --out RESULTS-HARD-3MODEL.md
python3 tools/make_charts.py
```

## License

MIT License. Copyright (c) 2026 santiberis.

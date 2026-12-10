# unhobble-bench v2.0 — 300-Run Multi-Frontier Empirical Results (`Gemini 3.8 Flash` vs `Claude Sonnet 5.5` vs `Claude Opus`, 2026-12-10)

Independent empirical replication of Anthropic's `unhobbling-agent-harnesses` anti-patterns across **3 frontier models** and **2 difficulty tiers** (**300 total live deterministic Python coding runs**: 150 Hard Suite + 150 Standard Suite, `max_tokens=8192` for all non-tight arms):
- **Gemini 3.8 Flash** (`gemini` API, `gemini-3.8-flash`; list-price reference `$0.30/$2.50` per 1M tokens)
- **Claude Sonnet 5.5** (`claude-cli` logged-in `sonnet`, `--safe-mode --tools ""`, $0 extra API billing; list-price equivalent `$3/$15` per 1M tokens)
- **Claude Opus** (`claude-cli` logged-in `opus`, `--safe-mode --tools ""`, $0 extra API billing; list-price equivalent `$5/$25` per 1M tokens)

**Interactive dashboard & charts:** https://santiberis.github.io/unhobble-bench/

---

## Part 1: Hard Suite (`tasks/tasks_10_hard.json`, `n = 150` Live Runs)

Tests whether harness anti-patterns help when tasks are genuinely hard (Myers diff, no-eval math parser, thread-safe token bucket, linear-time Thompson NFA regex, 5-field Vixie cron, strict Bencode, iterative Tarjan SCC, MVCC Snapshot Isolation KV store, RFC-9112 chunked HTTP decoder, O(1) thread-safe LFU cache) and **baseline is NOT 100%** (Gemini 3.8 Flash baseline = **60%**).

**Answer: NO.** Across all 150 Hard Suite runs, **0/12 anti-pattern arm-model pairs beat clean `baseline`** — even on Gemini 3.8 Flash where baseline had +40 pp of headroom, every single anti-pattern **reduced accuracy** (from 60% down to 50%, 40%, 10%, and 0%) while multiplying cost per pass up to **10.96x**.

![Hard Suite Accuracy vs Token Overhead](docs/charts/hard_accuracy_vs_tokens.svg)

![Hard Suite Latency and Cost per Pass Multipliers](docs/charts/hard_latency_cost_mult.svg)

### Head-to-Head 3-Model Comparison — Hard Suite (`n = 150` live runs)

| Arm | Gemini 3.8 Flash Pass | Gemini Tok / Lat / Cost× | Claude Sonnet 5.5 Pass | Sonnet Tok / Lat / Cost× | Claude Opus Pass | Opus Tok / Lat / Cost× |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **`baseline`** | **6/10 (60%)** | **1.00x / 1.00x / 1.00x** | **10/10 (100%)** | **1.00x / 1.00x / 1.00x** | **10/10 (100%)** | **1.00x / 1.00x / 1.00x** |
| `double_check_prompt` | 5/10 (50%) | 1.12x / 1.06x / 1.32x | 10/10 (100%) | 1.29x / 1.63x / 1.39x | 9/10\* (90%) | 1.35x / 1.72x / 1.65x |
| `critical_must_boosters` | 4/10† (40%) | 0.94x / 0.95x / 1.33x | 10/10 (100%) | 1.42x / 1.48x / 1.50x | 9/10\* (90%) | 1.29x / 1.42x / 1.50x |
| `tight_token_budget` (256) | **0/10 (0%)** | 0.34x / 0.07x / N/A | **0/10 (0%)** | **2.94x§ / 1.93x§ / N/A** | **0/10 (0%)** | **1.67x§ / 0.88x§ / N/A** |
| `per_step_reviewer` | **1/10‡ (10%)** | **2.53x / 1.60x / 10.96x** | 9/10\* (90%) | **2.74x / 2.79x / 3.05x** | 10/10 (100%) | **3.53x / 3.77x / 3.52x** |

*Hard Suite Footnotes:*
- *\*Claude timeouts on `H04_regex_nfa_matcher`: clean `baseline` solved H04 in **16.13s** (Sonnet) and **22.76s** (Opus), whereas bloated arms hit the 180s CLI timeout on H04 (Opus `double_check_prompt` & `critical_must_boosters`; Sonnet `per_step_reviewer`).*
- *†Gemini `critical_must_boosters` (4/10): 2 HTTP 120s read timeouts (H01, H09); fixed 0 of the 4 baseline failures.*
- *‡Gemini `per_step_reviewer` (1/10): 2 HTTP 120s read timeouts (H02, H06) + broke 3 passing solutions (e.g., H03 emitted verbose review prose without a closing code block). Even excluding timeouts: **1/8 (12.5%)** vs **6/10 (60%)** baseline.*
- *§Claude CLI `tight_token_budget` (256 tok): exceeding 256 output tokens triggered internal CLI retries before returning `max_output_tokens`, burning 2.94x tokens (Sonnet) and 1.67x tokens (Opus) while scoring **0/10** on both.*

See [RESULTS-HARD-3MODEL.md](RESULTS-HARD-3MODEL.md) for the exact `analyze.py` raw output across all 150 Hard Suite runs.

---

## Part 2: Standard Suite (`tasks/tasks_10.json`, `n = 150` Live Runs)

![Standard Suite Accuracy vs Token Overhead](docs/charts/accuracy_vs_tokens.svg)

![Standard Suite Latency and Cost per Pass Multipliers](docs/charts/latency_cost_mult.svg)

### Head-to-Head 3-Model Comparison — Standard Suite (`n = 150` live runs)

| Arm | Gemini 3.8 Flash Pass | Gemini Tok / Lat / Cost× | Claude Sonnet 5.5 Pass | Sonnet Tok / Lat / Cost× | Claude Opus Pass | Opus Tok / Lat / Cost× |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **`baseline`** | **10/10 (100%)** | **1.00x / 1.00x / 1.00x** | **10/10 (100%)** | **1.00x / 1.00x / 1.00x** | **10/10 (100%)** | **1.00x / 1.00x / 1.00x** |
| `double_check_prompt` | 9/10\* (90%) | 1.08x / 1.35x / 1.15x | 10/10 (100%) | 1.39x / 1.87x / 1.73x | 10/10 (100%) | 1.24x / 2.55x§ / 1.36x |
| `critical_must_boosters` | 9/10 (90%) | 1.23x / 1.95x / 1.24x | 10/10 (100%) | 1.47x / 1.79x / 1.66x | 10/10 (100%) | **1.64x / 2.02x / 1.91x** |
| `tight_token_budget` (256) | **0/10 (0%)** | 0.47x / 0.19x / N/A | **6/10 (60%)** | **2.77x† / 2.62x† / 3.34x†** | **5/10 (50%)** | **1.61x† / 1.14x† / 2.03x†** |
| `per_step_reviewer` | **7/10 (70%)** | **2.66x / 2.70x / 3.28x** | 9/10‡ (90%) | **2.95x / 4.41x / 4.02x** | 10/10 (100%) | **3.28x / 4.25x / 3.80x** |

*Standard Suite Footnotes:*
- *\*Gemini `double_check_prompt` had 1 transient API error on T10 (`tokens=0, lat=0.00s`); excluding that single error it scored 9/9 (100%) while burning +20% tokens/pass and +35% latency for 0 pp accuracy gain.*
- *†Claude CLI `tight_token_budget` (`CLAUDE_CODE_MAX_OUTPUT_TOKENS=256`): internal CLI retries multiplied token burn to 2.77x (Sonnet) and 1.61x (Opus) while failing 40–50% of tasks.*
- *‡Claude Sonnet `per_step_reviewer` had 1 transient 180s timeout on T05 pass 2; excluding that single timeout it scored 9/9 (100%) while burning **3.18x tokens** and **4.77x latency** for 0 pp gain.*
- *§Claude Opus `double_check_prompt` includes one 72.83s API tail-latency spike on T02; excluding that single outlier, mean latency is 8.03s (**1.41x** baseline).*
- *Cost× = list-price USD per passing solution relative to baseline (`$0.30/$2.50` Gemini Flash, `$3/$15` Sonnet, `$5/$25` Opus per 1M in/out tokens).*

See [RESULTS-3MODEL.md](RESULTS-3MODEL.md) for the exact `analyze.py` raw output across all 150 Standard Suite runs.

## Bonus Finding: Thinking-Token Headroom (`max_tokens = 2048` vs `8192`)
- On Gemini 3.8 Flash's exact same Standard `baseline` prompt, `max_tokens=2048` scored **5/10 (50%)** while `max_tokens=8192` scored **10/10 (100%)** (`+50 pp`), because native thinking models consume `maxOutputTokens` on internal reasoning before emitting code.

## Ready-to-Post X Summary (v2.0 — 300 Live Runs)
> Tested Anthropic's agent-harness anti-patterns across **300 live deterministic runs** (150 Standard + 150 Hard Suite: Myers diff, Thompson NFA regex, MVCC Snapshot Isolation, Tarjan SCC, RFC-9112 HTTP, O(1) LFU) on `Gemini 3.8 Flash`, `Claude Sonnet 5.5`, and `Claude Opus`:
>
> **0 out of 24 anti-pattern arm-model pairs beat clean `baseline`.**
>
> Even when baseline was **60%** (Gemini on Hard Suite — plenty of headroom):
> - `baseline`: **6/10 (60%)**
> - `double_check_prompt`: **5/10 (-10 pp)** · 1.32x cost/pass
> - `CRITICAL/MUST`: **4/10 (-20 pp)** · 1.33x cost/pass
> - `per_step_reviewer`: **1/10 (-50 pp)** · **10.96x cost/pass**
> - `tight_token_budget` (256): **0/10** on ALL 3 models (0/30)
>
> Interactive dashboard + MIT zero-dep repo: https://santiberis.github.io/unhobble-bench/

# unhobble-bench v1.0 — 3-Model Empirical Results (`Gemini 3.8 Flash` vs `Claude Sonnet 5.5` vs `Claude Opus`, 2026-12-10)

Independent empirical replication of Anthropic's `unhobbling-agent-harnesses` anti-patterns across **3 frontier models** (**150 live deterministic Python coding runs**: 10 tasks × 5 arms × 3 models, `max_tokens=8192` for all non-tight arms):
- **Gemini 3.8 Flash** (`gemini` API, `gemini-3.8-flash`)
- **Claude Sonnet 5.5** (`claude-cli` logged-in `sonnet`, `--safe-mode --tools ""`, $0 extra API billing; list-price equivalent `$3/$15` per 1M tokens)
- **Claude Opus** (`claude-cli` logged-in `opus`, `--safe-mode --tools ""`, $0 extra API billing; list-price equivalent `$5/$25` per 1M tokens)

**Interactive dashboard & charts:** https://santiberis.github.io/unhobble-bench/

![Accuracy vs Token Overhead](docs/charts/accuracy_vs_tokens.svg)

![Latency and Cost per Pass Multipliers](docs/charts/latency_cost_mult.svg)

## Head-to-Head 3-Model Comparison (`max_tokens = 8192`, `n = 150` live runs)

| Arm | Gemini 3.8 Flash Pass | Gemini Tok / Lat / Cost× | Claude Sonnet 5.5 Pass | Sonnet Tok / Lat / Cost× | Claude Opus Pass | Opus Tok / Lat / Cost× |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **`baseline`** | **10/10 (100%)** | **1.00x / 1.00x / 1.00x** | **10/10 (100%)** | **1.00x / 1.00x / 1.00x** | **10/10 (100%)** | **1.00x / 1.00x / 1.00x** |
| `double_check_prompt` | 9/10* (90%) | 1.08x / 1.35x / 1.15x | 10/10 (100%) | 1.39x / 1.87x / 1.73x | 10/10 (100%) | 1.24x / 2.55x§ / 1.36x |
| `critical_must_boosters` | 9/10 (90%) | 1.23x / 1.95x / 1.24x | 10/10 (100%) | 1.47x / 1.79x / 1.66x | 10/10 (100%) | **1.64x / 2.02x / 1.91x** |
| `tight_token_budget` (256) | **0/10 (0%)** | 0.47x / 0.19x / N/A | **6/10 (60%)** | **2.77x† / 2.62x† / 3.34x†** | **5/10 (50%)** | **1.61x† / 1.14x† / 2.03x†** |
| `per_step_reviewer` | **7/10 (70%)** | **2.66x / 2.70x / 3.28x** | 9/10‡ (90%) | **2.95x / 4.41x / 4.02x** | 10/10 (100%) | **3.28x / 4.25x / 3.80x** |

*Footnotes:*
- *\*Gemini `double_check_prompt` had 1 transient API error on T10 (`tokens=0, lat=0.00s`); excluding that single error it scored 9/9 (100%) while burning +20% tokens/pass and +35% latency for 0 pp accuracy gain.*
- *†Claude CLI `tight_token_budget` (`CLAUDE_CODE_MAX_OUTPUT_TOKENS=256`): when a solution exceeded 256 output tokens, Claude CLI retried internally before returning `api_error: max_output_tokens`, multiplying token burn to 2.77x (Sonnet) and 1.61x (Opus) while failing 40–50% of tasks.*
- *‡Claude Sonnet `per_step_reviewer` had 1 transient 180s timeout on T05 pass 2; excluding that single timeout it scored 9/9 (100%) while burning **3.18x tokens** (3,794 avg) and **4.77x latency** (17.41s avg) for 0 pp gain.*
- *§Claude Opus `double_check_prompt` includes one 72.83s API tail-latency spike on T02; excluding that single outlier, mean latency is 8.03s (**1.41x** baseline).*
- *Cost× = list-price USD per passing solution relative to baseline (`$0.30/$2.50` Gemini Flash, `$3/$15` Sonnet, `$5/$25` Opus per 1M in/out tokens).*

## Per-Model Reference Cost (`analyze.py` Raw Output)

See [RESULTS-3MODEL.md](RESULTS-3MODEL.md) for the exact `analyze.py` output across all 150 runs.
- **Claude Opus** (list-price equivalent `$5/$25` per 1M tokens):
  - `baseline`: **$0.19034** total (`$0.01903/pass`) — 10/10
  - `double_check_prompt`: **$0.25839** (`1.36x` cost/pass, `0 pp` gain) — 10/10
  - `critical_must_boosters`: **$0.36417** (`1.91x` cost/pass, `0 pp` gain) — 10/10
  - `tight_token_budget`: **$0.19300** (`2.03x` cost/pass, `-50 pp` accuracy) — 5/10
  - `per_step_reviewer`: **$0.72408** (`3.80x` cost/pass, `0 pp` gain) — 10/10
- **Claude Sonnet 5.5** (list-price equivalent `$3/$15` per 1M tokens):
  - `baseline`: **$0.08375** total (`$0.00838/pass`) — 10/10
  - `double_check_prompt`: **$0.14464** (`1.73x` cost/pass, `0 pp` gain) — 10/10
  - `critical_must_boosters`: **$0.13906** (`1.66x` cost/pass, `0 pp` gain) — 10/10
  - `tight_token_budget`: **$0.16771** (`3.34x` cost/pass, `-40 pp` accuracy) — 6/10
  - `per_step_reviewer`: **$0.30332** (`4.02x` cost/pass, `-10 pp` raw / `0 pp` excl. timeout) — 9/10

## Bonus Finding: Thinking-Token Headroom (`max_tokens = 2048` vs `8192`)
- On Gemini 3.8 Flash's exact same `baseline` prompt, `max_tokens=2048` scored **5/10 (50%)** while `max_tokens=8192` scored **10/10 (100%)** (`+50 pp`), because native thinking models consume `maxOutputTokens` on internal reasoning before emitting code.

## Ready-to-Post X Summary
> Independently replicated Anthropic's harness anti-patterns across **3 frontier models** (`Gemini 3.8 Flash` · `Claude Sonnet 5.5` · `Claude Opus`, **150 live deterministic runs**, `max_tokens=8192`):
>
> - `baseline`: **10/10** on ALL 3 models (`1.00x` tokens, latency, cost)
> - `double_check_prompt`: **0 pp gain** on all 3 · **1.08x–1.39x tokens** · **1.15x–1.73x cost/pass**
> - `CRITICAL/MUST` boosters: **-10 pp** Gemini / **0 pp** Sonnet & Opus · **1.23x–1.64x tokens** · **1.91x cost** on Opus
> - `per_step_reviewer`: **-30 pp** Gemini / **0 pp** Sonnet & Opus · **2.66x–3.28x tokens** · **3.28x–4.02x cost/pass**
> - `tight_token_budget` (256): **0/10** Gemini · **6/10** Sonnet · **5/10** Opus
>
> Interactive charts + MIT zero-dep repo: https://santiberis.github.io/unhobble-bench/

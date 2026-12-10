# unhobble-bench — 2-Model Empirical Results (`Gemini 3.8 Flash` vs `Claude Sonnet`, 2026-12-10)

Independent empirical replication of Anthropic's `unhobbling-agent-harnesses` anti-patterns across **2 frontier models** (**100 live deterministic Python coding runs**: 10 tasks × 5 arms × 2 models, `max_tokens=8192` for all non-tight arms):
- **Gemini 3.8 Flash** (`gemini` API, `gemini-3.8-flash`)
- **Claude Sonnet** (`claude-cli` logged-in `sonnet` -> `claude-sonnet-5-5`, `--safe-mode --tools ""`, $0 extra API billing; list-price equivalent shown for cost comparison)

## Side-by-Side 2-Model Comparison (`max_tokens = 8192`)

| Arm | Gemini 3.8 Flash Pass | Gemini Δ | Gemini Tok Mult | Gemini Lat Mult | Claude Sonnet Pass | Sonnet Δ | Sonnet Tok Mult | Sonnet Lat Mult |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **`baseline`** | **10/10 (100%)** | — | **1.00x** (414) | **1.00x** (18.39s) | **10/10 (100%)** | — | **1.00x** (1,192) | **1.00x** (3.65s) |
| `double_check_prompt` | 9/10* (90%) | -10.0 pp | 1.08x (446) | 1.35x (24.75s) | 10/10 (100%) | +0.0 pp | **1.39x** (1,655) | **1.87x** (6.82s) |
| `critical_must_boosters` | 9/10 (90%) | **-10.0 pp** | **1.23x** (510) | **1.95x** (35.84s) | 10/10 (100%) | +0.0 pp | **1.47x** (1,754) | **1.79x** (6.52s) |
| `tight_token_budget` (256) | 0/10 (0%) | **-100.0 pp** | 0.47x (193) | 0.19x (3.54s) | 6/10 (60%) | **-40.0 pp** | **2.77x†** (3,305) | **2.62x†** (9.58s) |
| `per_step_reviewer` | 7/10 (70%) | **-30.0 pp** | **2.66x** (1,102) | **2.70x** (49.63s) | 9/10‡ (90%) | -10.0 pp | **2.95x** (3,522) | **4.41x** (16.10s) |

*Footnotes:*
- *\*Gemini `double_check_prompt` had 1 transient API error on T10 (`tokens=0, lat=0.00s`); excluding that single error it scored 9/9 (100%) while burning +20% tokens/pass and +35% latency for zero accuracy gain.*
- *†Claude Sonnet `tight_token_budget` (`CLAUDE_CODE_MAX_OUTPUT_TOKENS=256`): when a solution exceeded 256 output tokens, Claude CLI automatically retried internally before returning `api_error: max_output_tokens`, multiplying token burn to 2.77x and latency to 2.62x while still failing 4/10 tasks.*
- *‡Claude Sonnet `per_step_reviewer` had 1 transient 180s timeout on T05 pass 2; excluding that single timeout it scored 9/9 (100%) while burning **3.18x tokens** (3,794 avg) and **4.77x latency** (17.41s avg) for zero accuracy gain.*

## Per-Model Reference Cost (`analyze.py` Raw Output)

See [RESULTS-2MODEL.md](RESULTS-2MODEL.md) for the exact `analyze.py` output across all 100 runs.
- On **Claude Sonnet** (list-price equivalent `$3/$15` per 1M tokens):
  - `baseline`: **$0.08375** total (`$0.00838/pass`)
  - `double_check_prompt`: **$0.14464** (`1.73x` cost/pass, `0 pp` gain)
  - `critical_must_boosters`: **$0.13906** (`1.66x` cost/pass, `0 pp` gain)
  - `tight_token_budget`: **$0.16771** (`3.34x` cost/pass, `-40 pp` accuracy)
  - `per_step_reviewer`: **$0.30332** (`4.02x` cost/pass, `-10 pp` raw / `0 pp` excl. timeout)

## Bonus Finding: Thinking-Token Headroom (`max_tokens = 2048` vs `8192`)
- On Gemini 3.8 Flash's exact same `baseline` prompt, `max_tokens=2048` scored **5/10 (50%)** while `max_tokens=8192` scored **10/10 (100%)** (`+50 pp`), because native thinking models consume `maxOutputTokens` on internal reasoning before emitting code.

## Ready-to-Post X Reply Under `@ClaudeDevs`'s 4.13M-View Post
> Independently replicated your harness anti-patterns across **2 frontier models** (`Gemini 3.8 Flash` + `Claude Sonnet`, 100 live deterministic coding runs, `max_tokens=8192`):
>
> - `baseline`: **10/10** on both models (`1.00x` tokens, `1.00x` latency)
> - `double_check_prompt`: **0 pp gain** on both · **1.08x–1.39x tokens** · **1.35x–1.87x latency**
> - `CRITICAL/MUST` boosters: **-10 pp** Gemini / **0 pp** Sonnet · **1.23x–1.47x tokens** · **1.79x–1.95x latency**
> - `per_step_reviewer`: **-30 pp** Gemini (broke 3 passing solutions!) / **0 pp** Sonnet (excl. 1 timeout) · **2.66x–2.95x tokens** · **2.70x–4.41x latency** · **4.02x cost/pass** on Sonnet
> - `tight_token_budget` (256): **0/10** Gemini / **6/10** Sonnet (and 2.77x retry token burn on Sonnet)
>
> Reproducible open-source benchmark (MIT, zero deps): https://github.com/santiberis/unhobble-bench

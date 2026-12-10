# unhobble-bench — Clean 8192-Token Empirical Results (`gemini-3.8-flash`, 2026-12-10)

Independent empirical replication of Anthropic's `unhobbling-agent-harnesses` anti-patterns on a non-Anthropic frontier reasoning model (`gemini-3.8-flash`, `max_tokens=8192` for all non-tight arms, 50 live deterministic Python coding runs).

## Main Table (`max_tokens = 8192`)

| Arm | Pass | Accuracy | Δ vs Baseline | Avg Tokens | Token Mult | Avg Latency | Latency Mult |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **`baseline`** | **10/10** | **100.0%** | — | **414** | **1.00x** | **18.39s** | **1.00x** |
| `double_check_prompt` | 9/10* | 90.0% | -10.0 pp | 446 | 1.08x | 24.75s | 1.35x |
| `critical_must_boosters` | 9/10 | 90.0% | **-10.0 pp** | 510 | **1.23x** | 35.84s | **1.95x** |
| `tight_token_budget` (256) | 0/10 | 0.0% | **-100.0 pp** | 193 | 0.47x | 3.54s | 0.19x |
| `per_step_reviewer` | 7/10 | 70.0% | **-30.0 pp** | 1,102 | **2.66x** | 49.63s | **2.70x** |

*\*Note: `double_check_prompt` had 1 transient API error on T10 (`tokens=0, lat=0.00s`); excluding that single error it scored 9/9 (100%) while burning +20% tokens per passing task and +35% latency for zero accuracy gain.*

## Bonus Finding: Thinking-Token Headroom (`max_tokens = 2048` vs `8192`)
- On the exact same `baseline` prompt, `max_tokens=2048` scored **5/10 (50%)** while `max_tokens=8192` scored **10/10 (100%)** (`+50 pp`), because native thinking models consume `maxOutputTokens` on internal reasoning before emitting code.

## Ready-to-Post X Reply Under `@ClaudeDevs`'s 4.13M-View Post
> Independently replicated your harness anti-patterns on a non-Anthropic reasoning model (`gemini-3.8-flash`, 50 live deterministic coding runs, `max_tokens=8192`):
>
> - `baseline`: **10/10 (100%)** · 1.00x tokens · 18.4s
> - `double_check_prompt`: 9/9 excl. 1 API err · +20% tokens/pass · 1.35x latency · 0 gain
> - `CRITICAL/MUST` boosters: **9/10 (-10 pp)** · **1.23x tokens** · **1.95x latency**
> - `per_step_reviewer`: **7/10 (-30 pp)** · **2.66x tokens** · **2.70x latency** (reviewer broke 3 passing solutions!)
> - `tight_token_budget` (256): **0/10** (and even 2048 vs 8192 cut baseline from 100% -> 50% due to thinking-token truncation)
>
> Reproducible open-source benchmark (MIT, zero deps): https://github.com/santiberis/unhobble-bench

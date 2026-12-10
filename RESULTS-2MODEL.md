# unhobble-bench Results

Total evaluated task-arm runs: **100**

## claude-cli / `sonnet`

| Arm | Pass | Accuracy | Δ vs Baseline | Avg Tokens | Token Mult | Avg Latency | Total Cost | Cost / Pass |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `baseline` | 10/10 | 100.0% | — | 1192 | 1.00x | 3.65s | $0.08375 | $0.00838 |
| `double_check_prompt` | 10/10 | 100.0% | +0.0 pp | 1655 | 1.39x | 6.82s | $0.14464 | $0.01446 |
| `critical_must_boosters` | 10/10 | 100.0% | +0.0 pp | 1754 | 1.47x | 6.52s | $0.13906 | $0.01391 |
| `tight_token_budget` | 6/10 | 60.0% | -40.0 pp | 3305 | 2.77x | 9.58s | $0.16771 | $0.02795 |
| `per_step_reviewer` | 9/10 | 90.0% | -10.0 pp | 3522 | 2.95x | 16.10s | $0.30332 | $0.03370 |

## gemini / `gemini-3.8-flash`

| Arm | Pass | Accuracy | Δ vs Baseline | Avg Tokens | Token Mult | Avg Latency | Total Cost | Cost / Pass |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `baseline` | 10/10 | 100.0% | — | 414 | 1.00x | 18.39s | $0.00000 | $0.00000 |
| `double_check_prompt` | 9/10 | 90.0% | -10.0 pp | 446 | 1.08x | 24.75s | $0.00000 | $0.00000 |
| `critical_must_boosters` | 9/10 | 90.0% | -10.0 pp | 510 | 1.23x | 35.84s | $0.00000 | $0.00000 |
| `tight_token_budget` | 0/10 | 0.0% | -100.0 pp | 193 | 0.47x | 3.54s | $0.00000 | N/A |
| `per_step_reviewer` | 7/10 | 70.0% | -30.0 pp | 1102 | 2.66x | 49.63s | $0.00000 | $0.00000 |


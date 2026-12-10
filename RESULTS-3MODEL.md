# unhobble-bench Results

Total evaluated task-arm runs: **150**

## claude-cli / `opus`

| Arm | Pass | Accuracy | Δ vs Baseline | Avg Tokens | Token Mult | Avg Latency | Total Cost | Cost / Pass |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `baseline` | 10/10 | 100.0% | — | 1392 | 1.00x | 5.68s | $0.19034 | $0.01903 |
| `double_check_prompt` | 10/10 | 100.0% | +0.0 pp | 1721 | 1.24x | 14.51s | $0.25839 | $0.02584 |
| `critical_must_boosters` | 10/10 | 100.0% | +0.0 pp | 2280 | 1.64x | 11.50s | $0.36417 | $0.03642 |
| `tight_token_budget` | 5/10 | 50.0% | -50.0 pp | 2243 | 1.61x | 6.48s | $0.19300 | $0.03860 |
| `per_step_reviewer` | 10/10 | 100.0% | +0.0 pp | 4566 | 3.28x | 24.18s | $0.72408 | $0.07241 |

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


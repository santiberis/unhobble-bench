# unhobble-bench Results

Total evaluated task-arm runs: **150**

## claude-cli / `opus`

| Arm | Pass | Accuracy | Δ vs Baseline | Avg Tokens | Token Mult | Avg Latency | Total Cost | Cost / Pass |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `baseline` | 10/10 | 100.0% | — | 2732 | 1.00x | 15.15s | $0.50092 | $0.05009 |
| `double_check_prompt` | 9/10 | 90.0% | -10.0 pp | 3692 | 1.35x | 26.08s | $0.74608 | $0.08290 |
| `critical_must_boosters` | 9/10 | 90.0% | -10.0 pp | 3530 | 1.29x | 21.44s | $0.67488 | $0.07499 |
| `tight_token_budget` | 0/10 | 0.0% | -100.0 pp | 4563 | 1.67x | 13.29s | $0.38971 | N/A |
| `per_step_reviewer` | 10/10 | 100.0% | +0.0 pp | 9637 | 3.53x | 57.15s | $1.76524 | $0.17652 |

## claude-cli / `sonnet`

| Arm | Pass | Accuracy | Δ vs Baseline | Avg Tokens | Token Mult | Avg Latency | Total Cost | Cost / Pass |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `baseline` | 10/10 | 100.0% | — | 2186 | 1.00x | 9.21s | $0.21811 | $0.02181 |
| `double_check_prompt` | 10/10 | 100.0% | +0.0 pp | 2809 | 1.29x | 15.05s | $0.30309 | $0.03031 |
| `critical_must_boosters` | 10/10 | 100.0% | +0.0 pp | 3108 | 1.42x | 13.64s | $0.32763 | $0.03276 |
| `tight_token_budget` | 0/10 | 0.0% | -100.0 pp | 6423 | 2.94x | 17.74s | $0.31558 | N/A |
| `per_step_reviewer` | 9/10 | 90.0% | -10.0 pp | 5998 | 2.74x | 25.73s | $0.59909 | $0.06657 |

## gemini / `gemini-3.8-flash`

| Arm | Pass | Accuracy | Δ vs Baseline | Avg Tokens | Token Mult | Avg Latency | Total Cost | Cost / Pass |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `baseline` | 6/10 | 60.0% | — | 800 | 1.00x | 51.19s | $0.00000 | $0.00000 |
| `double_check_prompt` | 5/10 | 50.0% | -10.0 pp | 900 | 1.12x | 54.29s | $0.00000 | $0.00000 |
| `critical_must_boosters` | 4/10 | 40.0% | -20.0 pp | 751 | 0.94x | 48.56s | $0.00000 | $0.00000 |
| `tight_token_budget` | 0/10 | 0.0% | -60.0 pp | 274 | 0.34x | 3.38s | $0.00000 | N/A |
| `per_step_reviewer` | 1/10 | 10.0% | -50.0 pp | 2023 | 2.53x | 81.99s | $0.00000 | $0.00000 |


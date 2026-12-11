#!/usr/bin/env python3
"""
Exact Wilson Score 95% confidence intervals and paired exact McNemar tests
across all unhobble-bench result files (.jsonl and .json).

Zero external dependencies (Python 3.10+ standard library only).
"""

from __future__ import annotations

import argparse
import collections
import json
import math
from pathlib import Path
from typing import Any

# Exact z-score for two-sided 95% confidence interval: Phi^-1(0.975)
Z_95 = 1.959963984540054

ARM_ORDER = [
    "baseline",
    "double_check_prompt",
    "critical_must_boosters",
    "tight_token_budget",
    "per_step_reviewer",
]


def wilson_ci(passed: int, total: int, z: float = Z_95) -> dict[str, float]:
    """Compute exact Wilson score confidence interval for binomial proportion."""
    if total <= 0:
        return {"rate": 0.0, "pct": 0.0, "ci_low_pct": 0.0, "ci_high_pct": 0.0}
    p = passed / total
    z2 = z * z
    denom = 1.0 + z2 / total
    center = (p + z2 / (2.0 * total)) / denom
    half = (z / denom) * math.sqrt((p * (1.0 - p) / total) + (z2 / (4.0 * total * total)))
    lo = max(0.0, center - half)
    hi = min(1.0, center + half)
    return {
        "rate": round(p, 6),
        "pct": round(100.0 * p, 1),
        "ci_low_pct": round(100.0 * lo, 1),
        "ci_high_pct": round(100.0 * hi, 1),
    }


def mcnemar_exact(
    baseline_map: dict[str, bool], arm_map: dict[str, bool]
) -> dict[str, Any]:
    """
    Compute exact two-sided paired McNemar test comparing arm vs baseline
    on matched task IDs.
    """
    shared = sorted(set(baseline_map.keys()) & set(arm_map.keys()))
    n11 = n10 = n01 = n00 = 0
    for tid in shared:
        b = bool(baseline_map[tid])
        a = bool(arm_map[tid])
        if b and a:
            n11 += 1
        elif b and not a:
            n10 += 1  # baseline PASS, arm FAIL (regression)
        elif not b and a:
            n01 += 1  # baseline FAIL, arm PASS (improvement)
        else:
            n00 += 1

    discordant = n10 + n01
    if discordant == 0:
        p_exact = 1.0
        p_mid = 1.0
        chi2_cc = 0.0
    else:
        k = min(n10, n01)
        tail = sum(math.comb(discordant, i) for i in range(k + 1)) * (0.5 ** discordant)
        p_exact = min(1.0, 2.0 * tail)
        if n10 == n01:
            p_mid = 1.0
        else:
            p_mid = max(0.0, p_exact - math.comb(discordant, k) * (0.5 ** discordant))
        diff = abs(n10 - n01)
        chi2_cc = ((max(0.0, diff - 1.0)) ** 2) / discordant

    return {
        "paired_n": len(shared),
        "both_pass": n11,
        "baseline_only_pass": n10,
        "arm_only_pass": n01,
        "both_fail": n00,
        "discordant": discordant,
        "net_delta_passes": n01 - n10,
        "p_exact": round(p_exact, 6),
        "p_mid": round(p_mid, 6),
        "chi2_cc": round(chi2_cc, 4),
        "significant_p05": p_exact < 0.05,
    }


def detect_suite(filename: str, records: list[dict[str, Any]]) -> str:
    if filename.startswith("hard") or any(
        str(r.get("task_id", "")).startswith("H") for r in records
    ):
        return "hard_10"
    return "standard_10"


def load_result_file(path: Path) -> list[dict[str, Any]]:
    if path.suffix == ".jsonl":
        out: list[dict[str, Any]] = []
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                out.append(json.loads(line))
        return out
    if path.suffix == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("records"), list):
            return data["records"]
        if isinstance(data, list) and data and isinstance(data[0], dict) and "arm" in data[0]:
            return data
    return []


def discover_result_files(results_dir: Path) -> list[Path]:
    """
    Find all benchmark result files in results_dir.
    If both .json and .jsonl exist for the same normalized stem (e.g.,
    hard_claude_fable_5_2.json and hard-claude-fable-5-2.jsonl), prefer .json
    to avoid double-counting.
    """
    by_norm_stem: dict[str, Path] = {}
    for p in sorted(results_dir.iterdir()):
        if not p.is_file():
            continue
        if p.name == "stats_summary.json":
            continue
        if p.suffix not in {".json", ".jsonl"}:
            continue
        records = load_result_file(p)
        if not records:
            continue
        norm = p.stem.replace("_", "-").lower()
        if norm not in by_norm_stem or p.suffix == ".json":
            by_norm_stem[norm] = p
    return [by_norm_stem[k] for k in sorted(by_norm_stem.keys())]


def analyze_records(
    records: list[dict[str, Any]],
    key_fn,
) -> dict[str, Any]:
    by_arm: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for rec in records:
        by_arm[str(rec.get("arm", "unknown"))].append(rec)

    ordered_arms = [a for a in ARM_ORDER if a in by_arm] + [
        a for a in sorted(by_arm.keys()) if a not in ARM_ORDER
    ]

    baseline_recs = by_arm.get("baseline", [])
    baseline_map = {key_fn(r): bool(r.get("passed")) for r in baseline_recs}
    base_n = len(baseline_recs)
    base_acc = (
        100.0 * sum(1 for r in baseline_recs if r.get("passed")) / base_n
        if base_n
        else None
    )
    base_avg_tok = (
        sum(int(r.get("total_tokens", 0)) for r in baseline_recs) / base_n
        if base_n
        else None
    )

    arms_out: dict[str, Any] = {}
    for arm in ordered_arms:
        recs = by_arm[arm]
        n = len(recs)
        passed = sum(1 for r in recs if r.get("passed"))
        w = wilson_ci(passed, n)
        avg_tok = sum(int(r.get("total_tokens", 0)) for r in recs) / n if n else 0.0
        avg_lat = sum(float(r.get("latency_s", 0.0)) for r in recs) / n if n else 0.0
        tot_cost = sum(float(r.get("estimated_cost_usd", 0.0)) for r in recs)
        arm_map = {key_fn(r): bool(r.get("passed")) for r in recs}

        entry: dict[str, Any] = {
            "passed": passed,
            "total": n,
            "accuracy_pct": w["pct"],
            "wilson_95_ci_pct": [w["ci_low_pct"], w["ci_high_pct"]],
            "delta_vs_baseline_pp": (
                round(w["pct"] - base_acc, 1)
                if base_acc is not None and arm != "baseline"
                else 0.0
            ),
            "avg_tokens": round(avg_tok, 1),
            "token_mult_vs_baseline": (
                round(avg_tok / base_avg_tok, 2)
                if base_avg_tok and base_avg_tok > 0
                else None
            ),
            "avg_latency_s": round(avg_lat, 2),
            "total_estimated_cost_usd": round(tot_cost, 6),
        }
        if arm != "baseline" and baseline_map:
            entry["mcnemar_vs_baseline"] = mcnemar_exact(baseline_map, arm_map)
        arms_out[arm] = entry

    return arms_out


def self_check() -> None:
    check = wilson_ci(10, 10)
    assert check["ci_low_pct"] == 72.2 and check["ci_high_pct"] == 100.0, (
        f"Wilson self-check failed for 10/10: got {check}"
    )


def main() -> None:
    self_check()
    parser = argparse.ArgumentParser(
        description="Compute exact Wilson 95% CIs and paired McNemar tests for unhobble-bench."
    )
    default_results_dir = Path(__file__).resolve().parent.parent / "results"
    parser.add_argument(
        "--results-dir",
        default=str(default_results_dir),
        help="Directory containing benchmark result JSON/JSONL files.",
    )
    parser.add_argument(
        "--out",
        default=str(default_results_dir / "stats_summary.json"),
        help="Output JSON path for stats summary.",
    )
    args = parser.parse_args()

    results_dir = Path(args.results_dir)
    out_path = Path(args.out)

    files = discover_result_files(results_dir)
    runs_summary: list[dict[str, Any]] = []
    pooled_by_suite: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)

    for path in files:
        records = load_result_file(path)
        suite = detect_suite(path.name, records)
        provider = str(records[0].get("provider", "unknown"))
        model = str(records[0].get("model", "unknown"))

        arms_stats = analyze_records(records, key_fn=lambda r: str(r.get("task_id", "")))
        runs_summary.append(
            {
                "file": path.name,
                "suite": suite,
                "provider": provider,
                "model": model,
                "total_records": len(records),
                "arms": arms_stats,
            }
        )

        # For pooled suite statistics, include complete 50-run files (skip partial/duplicate older runs if any)
        # Keep unique (file, task_id) pair keys so McNemar stays strictly paired within each model-task.
        for r in records:
            r_copy = dict(r)
            r_copy["_pair_key"] = f"{path.stem}::{r.get('task_id', '')}"
            pooled_by_suite[suite].append(r_copy)

    pooled_summary: dict[str, Any] = {}
    for suite, recs in sorted(pooled_by_suite.items()):
        models_in_suite = sorted({f"{r.get('provider')}/{r.get('model')}" for r in recs})
        pooled_summary[suite] = {
            "models": models_in_suite,
            "total_records": len(recs),
            "arms": analyze_records(recs, key_fn=lambda r: str(r["_pair_key"])),
        }

    summary = {
        "wilson_z": Z_95,
        "wilson_10_of_10_verification": [
            wilson_ci(10, 10)["ci_low_pct"],
            wilson_ci(10, 10)["ci_high_pct"],
        ],
        "runs": runs_summary,
        "pooled_by_suite": pooled_summary,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    # Print concise report
    print(f"Wilson 10/10 verification: {summary['wilson_10_of_10_verification']}")
    print(f"Analyzed {len(runs_summary)} result files -> {out_path}\n")
    for run in runs_summary:
        print(f"=== {run['file']} ({run['suite']} | {run['provider']}/{run['model']} | n={run['total_records']}) ===")
        for arm, st in run["arms"].items():
            ci = st["wilson_95_ci_pct"]
            mc = st.get("mcnemar_vs_baseline")
            mc_str = (
                f" | McNemar p={mc['p_exact']:.4f} (b={mc['baseline_only_pass']}, c={mc['arm_only_pass']})"
                if mc
                else ""
            )
            print(
                f"  {arm:22s}: {st['passed']:2d}/{st['total']:2d} ({st['accuracy_pct']:5.1f}%) "
                f"95% CI [{ci[0]:5.1f}%, {ci[1]:5.1f}%] | tok={st['avg_tokens']:6.1f} ({st['token_mult_vs_baseline']}x) "
                f"lat={st['avg_latency_s']:5.2f}s{mc_str}"
            )
        print()

    for suite, pst in pooled_summary.items():
        print(f"=== POOLED {suite} ({len(pst['models'])} models, n={pst['total_records']}) ===")
        for arm, st in pst["arms"].items():
            ci = st["wilson_95_ci_pct"]
            mc = st.get("mcnemar_vs_baseline")
            mc_str = (
                f" | McNemar p={mc['p_exact']:.4f} (b={mc['baseline_only_pass']}, c={mc['arm_only_pass']})"
                if mc
                else ""
            )
            print(
                f"  {arm:22s}: {st['passed']:2d}/{st['total']:2d} ({st['accuracy_pct']:5.1f}%) "
                f"95% CI [{ci[0]:5.1f}%, {ci[1]:5.1f}%]{mc_str}"
            )
        print()


if __name__ == "__main__":
    main()

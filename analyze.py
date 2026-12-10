#!/usr/bin/env python3
"""
unhobble-bench analyzer: Aggregates JSONL benchmark runs into GitHub-Flavored
Markdown tables comparing accuracy, token overhead, latency, and cost per pass
across harness ablation arms and models.
"""

from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path
from typing import Any


ARM_ORDER = [
    "baseline",
    "double_check_prompt",
    "critical_must_boosters",
    "tight_token_budget",
    "per_step_reviewer",
]


def load_records(paths: list[Path]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for path in paths:
        if path.is_dir():
            for child in sorted(path.glob("*.jsonl")):
                records.extend(load_records([child]))
            continue
        with path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    records.append(json.loads(line))
    return records


def summarize(records: list[dict[str, Any]]) -> str:
    if not records:
        return "No benchmark records found.\n"

    grouped: dict[tuple[str, str], dict[str, list[dict[str, Any]]]] = (
        collections.defaultdict(lambda: collections.defaultdict(list))
    )
    for rec in records:
        key = (str(rec.get("provider", "unknown")), str(rec.get("model", "unknown")))
        arm = str(rec.get("arm", "unknown"))
        grouped[key][arm].append(rec)

    lines: list[str] = [
        "# unhobble-bench Results",
        "",
        f"Total evaluated task-arm runs: **{len(records)}**",
        "",
    ]

    for (provider, model) in sorted(grouped.keys()):
        arms_map = grouped[(provider, model)]
        base_recs = arms_map.get("baseline", [])
        base_acc = (
            100.0 * sum(1 for r in base_recs if r.get("passed")) / len(base_recs)
            if base_recs
            else None
        )
        base_toks = (
            sum(int(r.get("total_tokens", 0)) for r in base_recs) / len(base_recs)
            if base_recs
            else None
        )
        base_cost = (
            sum(float(r.get("estimated_cost_usd", 0.0)) for r in base_recs)
            if base_recs
            else None
        )

        lines.append(f"## {provider} / `{model}`")
        lines.append("")
        lines.append(
            "| Arm | Pass | Accuracy | Δ vs Baseline | Avg Tokens | Token Mult | Avg Latency | Total Cost | Cost / Pass |"
        )
        lines.append(
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"
        )

        ordered_arms = [a for a in ARM_ORDER if a in arms_map] + [
            a for a in sorted(arms_map.keys()) if a not in ARM_ORDER
        ]
        for arm in ordered_arms:
            recs = arms_map[arm]
            n = len(recs)
            passed = sum(1 for r in recs if r.get("passed"))
            acc = 100.0 * passed / n if n else 0.0
            avg_tok = sum(int(r.get("total_tokens", 0)) for r in recs) / n if n else 0.0
            avg_lat = sum(float(r.get("latency_s", 0.0)) for r in recs) / n if n else 0.0
            tot_cost = sum(float(r.get("estimated_cost_usd", 0.0)) for r in recs)

            if arm == "baseline" or base_acc is None:
                delta_str = "—"
            else:
                delta = acc - base_acc
                delta_str = f"{delta:+.1f} pp"

            if arm == "baseline" or not base_toks:
                tok_mult_str = "1.00x" if arm == "baseline" else "—"
            else:
                tok_mult_str = f"{avg_tok / base_toks:.2f}x"

            cost_per_pass = f"${tot_cost / passed:.5f}" if passed > 0 else "N/A"
            _ = base_cost  # reserved for future cost-multiplier column

            lines.append(
                f"| `{arm}` | {passed}/{n} | {acc:.1f}% | {delta_str} | "
                f"{avg_tok:.0f} | {tok_mult_str} | {avg_lat:.2f}s | "
                f"${tot_cost:.5f} | {cost_per_pass} |"
            )
        lines.append("")

    return "\n".join(lines) + "\n"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Analyze unhobble-bench JSONL results into Markdown tables."
    )
    parser.add_argument(
        "inputs",
        nargs="*",
        default=["results"],
        help="JSONL files or directories containing JSONL files (default: results).",
    )
    parser.add_argument(
        "--out",
        default="",
        help="Optional path to write the Markdown report.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    paths = [Path(p) for p in args.inputs]
    records = load_records(paths)
    report = summarize(records)
    print(report, end="")
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()

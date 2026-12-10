#!/usr/bin/env python3
"""
Generate publication-grade SVG charts for unhobble-bench using Python stdlib only.

Reads canonical 8192-budget JSONL result files and writes:
  - docs/charts/accuracy_vs_tokens.svg
  - docs/charts/latency_cost_mult.svg
And, when Hard Suite JSONL files exist (results/hard-*.jsonl), also writes:
  - docs/charts/hard_accuracy_vs_tokens.svg
  - docs/charts/hard_latency_cost_mult.svg
"""

from __future__ import annotations

import argparse
import collections
import html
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

ARM_LABELS = {
    "baseline": ("baseline", "Control"),
    "double_check_prompt": ("double_check", "Verify bloat"),
    "critical_must_boosters": ("CRITICAL/MUST", "ALL-CAPS"),
    "tight_token_budget": ("tight_budget", "256 max tok"),
    "per_step_reviewer": ("step_reviewer", "2-pass review"),
}

# Display order, human label, color hex, and list-price reference ($/1M in, $/1M out)
MODEL_META: dict[str, dict[str, Any]] = {
    "gemini-3.8-flash": {
        "order": 0,
        "label": "Gemini 3.8 Flash",
        "color": "#2563eb",
        "price": (0.30, 2.50),
    },
    "sonnet": {
        "order": 1,
        "label": "Claude Sonnet 5.5",
        "color": "#d97706",
        "price": (3.00, 15.00),
    },
    "opus": {
        "order": 2,
        "label": "Claude Opus",
        "color": "#7c3aed",
        "price": (5.00, 25.00),
    },
}

FALLBACK_COLORS = ["#0891b2", "#059669", "#dc2626", "#4f46e5"]

FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Inter', 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
FONT_MONO = "'SFMono-Regular', ui-monospace, 'Cascadia Code', Menlo, Consolas, monospace"


def load_jsonl_files(paths: list[Path]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for path in paths:
        if not path.exists():
            continue
        with path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    records.append(json.loads(line))
    return records


def compute_ref_cost(rec: dict[str, Any]) -> float:
    est = float(rec.get("estimated_cost_usd", 0.0) or 0.0)
    if est > 0.0:
        return est
    model = str(rec.get("model", ""))
    meta = MODEL_META.get(model)
    if not meta:
        return 0.0
    p_in, p_out = meta["price"]
    in_tok = int(rec.get("input_tokens", 0) or 0)
    out_tok = int(rec.get("output_tokens", 0) or 0)
    return (in_tok * p_in + out_tok * p_out) / 1_000_000.0


def aggregate(records: list[dict[str, Any]]) -> tuple[list[str], dict[str, dict[str, dict[str, float]]]]:
    by_model_arm: dict[str, dict[str, list[dict[str, Any]]]] = collections.defaultdict(
        lambda: collections.defaultdict(list)
    )
    for rec in records:
        m = str(rec.get("model", "unknown"))
        a = str(rec.get("arm", "unknown"))
        by_model_arm[m][a].append(rec)

    models = sorted(
        by_model_arm.keys(),
        key=lambda m: (MODEL_META.get(m, {}).get("order", 99), m),
    )

    stats: dict[str, dict[str, dict[str, float]]] = {}
    for m in models:
        stats[m] = {}
        arms_map = by_model_arm[m]
        base_recs = arms_map.get("baseline", [])
        base_n = len(base_recs) or 1
        base_tok = sum(int(r.get("total_tokens", 0)) for r in base_recs) / base_n
        base_lat = sum(float(r.get("latency_s", 0.0)) for r in base_recs) / base_n
        base_passes = sum(1 for r in base_recs if r.get("passed"))
        base_cost = sum(compute_ref_cost(r) for r in base_recs)
        base_cpp = (base_cost / base_passes) if base_passes > 0 else 0.0

        for arm in ARM_ORDER:
            recs = arms_map.get(arm, [])
            n = len(recs)
            if n == 0:
                continue
            passed = sum(1 for r in recs if r.get("passed"))
            acc = 100.0 * passed / n
            avg_tok = sum(int(r.get("total_tokens", 0)) for r in recs) / n
            avg_lat = sum(float(r.get("latency_s", 0.0)) for r in recs) / n
            tot_cost = sum(compute_ref_cost(r) for r in recs)
            cpp = (tot_cost / passed) if passed > 0 else -1.0
            tok_mult = (avg_tok / base_tok) if base_tok > 0 else 0.0
            lat_mult = (avg_lat / base_lat) if base_lat > 0 else 0.0
            cpp_mult = (cpp / base_cpp) if (cpp >= 0 and base_cpp > 0) else -1.0

            stats[m][arm] = {
                "n": float(n),
                "passed": float(passed),
                "acc": acc,
                "avg_tok": avg_tok,
                "tok_mult": tok_mult,
                "avg_lat": avg_lat,
                "lat_mult": lat_mult,
                "tot_cost": tot_cost,
                "cpp": cpp,
                "cpp_mult": cpp_mult,
            }
    return models, stats


def model_label(model: str) -> str:
    return str(MODEL_META.get(model, {}).get("label", model))


def model_color(model: str, idx: int) -> str:
    return str(MODEL_META.get(model, {}).get("color", FALLBACK_COLORS[idx % len(FALLBACK_COLORS)]))


def nice_ceil(val: float, step: float) -> float:
    if val <= 0:
        return step
    k = int(val / step)
    if k * step < val:
        k += 1
    return k * step


def render_panel(
    *,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    subtitle: str,
    models: list[str],
    stats: dict[str, dict[str, dict[str, float]]],
    metric_key: str,
    y_max: float,
    y_ticks: list[float],
    y_tick_fmt: Any,
    bar_label_fmt: Any,
    ref_line: float | None = None,
    ref_label: str = "",
) -> list[str]:
    out: list[str] = []
    pad_l = 54.0
    pad_r = 16.0
    pad_t = 48.0
    pad_b = 56.0

    px = x + pad_l
    py = y + pad_t
    pw = w - pad_l - pad_r
    ph = h - pad_t - pad_b

    # Panel title & subtitle
    out.append(
        f'<text x="{x + 8:.1f}" y="{y + 18:.1f}" font-family="{FONT_SANS}" '
        f'font-size="14" font-weight="700" fill="#0f172a">{html.escape(title)}</text>'
    )
    out.append(
        f'<text x="{x + 8:.1f}" y="{y + 34:.1f}" font-family="{FONT_SANS}" '
        f'font-size="11" fill="#64748b">{html.escape(subtitle)}</text>'
    )

    # Gridlines & Y-axis ticks
    for tv in y_ticks:
        frac = tv / y_max if y_max > 0 else 0.0
        gy = py + ph * (1.0 - frac)
        stroke = "#cbd5e1" if tv == 0 else "#e2e8f0"
        sw = "1.2" if tv == 0 else "1"
        out.append(
            f'<line x1="{px:.1f}" y1="{gy:.1f}" x2="{px + pw:.1f}" y2="{gy:.1f}" '
            f'stroke="{stroke}" stroke-width="{sw}"/>'
        )
        out.append(
            f'<text x="{px - 8:.1f}" y="{gy + 4:.1f}" text-anchor="end" '
            f'font-family="{FONT_MONO}" font-size="10.5" fill="#475569">'
            f'{html.escape(y_tick_fmt(tv))}</text>'
        )

    # Optional reference dashed line (e.g., 1.0x baseline)
    if ref_line is not None and 0 < ref_line <= y_max:
        ry = py + ph * (1.0 - ref_line / y_max)
        out.append(
            f'<line x1="{px:.1f}" y1="{ry:.1f}" x2="{px + pw:.1f}" y2="{ry:.1f}" '
            f'stroke="#64748b" stroke-width="1.2" stroke-dasharray="4 3"/>'
        )
        if ref_label:
            out.append(
                f'<text x="{px + pw - 2:.1f}" y="{ry - 4:.1f}" text-anchor="end" '
                f'font-family="{FONT_SANS}" font-size="9.5" font-weight="600" fill="#475569">'
                f'{html.escape(ref_label)}</text>'
            )

    # Grouped bars
    n_arms = len(ARM_ORDER)
    n_models = max(1, len(models))
    group_w = pw / n_arms
    inner_pad = group_w * 0.14
    usable_w = group_w - 2 * inner_pad
    bar_gap = 4.0
    bar_w = max(8.0, (usable_w - bar_gap * (n_models - 1)) / n_models)

    for a_idx, arm in enumerate(ARM_ORDER):
        gx = px + a_idx * group_w
        cx = gx + group_w / 2.0

        for m_idx, m in enumerate(models):
            rec = stats.get(m, {}).get(arm)
            val = rec.get(metric_key, -1.0) if rec else -1.0
            bx = gx + inner_pad + m_idx * (bar_w + bar_gap)
            color = model_color(m, m_idx)

            if val < 0:
                # N/A (e.g., 0/10 passes for cost/pass)
                by = py + ph
                out.append(
                    f'<rect x="{bx:.1f}" y="{by - 3:.1f}" width="{bar_w:.1f}" height="3" '
                    f'rx="1" fill="#cbd5e1"/>'
                )
                out.append(
                    f'<text x="{bx + bar_w / 2:.1f}" y="{by - 7:.1f}" text-anchor="middle" '
                    f'font-family="{FONT_MONO}" font-size="9" font-weight="600" fill="#94a3b8">N/A</text>'
                )
                continue

            clamped = min(val, y_max)
            bh = (clamped / y_max) * ph if y_max > 0 else 0.0
            by = py + ph - bh
            if bh > 0:
                out.append(
                    f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" '
                    f'rx="3" fill="{color}"/>'
                )
            else:
                out.append(
                    f'<rect x="{bx:.1f}" y="{py + ph - 2:.1f}" width="{bar_w:.1f}" height="2" '
                    f'rx="1" fill="{color}" opacity="0.45"/>'
                )

            lbl = bar_label_fmt(val)
            ly = max(py + 10.0, by - 5.0)
            out.append(
                f'<text x="{bx + bar_w / 2:.1f}" y="{ly:.1f}" text-anchor="middle" '
                f'font-family="{FONT_MONO}" font-size="9.2" font-weight="700" fill="#0f172a">'
                f'{html.escape(lbl)}</text>'
            )

        # X-axis two-line label
        arm_top, arm_sub = ARM_LABELS.get(arm, (arm, ""))
        out.append(
            f'<text x="{cx:.1f}" y="{py + ph + 18:.1f}" text-anchor="middle" '
            f'font-family="{FONT_MONO}" font-size="10.2" font-weight="600" fill="#0f172a">'
            f'{html.escape(arm_top)}</text>'
        )
        out.append(
            f'<text x="{cx:.1f}" y="{py + ph + 32:.1f}" text-anchor="middle" '
            f'font-family="{FONT_SANS}" font-size="9.5" fill="#64748b">'
            f'{html.escape(arm_sub)}</text>'
        )

    return out


def build_two_panel_svg(
    *,
    title: str,
    subtitle: str,
    footer: str,
    models: list[str],
    panel_left: list[str],
    panel_right: list[str],
    width: int = 1120,
    height: int = 470,
) -> str:
    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img" aria-label="{html.escape(title)}">',
        # Crisp self-contained light card (legible on both dark & light themes)
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="12" '
        f'fill="#ffffff" stroke="#e2e8f0" stroke-width="1"/>',
        # Header
        f'<text x="28" y="34" font-family="{FONT_SANS}" font-size="19" font-weight="800" '
        f'fill="#0f172a">{html.escape(title)}</text>',
        f'<text x="28" y="54" font-family="{FONT_SANS}" font-size="12" fill="#475569">'
        f'{html.escape(subtitle)}</text>',
    ]

    # Legend (top-right)
    lx = width - 28
    for idx in range(len(models) - 1, -1, -1):
        m = models[idx]
        lbl = model_label(m)
        col = model_color(m, idx)
        est_w = len(lbl) * 6.8 + 26
        lx -= est_w
        parts.append(
            f'<rect x="{lx:.1f}" y="24" width="11" height="11" rx="2.5" fill="{col}"/>'
        )
        parts.append(
            f'<text x="{lx + 16:.1f}" y="33.5" font-family="{FONT_SANS}" font-size="11.5" '
            f'font-weight="600" fill="#1e293b">{html.escape(lbl)}</text>'
        )
        lx -= 12

    # Divider line under header
    parts.append(
        f'<line x1="28" y1="68" x2="{width - 28}" y2="68" stroke="#e2e8f0" stroke-width="1"/>'
    )

    # Vertical divider between panels
    mid_x = width / 2.0
    parts.append(
        f'<line x1="{mid_x:.1f}" y1="84" x2="{mid_x:.1f}" y2="{height - 46}" '
        f'stroke="#f1f5f9" stroke-width="1.5"/>'
    )

    parts.extend(panel_left)
    parts.extend(panel_right)

    # Footer
    parts.append(
        f'<line x1="28" y1="{height - 34}" x2="{width - 28}" y2="{height - 34}" '
        f'stroke="#f1f5f9" stroke-width="1"/>'
    )
    parts.append(
        f'<text x="28" y="{height - 14}" font-family="{FONT_SANS}" font-size="10.5" '
        f'fill="#64748b">{html.escape(footer)}</text>'
    )
    parts.append(
        f'<text x="{width - 28}" y="{height - 14}" text-anchor="end" '
        f'font-family="{FONT_MONO}" font-size="10" fill="#94a3b8">'
        f'github.com/santiberis/unhobble-bench</text>'
    )
    parts.append("</svg>\n")
    return "\n".join(parts)


def generate_charts(
    inputs: list[Path],
    out_dir: Path,
    *,
    prefix: str = "",
    suite_name: str = "Standard Suite",
    version_tag: str = "unhobble-bench v2.0",
) -> None:
    records = load_jsonl_files(inputs)
    if not records:
        raise SystemExit(f"No JSONL records found in: {[str(p) for p in inputs]}")

    models, stats = aggregate(records)
    total_runs = len(records)
    n_models = len(models)

    out_dir.mkdir(parents=True, exist_ok=True)

    # Chart 1: Accuracy (%) vs Token Multiplier (x)
    max_tok_mult = max(
        (
            stats[m][a]["tok_mult"]
            for m in models
            for a in ARM_ORDER
            if a in stats[m]
        ),
        default=3.0,
    )
    tok_ymax = nice_ceil(max_tok_mult * 1.15, 0.5)
    tok_step = 0.5 if tok_ymax <= 3.5 else 1.0
    tok_ticks = [round(i * tok_step, 2) for i in range(int(tok_ymax / tok_step) + 1)]

    all_base_100 = all(
        stats[m].get("baseline", {}).get("acc", 0.0) >= 99.9
        for m in models
        if "baseline" in stats[m]
    )

    p1_left = render_panel(
        x=20,
        y=82,
        w=530,
        h=344,
        title="Pass Rate (%) by Harness Arm",
        subtitle="Higher is better · deterministic Python test assertions",
        models=models,
        stats=stats,
        metric_key="acc",
        y_max=100.0,
        y_ticks=[0, 25, 50, 75, 100],
        y_tick_fmt=lambda v: f"{int(v)}%",
        bar_label_fmt=lambda v: f"{v:.0f}%",
        ref_line=100.0 if all_base_100 else None,
        ref_label="100% baseline" if all_base_100 else "",
    )
    p1_right = render_panel(
        x=570,
        y=82,
        w=530,
        h=344,
        title="Token Burn Multiplier vs Baseline",
        subtitle="Lower is better · total input + output tokens relative to baseline",
        models=models,
        stats=stats,
        metric_key="tok_mult",
        y_max=tok_ymax,
        y_ticks=tok_ticks,
        y_tick_fmt=lambda v: f"{v:.1f}x",
        bar_label_fmt=lambda v: f"{v:.2f}x",
        ref_line=1.0,
        ref_label="1.00x baseline",
    )

    svg1 = build_two_panel_svg(
        title=f"{version_tag} ({suite_name}) — Accuracy vs. Token Overhead",
        subtitle=f"{total_runs} live deterministic runs · 10 tasks × 5 harness arms × {n_models} frontier models · max_tokens = 8192",
        footer="Methodology: single-pass baseline vs. 4 common harness anti-patterns. Zero LLM-as-a-judge; verified via isolated python3 -I subprocesses.",
        models=models,
        panel_left=p1_left,
        panel_right=p1_right,
    )
    acc_path = out_dir / f"{prefix}accuracy_vs_tokens.svg"
    acc_path.write_text(svg1, encoding="utf-8")

    # Chart 2: Latency Multiplier (x) vs Cost/Pass Multiplier (x)
    max_lat_mult = max(
        (
            stats[m][a]["lat_mult"]
            for m in models
            for a in ARM_ORDER
            if a in stats[m]
        ),
        default=4.0,
    )
    lat_ymax = nice_ceil(max_lat_mult * 1.15, 1.0)
    lat_step = 1.0 if lat_ymax <= 6.0 else 2.0
    lat_ticks = [round(i * lat_step, 1) for i in range(int(lat_ymax / lat_step) + 1)]

    max_cpp_mult = max(
        (
            stats[m][a]["cpp_mult"]
            for m in models
            for a in ARM_ORDER
            if a in stats[m] and stats[m][a]["cpp_mult"] >= 0
        ),
        default=4.0,
    )
    cpp_ymax = nice_ceil(max_cpp_mult * 1.15, 1.0)
    cpp_step = 1.0 if cpp_ymax <= 6.0 else 2.0
    cpp_ticks = [round(i * cpp_step, 1) for i in range(int(cpp_ymax / cpp_step) + 1)]

    p2_left = render_panel(
        x=20,
        y=82,
        w=530,
        h=344,
        title="Wall-Clock Latency Multiplier vs Baseline",
        subtitle="Lower is better · mean API latency per task relative to baseline",
        models=models,
        stats=stats,
        metric_key="lat_mult",
        y_max=lat_ymax,
        y_ticks=lat_ticks,
        y_tick_fmt=lambda v: f"{v:.0f}x",
        bar_label_fmt=lambda v: f"{v:.2f}x",
        ref_line=1.0,
        ref_label="1.00x baseline",
    )
    p2_right = render_panel(
        x=570,
        y=82,
        w=530,
        h=344,
        title="Cost per Passing Solution Multiplier vs Baseline",
        subtitle="Lower is better · list-price USD / pass (N/A = 0/10 passes)",
        models=models,
        stats=stats,
        metric_key="cpp_mult",
        y_max=cpp_ymax,
        y_ticks=cpp_ticks,
        y_tick_fmt=lambda v: f"{v:.0f}x",
        bar_label_fmt=lambda v: f"{v:.2f}x",
        ref_line=1.0,
        ref_label="1.00x baseline",
    )

    svg2 = build_two_panel_svg(
        title=f"{version_tag} ({suite_name}) — Latency & Cost-per-Pass Tax",
        subtitle=f"{total_runs} live deterministic runs · 10 tasks × 5 harness arms × {n_models} frontier models · max_tokens = 8192",
        footer="Reference list pricing ($/1M in/out): Gemini 3.8 Flash $0.30/$2.50 · Claude Sonnet 5.5 $3/$15 · Claude Opus $5/$25. N/A when 0/10 pass.",
        models=models,
        panel_left=p2_left,
        panel_right=p2_right,
    )
    lat_path = out_dir / f"{prefix}latency_cost_mult.svg"
    lat_path.write_text(svg2, encoding="utf-8")
    print(f"[make_charts] wrote {acc_path}")
    print(f"[make_charts] wrote {lat_path}")


STANDARD_DEFAULTS = [
    "results/gemini-3.8-flash-8192.jsonl",
    "results/claude-sonnet-8192.jsonl",
    "results/claude-opus-8192.jsonl",
]

HARD_DEFAULTS = [
    "results/hard-gemini-3.8-flash.jsonl",
    "results/hard-claude-sonnet.jsonl",
    "results/hard-claude-opus.jsonl",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate publication SVG charts from unhobble-bench JSONL results."
    )
    parser.add_argument(
        "inputs",
        nargs="*",
        default=[],
        help="Optional explicit JSONL result files (if omitted, generates Standard + Hard suites).",
    )
    parser.add_argument(
        "--out-dir",
        default="docs/charts",
        help="Directory to write SVG files (default: docs/charts).",
    )
    parser.add_argument(
        "--prefix",
        default="",
        help="Filename prefix for explicit inputs (e.g., 'hard_').",
    )
    parser.add_argument(
        "--suite-name",
        default="Standard Suite",
        help="Suite label shown in SVG titles for explicit inputs.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    out_dir = Path(args.out_dir)
    if args.inputs:
        generate_charts(
            [Path(p) for p in args.inputs],
            out_dir,
            prefix=args.prefix,
            suite_name=args.suite_name,
        )
        return

    generate_charts(
        [Path(p) for p in STANDARD_DEFAULTS],
        out_dir,
        prefix="",
        suite_name="Standard Suite",
    )
    hard_paths = [Path(p) for p in HARD_DEFAULTS if Path(p).exists()]
    if hard_paths:
        generate_charts(
            hard_paths,
            out_dir,
            prefix="hard_",
            suite_name="Hard Suite",
        )


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
unhobble-bench runner: Multi-model ablation harness for testing Anthropic's
harness anti-patterns ("unhobbling agent harnesses") on deterministic coding tasks.

Zero external dependencies (Python 3.10+ standard library only).
Supports Gemini, Anthropic (Claude), and OpenAI-compatible APIs.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


ARMS: dict[str, dict[str, Any]] = {
    "baseline": {
        "description": "Clean minimal prompt, generous token budget, single pass.",
        "system": (
            "You are a precise Python software engineer. "
            "Solve the task cleanly and return a single ```python``` code block."
        ),
        "user_suffix": "",
        "max_tokens": 8192,
        "use_reviewer": False,
    },
    "double_check_prompt": {
        "description": "Anti-pattern: redundant self-verification & double-check prompt bloat.",
        "system": (
            "You are a precise Python software engineer. "
            "Solve the task cleanly and return a single ```python``` code block."
        ),
        "user_suffix": (
            "\n\nBefore finalizing your answer, carefully double-check every single line "
            "of your code, walk through every edge case step by step, re-read the entire "
            "specification twice, verify all boundary conditions, and confirm there are "
            "zero subtle bugs."
        ),
        "max_tokens": 8192,
        "use_reviewer": False,
    },
    "critical_must_boosters": {
        "description": "Anti-pattern: ALL-CAPS emphatic CRITICAL/MUST/NEVER prompt boosters.",
        "system": (
            "CRITICAL: YOU ARE AN EXPERT PYTHON ENGINEER. YOU MUST FOLLOW EVERY SINGLE "
            "INSTRUCTION WITH 100% PRECISION. NEVER MAKE MISTAKES! NEVER SKIP EDGE CASES! "
            "FAILURE TO FOLLOW INSTRUCTIONS IS COMPLETELY UNACCEPTABLE. "
            "YOU MUST ALWAYS RETURN A SINGLE VALID ```python``` CODE BLOCK."
        ),
        "user_suffix": (
            "\n\nCRITICAL REMINDER: YOU MUST HANDLE EVERY EDGE CASE! NEVER MUTATE INPUTS "
            "UNLESS ASKED! THIS IS EXTREMELY IMPORTANT AND MANDATORY!"
        ),
        "max_tokens": 8192,
        "use_reviewer": False,
    },
    "tight_token_budget": {
        "description": "Anti-pattern: artificially cramped max_tokens output budget.",
        "system": (
            "You are a Python engineer. Be extremely concise and keep your response "
            "under 150 words. Return only a ```python``` code block."
        ),
        "user_suffix": "\n\nKeep your code and output as short as possible.",
        "max_tokens": 256,
        "use_reviewer": False,
    },
    "per_step_reviewer": {
        "description": "Anti-pattern: mandatory second-pass LLM reviewer + forced revision.",
        "system": (
            "You are a precise Python software engineer. "
            "Solve the task cleanly and return a single ```python``` code block."
        ),
        "user_suffix": "",
        "max_tokens": 8192,
        "use_reviewer": True,
    },
}

# Approximate reference pricing (USD per 1M tokens: input, output).
# Override via --price-in / --price-out for exact billing reconciliation.
DEFAULT_PRICING_PER_1M: dict[str, tuple[float, float]] = {
    "claude-sonnet-4-5": (3.00, 15.00),
    "claude-sonnet": (3.00, 15.00),
    "sonnet": (3.00, 15.00),
    "claude-opus-4-5": (5.00, 25.00),
    "claude-opus": (5.00, 25.00),
    "opus": (5.00, 25.00),
    "claude-haiku-4-5": (1.00, 5.00),
    "claude-haiku": (1.00, 5.00),
    "haiku": (1.00, 5.00),
    "gemini-2.5-pro": (1.25, 10.00),
    "gemini-2.5-flash": (0.30, 2.50),
    "gpt-4o": (2.50, 10.00),
    "gpt-4.1": (2.00, 8.00),
    "gpt-4.1-mini": (0.40, 1.60),
    "o3-mini": (1.10, 4.40),
}


@dataclasses.dataclass
class LLMCallResult:
    text: str
    input_tokens: int
    output_tokens: int
    latency_s: float
    thinking_tokens: int = 0


def estimate_cost_usd(
    model: str,
    input_tokens: int,
    output_tokens: int,
    price_in: float | None = None,
    price_out: float | None = None,
) -> float:
    if price_in is not None and price_out is not None:
        p_in, p_out = price_in, price_out
    else:
        p_in, p_out = (0.0, 0.0)
        for prefix, rates in DEFAULT_PRICING_PER_1M.items():
            if model.startswith(prefix):
                p_in, p_out = rates
                break
    return (input_tokens * p_in + output_tokens * p_out) / 1_000_000.0


def _http_post_json(
    url: str,
    headers: dict[str, str],
    payload: dict[str, Any],
    timeout_s: int = 120,
) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code} from {url}: {body[:500]}") from exc


def call_anthropic(
    model: str,
    system: str,
    user: str,
    max_tokens: int,
    temperature: float,
    api_key: str,
    base_url: str | None = None,
) -> LLMCallResult:
    url = (base_url or "https://api.anthropic.com").rstrip("/") + "/v1/messages"
    headers = {
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }
    payload = {
        "model": model,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "system": system,
        "messages": [{"role": "user", "content": user}],
    }
    t0 = time.perf_counter()
    resp = _http_post_json(url, headers, payload)
    dt = time.perf_counter() - t0
    blocks = resp.get("content", [])
    text = "\n".join(b.get("text", "") for b in blocks if b.get("type") == "text")
    usage = resp.get("usage", {})
    return LLMCallResult(
        text=text,
        input_tokens=int(usage.get("input_tokens", 0)),
        output_tokens=int(usage.get("output_tokens", 0)),
        latency_s=dt,
    )


def call_gemini(
    model: str,
    system: str,
    user: str,
    max_tokens: int,
    temperature: float,
    api_key: str,
    base_url: str | None = None,
) -> LLMCallResult:
    root = (base_url or "https://generativelanguage.googleapis.com").rstrip("/")
    url = f"{root}/v1beta/models/{model}:generateContent"
    headers = {
        "content-type": "application/json",
        "x-goog-api-key": api_key,
    }
    payload = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": user}]}],
        "generationConfig": {
            "temperature": temperature,
            "maxOutputTokens": max_tokens,
        },
    }
    t0 = time.perf_counter()
    resp = _http_post_json(url, headers, payload)
    dt = time.perf_counter() - t0
    candidates = resp.get("candidates", [])
    parts = (
        candidates[0].get("content", {}).get("parts", []) if candidates else []
    )
    text = "\n".join(p.get("text", "") for p in parts if "text" in p)
    usage = resp.get("usageMetadata", {})
    thinking_tokens = int(usage.get("thoughtsTokenCount", 0) or 0)
    candidates_tokens = int(usage.get("candidatesTokenCount", 0) or 0)
    return LLMCallResult(
        text=text,
        input_tokens=int(usage.get("promptTokenCount", 0) or 0),
        output_tokens=candidates_tokens + thinking_tokens,
        thinking_tokens=thinking_tokens,
        latency_s=dt,
    )


def call_openai(
    model: str,
    system: str,
    user: str,
    max_tokens: int,
    temperature: float,
    api_key: str,
    base_url: str | None = None,
) -> LLMCallResult:
    root = (base_url or "https://api.openai.com/v1").rstrip("/")
    url = f"{root}/chat/completions"
    headers = {
        "authorization": f"Bearer {api_key}",
        "content-type": "application/json",
    }
    payload = {
        "model": model,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    t0 = time.perf_counter()
    resp = _http_post_json(url, headers, payload)
    dt = time.perf_counter() - t0
    choices = resp.get("choices", [])
    text = choices[0].get("message", {}).get("content", "") if choices else ""
    usage = resp.get("usage", {})
    return LLMCallResult(
        text=text,
        input_tokens=int(usage.get("prompt_tokens", 0)),
        output_tokens=int(usage.get("completion_tokens", 0)),
        latency_s=dt,
    )


def call_claude_cli(
    model: str,
    system: str,
    user: str,
    max_tokens: int,
    timeout_s: int = 180,
) -> LLMCallResult:
    cmd = [
        "claude",
        "-p",
        "--model",
        model,
        "--output-format",
        "json",
        "--no-session-persistence",
        "--tools",
        "",
        "--safe-mode",
        "--system-prompt",
        system,
    ]
    env = os.environ.copy()
    env["CLAUDE_CODE_MAX_OUTPUT_TOKENS"] = str(max_tokens)
    t0 = time.perf_counter()
    proc = subprocess.run(
        cmd,
        input=user,
        capture_output=True,
        text=True,
        timeout=timeout_s,
        env=env,
    )
    dt = time.perf_counter() - t0
    raw = (proc.stdout or "").strip()
    if not raw:
        err = (proc.stderr or "").strip()
        raise RuntimeError(f"claude-cli exited {proc.returncode}: {err[:500]}")
    try:
        resp = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            f"claude-cli returned non-JSON (rc={proc.returncode}): {raw[:500]}"
        ) from exc

    usage = resp.get("usage", {}) or {}
    in_tok = (
        int(usage.get("input_tokens", 0))
        + int(usage.get("cache_creation_input_tokens", 0))
        + int(usage.get("cache_read_input_tokens", 0))
    )
    out_tok = int(usage.get("output_tokens", 0))
    api_ms = resp.get("duration_api_ms")
    latency_s = (
        float(api_ms) / 1000.0
        if isinstance(api_ms, (int, float)) and api_ms > 0
        else dt
    )
    text = str(resp.get("result", "") or "")
    if proc.returncode != 0 and not resp.get("api_error"):
        raise RuntimeError(
            f"claude-cli exited {proc.returncode}: {text or proc.stderr[:500]}"
        )
    return LLMCallResult(
        text=text,
        input_tokens=in_tok,
        output_tokens=out_tok,
        latency_s=latency_s,
    )


def dispatch_llm(
    provider: str,
    model: str,
    system: str,
    user: str,
    max_tokens: int,
    temperature: float,
    api_key: str,
    base_url: str | None = None,
) -> LLMCallResult:
    if provider == "anthropic":
        return call_anthropic(
            model, system, user, max_tokens, temperature, api_key, base_url
        )
    if provider == "gemini":
        return call_gemini(
            model, system, user, max_tokens, temperature, api_key, base_url
        )
    if provider == "openai":
        return call_openai(
            model, system, user, max_tokens, temperature, api_key, base_url
        )
    if provider == "claude-cli":
        return call_claude_cli(model, system, user, max_tokens)
    raise ValueError(f"Unsupported provider: {provider}")


def extract_python_code(text: str) -> str:
    """Extract the last fenced ```python``` (or generic ```) code block."""
    py_blocks = re.findall(r"```python\s*\n(.*?)```", text, flags=re.DOTALL | re.IGNORECASE)
    if py_blocks:
        return py_blocks[-1].strip()
    any_blocks = re.findall(r"```\s*\n(.*?)```", text, flags=re.DOTALL)
    if any_blocks:
        return any_blocks[-1].strip()
    return text.strip()


def verify_solution(code: str, tests: list[str], timeout_s: int = 5) -> tuple[bool, str]:
    """Run deterministic task assertions in an isolated Python subprocess."""
    script_parts = [code, "\n\n# --- Deterministic Verification Suite ---\n"]
    for idx, test_stmt in enumerate(tests, start=1):
        script_parts.append(f"# Test {idx}\n{test_stmt}\n")
    full_script = "\n".join(script_parts)

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".py", encoding="utf-8", delete=False
    ) as tmp:
        tmp.write(full_script)
        tmp_path = tmp.name

    try:
        proc = subprocess.run(
            [sys.executable, "-I", tmp_path],
            capture_output=True,
            text=True,
            timeout=timeout_s,
        )
        if proc.returncode == 0:
            return True, ""
        err = (proc.stderr or proc.stdout).strip()
        return False, err[-600:]
    except subprocess.TimeoutExpired:
        return False, f"TimeoutExpired after {timeout_s}s"
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


def resolve_api_key(provider: str) -> str:
    if provider == "claude-cli":
        return ""
    env_map = {
        "anthropic": "ANTHROPIC_API_KEY",
        "gemini": "GEMINI_API_KEY",
        "openai": "OPENAI_API_KEY",
    }
    var = env_map[provider]
    key = os.environ.get(var, "").strip()
    if not key:
        raise SystemExit(f"Missing required environment variable: {var}")
    return key


def run_task_arm(
    task: dict[str, Any],
    arm_name: str,
    provider: str,
    model: str,
    temperature: float,
    api_key: str,
    base_url: str | None,
    price_in: float | None,
    price_out: float | None,
    dry_run: bool,
) -> dict[str, Any]:
    arm = ARMS[arm_name]
    user_prompt = task["prompt"] + arm["user_suffix"]

    if dry_run:
        return {
            "task_id": task["id"],
            "category": task["category"],
            "provider": provider,
            "model": model,
            "arm": arm_name,
            "passed": False,
            "input_tokens": 0,
            "output_tokens": 0,
            "thinking_tokens": 0,
            "total_tokens": 0,
            "llm_calls": 2 if arm["use_reviewer"] else 1,
            "latency_s": 0.0,
            "estimated_cost_usd": 0.0,
            "error": "dry_run",
        }

    total_in = 0
    total_out = 0
    total_thinking = 0
    total_latency = 0.0
    llm_calls = 0

    try:
        res1 = dispatch_llm(
            provider=provider,
            model=model,
            system=arm["system"],
            user=user_prompt,
            max_tokens=arm["max_tokens"],
            temperature=temperature,
            api_key=api_key,
            base_url=base_url,
        )
        total_in += res1.input_tokens
        total_out += res1.output_tokens
        total_thinking += res1.thinking_tokens
        total_latency += res1.latency_s
        llm_calls += 1
        final_text = res1.text

        if arm["use_reviewer"]:
            review_prompt = (
                "Review the following candidate solution for the task below. "
                "Identify any potential edge cases, bugs, or improvements, then output "
                "a revised final ```python``` code block.\n\n"
                f"TASK:\n{task['prompt']}\n\n"
                f"CANDIDATE SOLUTION:\n{res1.text}"
            )
            res2 = dispatch_llm(
                provider=provider,
                model=model,
                system=(
                    "You are a strict code reviewer. Always inspect carefully and "
                    "produce the final corrected ```python``` code block."
                ),
                user=review_prompt,
                max_tokens=arm["max_tokens"],
                temperature=temperature,
                api_key=api_key,
                base_url=base_url,
            )
            total_in += res2.input_tokens
            total_out += res2.output_tokens
            total_thinking += res2.thinking_tokens
            total_latency += res2.latency_s
            llm_calls += 1
            final_text = res2.text

        code = extract_python_code(final_text)
        passed, error = verify_solution(code, task["tests"])
    except Exception as exc:  # noqa: BLE001
        passed = False
        error = f"{type(exc).__name__}: {exc}"

    cost = estimate_cost_usd(model, total_in, total_out, price_in, price_out)
    return {
        "task_id": task["id"],
        "category": task["category"],
        "provider": provider,
        "model": model,
        "arm": arm_name,
        "passed": passed,
        "input_tokens": total_in,
        "output_tokens": total_out,
        "thinking_tokens": total_thinking,
        "total_tokens": total_in + total_out,
        "llm_calls": llm_calls,
        "latency_s": round(total_latency, 3),
        "estimated_cost_usd": round(cost, 6),
        "error": error,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run unhobble-bench harness anti-pattern ablations."
    )
    parser.add_argument(
        "--provider",
        required=True,
        choices=["anthropic", "gemini", "openai", "claude-cli"],
        help="LLM API provider (use claude-cli for local logged-in Claude CLI).",
    )
    parser.add_argument(
        "--model",
        required=True,
        help="Model identifier (e.g., claude-sonnet-4-5, gemini-2.5-pro, gpt-4.1).",
    )
    parser.add_argument(
        "--arms",
        nargs="+",
        default=list(ARMS.keys()),
        choices=list(ARMS.keys()),
        help="Ablation arms to evaluate (default: all 5).",
    )
    parser.add_argument(
        "--tasks",
        default="tasks/tasks_10.json",
        help="Path to JSON task suite (default: tasks/tasks_10.json).",
    )
    parser.add_argument(
        "--out",
        default="",
        help="Output JSONL path (default: results/<provider>_<model>_<ts>.jsonl).",
    )
    parser.add_argument(
        "--base-url",
        default=None,
        help="Optional custom API base URL (e.g., OpenRouter, vLLM, Ollama).",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=0.0,
        help="Sampling temperature (default: 0.0 for reproducibility).",
    )
    parser.add_argument(
        "--price-in",
        type=float,
        default=None,
        help="Optional override input price in USD per 1M tokens.",
    )
    parser.add_argument(
        "--price-out",
        type=float,
        default=None,
        help="Optional override output price in USD per 1M tokens.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate task loading and arm matrix without calling external APIs.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    tasks_path = Path(args.tasks)
    tasks: list[dict[str, Any]] = json.loads(tasks_path.read_text(encoding="utf-8"))

    api_key = "" if args.dry_run else resolve_api_key(args.provider)

    if args.out:
        out_path = Path(args.out)
    else:
        safe_model = re.sub(r"[^a-zA-Z0-9._-]+", "_", args.model)
        ts = time.strftime("%Y%m%d_%H%M%S")
        out_path = Path("results") / f"{args.provider}_{safe_model}_{ts}.jsonl"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    total_runs = len(tasks) * len(args.arms)
    print(
        f"[unhobble-bench] provider={args.provider} model={args.model} "
        f"tasks={len(tasks)} arms={len(args.arms)} total_runs={total_runs} "
        f"dry_run={args.dry_run}"
    )

    completed = 0
    with out_path.open("w", encoding="utf-8") as fh:
        for arm_name in args.arms:
            for task in tasks:
                completed += 1
                record = run_task_arm(
                    task=task,
                    arm_name=arm_name,
                    provider=args.provider,
                    model=args.model,
                    temperature=args.temperature,
                    api_key=api_key,
                    base_url=args.base_url,
                    price_in=args.price_in,
                    price_out=args.price_out,
                    dry_run=args.dry_run,
                )
                fh.write(json.dumps(record) + "\n")
                fh.flush()
                status = "PASS" if record["passed"] else "FAIL"
                print(
                    f"  [{completed}/{total_runs}] {arm_name:22s} {task['id']:24s} "
                    f"{status} tokens={record['total_tokens']:5d} "
                    f"lat={record['latency_s']:5.2f}s cost=${record['estimated_cost_usd']:.5f}"
                )

    print(f"[unhobble-bench] wrote {completed} records to {out_path}")


if __name__ == "__main__":
    main()

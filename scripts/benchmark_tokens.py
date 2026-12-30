#!/usr/bin/env python3
"""IT Engine Lab — Deterministic token & log-savings benchmark.

Measures static context sizes (AGENTS.md, GEMINI.md, and all SKILL.md YAML
descriptions) compared against the pre-optimization 97427ec baseline, plus live
stdout reduction via the `agy_hooks.py exec-test` log filter.

Falls back cleanly to verified 97427ec baseline byte counts in shallow clones.
"""

from __future__ import annotations

import argparse
import base64
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent.parent
BASELINE_REF = "97427ec"
BASELINE_FALLBACK = {
    "agents_md": 9286,
    "gemini_md": 1588,
    "skill_descs": 13657,
}


def norm_bytes(text: str) -> int:
    return len(text.replace("\r\n", "\n").encode("utf-8"))


def est_tokens(n_bytes: int) -> int:
    return math.ceil(n_bytes / 4) if n_bytes > 0 else 0


def pct_saved(before: int, after: int) -> float:
    if before <= 0:
        return 0.0
    return round(((before - after) / before) * 100.0, 1)


def extract_skill_desc(skill_md_text: str) -> str:
    lines = skill_md_text.splitlines()
    if not lines or lines[0].strip() != "---":
        return ""
    end_idx = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end_idx is None:
        return ""
    fm_lines = lines[1:end_idx]
    i = 0
    while i < len(fm_lines):
        line = fm_lines[i]
        if line.startswith("description:"):
            val = line.split(":", 1)[1].strip()
            if val in (">-", ">", "|-", "|"):
                block: list[str] = []
                i += 1
                while i < len(fm_lines) and (fm_lines[i].startswith("  ") or not fm_lines[i].strip()):
                    block.append(fm_lines[i].strip())
                    i += 1
                return " ".join(b for b in block if b)
            if val.startswith('"') and val.endswith('"'):
                try:
                    return str(json.loads(val))
                except Exception:
                    return val[1:-1]
            if val.startswith("'") and val.endswith("'"):
                return val[1:-1]
            return val
        i += 1
    return ""


def _git_text(spec: str) -> str | None:
    try:
        proc = subprocess.run(
            ["git", "show", spec],
            cwd=str(ROOT),
            capture_output=True,
            timeout=10,
        )
        if proc.returncode != 0:
            return None
        return proc.stdout.decode("utf-8", errors="replace")
    except Exception:
        return None


def measure_baseline() -> tuple[dict[str, int], str]:
    agents_old = _git_text(f"{BASELINE_REF}:AGENTS.md")
    gemini_old = _git_text(f"{BASELINE_REF}:GEMINI.md")
    if agents_old is None or gemini_old is None:
        return dict(BASELINE_FALLBACK), f"fallback:{BASELINE_REF}"

    try:
        ls_proc = subprocess.run(
            ["git", "ls-tree", "-r", "--name-only", BASELINE_REF, ".agents/skills"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=10,
        )
    except Exception:
        ls_proc = None

    if not ls_proc or ls_proc.returncode != 0:
        return dict(BASELINE_FALLBACK), f"fallback:{BASELINE_REF}"

    skill_paths = [p.strip() for p in ls_proc.stdout.splitlines() if p.strip().endswith("/SKILL.md")]
    if not skill_paths:
        return dict(BASELINE_FALLBACK), f"fallback:{BASELINE_REF}"

    desc_bytes = 0
    for sp in sorted(skill_paths):
        raw = _git_text(f"{BASELINE_REF}:{sp}")
        if raw is None:
            return dict(BASELINE_FALLBACK), f"fallback:{BASELINE_REF}"
        desc_bytes += norm_bytes(extract_skill_desc(raw))

    return (
        {
            "agents_md": norm_bytes(agents_old),
            "gemini_md": norm_bytes(gemini_old),
            "skill_descs": desc_bytes,
        },
        f"git:{BASELINE_REF}",
    )


def measure_current() -> dict[str, int]:
    agents_txt = (ROOT / "AGENTS.md").read_text(encoding="utf-8", errors="replace")
    gemini_txt = (ROOT / "GEMINI.md").read_text(encoding="utf-8", errors="replace")
    skill_files = sorted((ROOT / ".agents" / "skills").glob("*/SKILL.md"))
    desc_bytes = sum(
        norm_bytes(extract_skill_desc(sf.read_text(encoding="utf-8", errors="replace")))
        for sf in skill_files
    )
    agent_files = sorted((ROOT / ".agents" / "agents").glob("*.md"))
    agent_desc_bytes = sum(
        norm_bytes(extract_skill_desc(af.read_text(encoding="utf-8", errors="replace")))
        for af in agent_files
    )
    return {
        "agents_md": norm_bytes(agents_txt),
        "gemini_md": norm_bytes(gemini_txt),
        "skill_descs": desc_bytes,
        "skills_count": len(skill_files),
        "agent_descs": agent_desc_bytes,
        "agents_count": len(agent_files),
    }


def make_metric(before_bytes: int, after_bytes: int) -> dict[str, Any]:
    return {
        "before_bytes": before_bytes,
        "after_bytes": after_bytes,
        "saved_bytes": before_bytes - after_bytes,
        "before_tokens": est_tokens(before_bytes),
        "after_tokens": est_tokens(after_bytes),
        "saved_tokens": est_tokens(before_bytes) - est_tokens(after_bytes),
        "saved_pct": pct_saved(before_bytes, after_bytes),
    }


def measure_exec_test() -> dict[str, Any]:
    hook_py = ROOT / ".agents" / "scripts" / "agy_hooks.py"
    with tempfile.TemporaryDirectory() as tmp_str:
        tmp_dir = Path(tmp_str)
        (tmp_dir / "harness" / "state").mkdir(parents=True, exist_ok=True)
        emitter = tmp_dir / "emit_verbose_tests.py"
        emitter.write_text(
            "\n".join(
                [
                    "for i in range(1, 156):",
                    '    print(f"tests/test_suite_{i:03d}.py::test_contract_validation_case_{i:03d} PASSED   [100%]")',
                    'print("155 passed in 0.42s")',
                ]
            )
            + "\n",
            encoding="utf-8",
         newline="\n")
        env = os.environ.copy()
        env["IT_ENGINE_LAB_AUDIT"] = "0"

        p_raw = subprocess.run(
            [sys.executable, str(emitter)],
            cwd=str(tmp_dir),
            capture_output=True,
            text=True,
            env=env,
            timeout=15,
        )
        raw_out = p_raw.stdout + p_raw.stderr
        raw_bytes = norm_bytes(raw_out)

        log_f = tmp_dir / "harness" / "state" / "last-test-output.log"
        cmd_str = f'"{sys.executable}" "{emitter}"'
        b64_cmd = base64.b64encode(cmd_str.encode("utf-8")).decode("ascii")
        p_flt = subprocess.run(
            [
                sys.executable,
                str(hook_py),
                "exec-test",
                "--log",
                str(log_f),
                "--cwd",
                str(tmp_dir),
                "--cmd-b64",
                b64_cmd,
            ],
            cwd=str(tmp_dir),
            capture_output=True,
            text=True,
            env=env,
            timeout=15,
        )
        flt_out = p_flt.stdout + p_flt.stderr
        flt_bytes = norm_bytes(flt_out)

    return {
        "raw_bytes": raw_bytes,
        "filtered_bytes": flt_bytes,
        "saved_bytes": raw_bytes - flt_bytes,
        "raw_tokens": est_tokens(raw_bytes),
        "filtered_tokens": est_tokens(flt_bytes),
        "saved_tokens": est_tokens(raw_bytes) - est_tokens(flt_bytes),
        "saved_pct": pct_saved(raw_bytes, flt_bytes),
    }


def collect_benchmark() -> dict[str, Any]:
    before, src = measure_baseline()
    after = measure_current()

    agents_m = make_metric(before["agents_md"], after["agents_md"])
    gemini_m = make_metric(before["gemini_md"], after["gemini_md"])
    skills_m = make_metric(before["skill_descs"], after["skill_descs"])

    total_before_b = before["agents_md"] + before["gemini_md"] + before["skill_descs"]
    total_after_b = after["agents_md"] + after["gemini_md"] + after["skill_descs"]
    total_m = make_metric(total_before_b, total_after_b)

    dup_before_b = (before["agents_md"] + before["skill_descs"]) * 2 + before["gemini_md"]
    dup_m = make_metric(dup_before_b, total_after_b)

    exec_m = measure_exec_test()

    return {
        "baseline_source": src,
        "bytes_per_token_estimate": 4,
        "skills_count": after["skills_count"],
        "agents_count": after["agents_count"],
        "agent_descs": {"bytes": after["agent_descs"], "tokens": est_tokens(after["agent_descs"])},
        "static": {
            "agents_md": agents_m,
            "gemini_md": gemini_m,
            "skill_descs": skills_m,
            "total": total_m,
            "session_20_turns": {
                "before_tokens": total_m["before_tokens"] * 20,
                "after_tokens": total_m["after_tokens"] * 20,
                "saved_tokens": total_m["saved_tokens"] * 20,
                "saved_pct": total_m["saved_pct"],
            },
            "duplicate_vs_single_turn": dup_m,
        },
        "exec_test": exec_m,
    }


def print_markdown(res: dict[str, Any]) -> None:
    st = res["static"]
    ex = res["exec_test"]
    s20 = st["session_20_turns"]
    dup = st["duplicate_vs_single_turn"]

    from harness_meta import HARNESS_VERSION  # noqa: E402

    print(f"# Benchmark de Ahorro de Tokens — IT Engine Lab (base: {res['baseline_source']}, ~4 B/token)")
    print("")
    print(f"| Métrica | Antes (97427ec) | Ahora (v{HARNESS_VERSION}) | Ahorro |")
    print("|---|---:|---:|---:|")
    for label, key in (
        ("`AGENTS.md` (por turno)", "agents_md"),
        ("`GEMINI.md` (por turno)", "gemini_md"),
        (f"{res['skills_count']} descripciones de skills", "skill_descs"),
        ("**Total contexto estático / turno**", "total"),
    ):
        m = st[key]
        print(
            f"| {label} | {m['before_bytes']:,} B (~{m['before_tokens']:,} tok) "
            f"| {m['after_bytes']:,} B (~{m['after_tokens']:,} tok) "
            f"| **-{m['saved_pct']}%** (-{m['saved_tokens']:,} tok) |"
        )
    print(
        f"| **Sesión de 20 turnos** | ~{s20['before_tokens']:,} tok "
        f"| ~{s20['after_tokens']:,} tok "
        f"| **-{s20['saved_pct']}%** (-{s20['saved_tokens']:,} tok) |"
    )
    print(
        f"| Pausando plugin duplicado (vs doble carga) | ~{dup['before_tokens']:,} tok/turno "
        f"| ~{dup['after_tokens']:,} tok/turno "
        f"| **-{dup['saved_pct']}%** (-{dup['saved_tokens']:,} tok) |"
    )
    print(
        f"| Filtro `exec-test` (155 pruebas en vivo) | {ex['raw_bytes']:,} B (~{ex['raw_tokens']:,} tok) "
        f"| {ex['filtered_bytes']:,} B (~{ex['filtered_tokens']:,} tok) "
        f"| **-{ex['saved_pct']}%** (-{ex['saved_tokens']:,} tok) |"
    )
    if "agent_descs" in res:
        ad = res["agent_descs"]
        print(f"| {res['agents_count']} descripciones de subagentes | — | {ad['bytes']:,} B (~{ad['tokens']:,} tok) | Compactado <=95c |")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="IT Engine Lab token & exec-test benchmark")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    args = parser.parse_args(argv)
    res = collect_benchmark()
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print_markdown(res)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

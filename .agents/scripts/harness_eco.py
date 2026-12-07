#!/usr/bin/env python3
"""IT Engine Lab — Ultra-Eco Token Auditor & Compact Session Handoff Engine (v5.6.0).

Pure Python 3 stdlib helpers for:
  - token-audit: exact per-turn token breakdown across workspace + ~/.gemini/config/plugins/*
  - handoff:     <=35-line HANDOFF.md (~250 tok) for zero-loss /compact or fresh chats
"""

from __future__ import annotations

import json
import math
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from harness_gates import evaluate_gates


def _est_tokens(n_bytes: int) -> int:
    return math.ceil(n_bytes / 4) if n_bytes > 0 else 0


def _extract_skill_desc(skill_md: Path) -> str:
    try:
        lines = skill_md.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return ""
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


def _measure_skills_dir(skills_dir: Path) -> tuple[int, int]:
    if not skills_dir.is_dir():
        return 0, 0
    count = 0
    total_bytes = 0
    for smd in sorted(skills_dir.rglob("SKILL.md")):
        count += 1
        desc = _extract_skill_desc(smd)
        # Count name + path overhead + description as injected per turn
        entry_str = f"{smd.parent.name}: {desc}"
        total_bytes += len(entry_str.encode("utf-8"))
    return count, total_bytes


def _norm_file_bytes(path: Path) -> int:
    if not path.is_file():
        return 0
    try:
        return len(path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").encode("utf-8"))
    except OSError:
        return 0


def audit_token_footprint(
    project_root: Path,
    harness_root: Path,
    plugins_dir: Path | None = None,
) -> dict[str, Any]:
    """Audit exact per-turn static token sources across workspace and installed global plugins."""
    p_root = project_root.resolve()
    p_plugins = plugins_dir if plugins_dir is not None else (Path.home() / ".gemini" / "config" / "plugins")

    ws_agents_b = _norm_file_bytes(p_root / "AGENTS.md")
    ws_gemini_b = _norm_file_bytes(p_root / "GEMINI.md")
    ws_skills_n, ws_skills_b = _measure_skills_dir(p_root / ".agents" / "skills")
    ws_total_b = ws_agents_b + ws_gemini_b + ws_skills_b

    sources: list[dict[str, Any]] = [
        {"name": "workspace:AGENTS.md", "kind": "workspace", "enabled": True, "skills": 0, "bytes": ws_agents_b, "tokens": _est_tokens(ws_agents_b)},
        {"name": "workspace:GEMINI.md", "kind": "workspace", "enabled": True, "skills": 0, "bytes": ws_gemini_b, "tokens": _est_tokens(ws_gemini_b)},
        {"name": f"workspace:.agents/skills ({ws_skills_n})", "kind": "workspace", "enabled": True, "skills": ws_skills_n, "bytes": ws_skills_b, "tokens": _est_tokens(ws_skills_b)},
    ]

    plugin_total_b = 0
    dup_it_engine = False
    dup_bytes = 0
    heavy_third_party: list[dict[str, Any]] = []

    if p_plugins.is_dir():
        for pd in sorted(p for p in p_plugins.iterdir() if p.is_dir()):
            pjson = pd / "plugin.json"
            disabled = False
            if pjson.is_file():
                try:
                    pdata = json.loads(pjson.read_text(encoding="utf-8", errors="replace"))
                    disabled = bool(pdata.get("disabled", False))
                except Exception:
                    pass
            sk_n, sk_b = _measure_skills_dir(pd / "skills")
            rules_b = _norm_file_bytes(pd / "rules" / "AGENTS.md")
            p_bytes = sk_b + rules_b
            entry = {
                "name": f"plugin:{pd.name}",
                "plugin": pd.name,
                "kind": "plugin",
                "enabled": not disabled,
                "skills": sk_n,
                "bytes": p_bytes,
                "tokens": _est_tokens(p_bytes),
            }
            sources.append(entry)
            if not disabled and p_bytes > 0:
                plugin_total_b += p_bytes
                if pd.name == "it-engine-lab" and ws_skills_n > 0:
                    dup_it_engine = True
                    dup_bytes = p_bytes
                elif pd.name != "it-engine-lab" and sk_n >= 10:
                    heavy_third_party.append(entry)

    total_b = ws_total_b + plugin_total_b
    third_party_b = sum(int(x["bytes"]) for x in heavy_third_party)
    potential_saved_b = dup_bytes + third_party_b

    recs: list[str] = []
    if dup_it_engine:
        recs.append(
            f"Doble carga it-engine-lab (+{_est_tokens(dup_bytes)} tok/turno): ejecuta "
            "`python scripts/install_antigravity.py --pause-plugin` mientras editas este repo."
        )
    if heavy_third_party:
        names = ", ".join(f"{x['plugin']} ({x['skills']} skills, ~{x['tokens']} tok)" for x in heavy_third_party)
        recs.append(
            f"Plugins ajenos pesados activos (+{_est_tokens(third_party_b)} tok/turno): {names}. "
            "Desactívalos temporalmente en Plugins Manager cuando no los uses."
        )
    if not recs:
        recs.append("Consumo estático óptimo: sin duplicación ni plugins pesados ociosos.")

    sources.sort(key=lambda x: (-int(x["enabled"]), -int(x["bytes"])))
    return {
        "workspace": str(p_root),
        "workspace_bytes": ws_total_b,
        "workspace_tokens_per_turn": _est_tokens(ws_total_b),
        "plugins_bytes": plugin_total_b,
        "plugins_tokens_per_turn": _est_tokens(plugin_total_b),
        "total_bytes": total_b,
        "total_tokens_per_turn": _est_tokens(total_b),
        "duplicate_it_engine_lab": dup_it_engine,
        "duplicate_tokens_per_turn": _est_tokens(dup_bytes),
        "heavy_third_party_plugins": [x["plugin"] for x in heavy_third_party],
        "potential_savings_tokens_per_turn": _est_tokens(potential_saved_b),
        "sources": sources,
        "recommendations": recs,
    }


def _git_lines(project_root: Path, git_args: list[str], limit: int) -> list[str]:
    try:
        proc = subprocess.run(
            ["git", "-C", str(project_root), *git_args],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if proc.returncode != 0:
            return []
        return [ln.rstrip() for ln in proc.stdout.splitlines() if ln.strip()][:limit]
    except Exception:
        return []


def generate_handoff_snapshot(
    project_root: Path,
    harness_root: Path,
    out_path: Path | None = None,
) -> dict[str, Any]:
    """Generate a <=35-line HANDOFF.md (~250 tokens) for zero-loss /compact or fresh chat continuity."""
    p_root = project_root.resolve()
    dest = out_path or (p_root / "harness" / "state" / "HANDOFF.md")
    gates = evaluate_gates(p_root, gate_filter="all")
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    branch_l = _git_lines(p_root, ["rev-parse", "--abbrev-ref", "HEAD"], 1)
    branch = branch_l[0] if branch_l else "n/a"
    commits = _git_lines(p_root, ["log", "-n", "4", "--oneline"], 4)
    diff_stat = _git_lines(p_root, ["status", "--short"], 6)

    next_action = "-"
    prog_file = p_root / "harness" / "state" / "PROGRESS.md"
    if prog_file.is_file():
        for ln in prog_file.read_text(encoding="utf-8", errors="replace").splitlines()[:25]:
            if ln.startswith("next:"):
                next_action = ln.split(":", 1)[1].strip().strip('"')
                break

    test_tail = "sin log reciente"
    tlog = p_root / "harness" / "state" / "last-test-output.log"
    if tlog.is_file():
        tlines = [x.strip() for x in tlog.read_text(encoding="utf-8", errors="replace").splitlines() if x.strip()]
        if tlines:
            test_tail = tlines[-1][:140]

    gate_strip = " ".join(f"{g['gate']}:{g['status']}" for g in gates.get("gates", []))
    lines: list[str] = [
        f"# Session Handoff — {gates.get('project', p_root.name)} ({now_iso})",
        f"- **Branch:** `{branch}` | **Phase:** `{gates.get('phase', 0)}/7` | **Gates:** `{gate_strip}`",
        f"- **Next:** {next_action}",
        f"- **Last Test:** `{test_tail}`",
        "",
        "## Recent Commits",
    ]
    lines.extend([f"- `{c}`" for c in commits] or ["- (sin commits detectados)"])
    lines.append("")
    lines.append("## Working Tree")
    lines.extend([f"- `{d}`" for d in diff_stat] or ["- limpio (`git status` sin cambios pendientes)"])
    lines.extend(
        [
            "",
            "## Resume Prompt",
            "- Lee solo este `HANDOFF.md` y `harness/state/PROGRESS.md` para continuar en chat limpio o tras `/compact`.",
        ]
    )

    content = "\n".join(lines[:35]) + "\n"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(content, encoding="utf-8")
    n_bytes = len(content.encode("utf-8"))
    return {
        "ok": True,
        "path": str(dest),
        "lines": len(content.splitlines()),
        "bytes": n_bytes,
        "est_tokens": _est_tokens(n_bytes),
    }

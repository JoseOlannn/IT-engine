#!/usr/bin/env python3
"""IT Engine Lab — Ultra-Eco Static Token Auditor & Session Handoff Generator.

Pure Python 3 stdlib. Depends only on `harness_gates.evaluate_gates` and the
lightweight `office_mcp_schema.measure_mcp_surface` contract (no import of
`office_mcp_server`).
"""

from __future__ import annotations

import json
import math
import subprocess
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from harness_gates import evaluate_gates
    from office_mcp_schema import measure_mcp_surface
except ImportError:
    from .harness_gates import evaluate_gates
    from .office_mcp_schema import measure_mcp_surface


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


def _measure_agents_dir(agents_dir: Path) -> tuple[int, int]:
    if not agents_dir.is_dir():
        return 0, 0
    count = 0
    total_bytes = 0
    for amd in sorted(agents_dir.glob("*.md")):
        count += 1
        desc = _extract_skill_desc(amd)
        total_bytes += len(f"{amd.stem}: {desc}".encode("utf-8"))
    return count, total_bytes


def _measure_rules_dir(rules_dir: Path) -> tuple[int, int]:
    if not rules_dir.is_dir():
        return 0, 0
    count = 0
    total_bytes = 0
    for rmd in sorted(rules_dir.glob("*.md")):
        count += 1
        total_bytes += _norm_file_bytes(rmd)
    return count, total_bytes


def audit_token_footprint(
    project_root: Path,
    harness_root: Path,
    plugins_dir: Path | None = None,
    *,
    mcp_surface_provider: Callable[[], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Audit exact per-turn static token sources across workspace and installed global plugins."""
    p_root = project_root.resolve()
    p_plugins = plugins_dir if plugins_dir is not None else (Path.home() / ".gemini" / "config" / "plugins")

    ws_agents_b = _norm_file_bytes(p_root / "AGENTS.md")
    ws_gemini_b = _norm_file_bytes(p_root / "GEMINI.md")
    ws_skills_n, ws_skills_b = _measure_skills_dir(p_root / ".agents" / "skills")
    ws_subagents_n, ws_subagents_b = _measure_agents_dir(p_root / ".agents" / "agents")
    ws_rules_n, ws_rules_b = _measure_rules_dir(p_root / ".agents" / "rules")
    ws_total_b = ws_agents_b + ws_gemini_b + ws_skills_b + ws_subagents_b

    sources: list[dict[str, Any]] = [
        {"name": "workspace:AGENTS.md", "kind": "workspace", "enabled": True, "skills": 0, "bytes": ws_agents_b, "tokens": _est_tokens(ws_agents_b)},
        {"name": "workspace:GEMINI.md", "kind": "workspace", "enabled": True, "skills": 0, "bytes": ws_gemini_b, "tokens": _est_tokens(ws_gemini_b)},
        {"name": f"workspace:.agents/skills ({ws_skills_n})", "kind": "workspace", "enabled": True, "skills": ws_skills_n, "bytes": ws_skills_b, "tokens": _est_tokens(ws_skills_b)},
        {"name": f"workspace:.agents/agents ({ws_subagents_n})", "kind": "workspace", "enabled": True, "skills": 0, "agents": ws_subagents_n, "bytes": ws_subagents_b, "tokens": _est_tokens(ws_subagents_b)},
    ]

    plugin_total_b = 0
    dup_it_engine = False
    dup_bytes = 0
    dup_path_b = 0
    heavy_third_party: list[dict[str, Any]] = []

    cfg_plugins: dict[str, Any] = {}
    cfg_json = p_plugins.parent / "config.json"
    if cfg_json.is_file():
        try:
            cfg_data = json.loads(cfg_json.read_text(encoding="utf-8", errors="replace"))
            if isinstance(cfg_data, dict) and isinstance(cfg_data.get("plugins"), dict):
                cfg_plugins = cfg_data["plugins"]
        except Exception:
            cfg_plugins = {}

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
            cfg_entry = cfg_plugins.get(pd.name)
            if isinstance(cfg_entry, dict) and cfg_entry.get("enabled") is False:
                disabled = True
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
                    if (pd / "skills").is_dir():
                        dup_path_b = sum(len(f" ({p})".encode("utf-8")) for p in sorted((pd / "skills").rglob("SKILL.md")))
                elif pd.name != "it-engine-lab" and sk_n >= 10:
                    heavy_third_party.append(entry)

    ws_skill_paths_b = (
        sum(len(f" ({p})".encode("utf-8")) for p in sorted((p_root / ".agents" / "skills").rglob("SKILL.md")))
        if (p_root / ".agents" / "skills").is_dir()
        else 0
    )
    mcp_mode = "compact"
    mcp_tools_cnt = 0
    mcp_handlers_cnt = 0
    mcp_schema_b = 0
    mcp_names_b = 0
    try:
        mcp_info = (mcp_surface_provider or measure_mcp_surface)()
        mcp_mode = str(mcp_info.get("mode") or "compact")
        mcp_tools_cnt = int(mcp_info.get("tools_count") or 0)
        mcp_handlers_cnt = int(mcp_info.get("handlers_internal") or 0)
        mcp_schema_b = int(mcp_info.get("schema_bytes") or 0)
        mcp_names_b = int(mcp_info.get("names_list_bytes") or 0)
    except Exception:
        pass

    third_party_active_b = max(0, plugin_total_b - dup_bytes)
    true_total_b = ws_total_b + ws_skill_paths_b + mcp_schema_b + plugin_total_b + dup_path_b
    breakdown = {
        "estimator": "ceil(bytes/4)_heuristic_not_exact_tokenizer",
        "static_workspace": {
            "bytes": ws_total_b,
            "est_tokens": _est_tokens(ws_total_b),
            "agents_md_bytes": ws_agents_b,
            "gemini_md_bytes": ws_gemini_b,
            "skills_desc_bytes": ws_skills_b,
            "agents_desc_bytes": ws_subagents_b,
        },
        "skill_abs_paths": {
            "workspace_bytes": ws_skill_paths_b,
            "workspace_est_tokens": _est_tokens(ws_skill_paths_b),
            "plugin_dup_bytes": dup_path_b,
            "plugin_dup_est_tokens": _est_tokens(dup_path_b),
        },
        "mcp_surface": {
            "mode": mcp_mode,
            "tools_count": mcp_tools_cnt,
            "handlers_internal": mcp_handlers_cnt,
            "schema_bytes": mcp_schema_b,
            "schema_est_tokens": _est_tokens(mcp_schema_b),
            "names_list_bytes": mcp_names_b,
            "names_list_est_tokens": _est_tokens(mcp_names_b),
        },
        "duplicate_context": {
            "duplicate_it_engine_lab": dup_it_engine,
            "plugin_bytes": dup_bytes,
            "plugin_est_tokens": _est_tokens(dup_bytes),
            "third_party_bytes": third_party_active_b,
            "third_party_est_tokens": _est_tokens(third_party_active_b),
        },
        "estimated_true_total_bytes": true_total_b,
        "estimated_true_total_tokens": _est_tokens(true_total_b),
    }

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
        "workspace_agents_count": ws_subagents_n,
        "workspace_agents_tokens_per_turn": _est_tokens(ws_subagents_b),
        "workspace_rules_count": ws_rules_n,
        "workspace_rules_on_demand_bytes": ws_rules_b,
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
        "breakdown": breakdown,
    }


def _git_lines(project_root: Path, git_args: list[str], limit: int) -> list[str]:
    try:
        proc = subprocess.run(
            ["git", "-C", str(project_root), *git_args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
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
    dest.write_text(content, encoding="utf-8", newline="\n")
    n_bytes = len(content.encode("utf-8"))
    return {
        "ok": True,
        "path": str(dest),
        "lines": len(content.splitlines()),
        "bytes": n_bytes,
        "est_tokens": _est_tokens(n_bytes),
    }

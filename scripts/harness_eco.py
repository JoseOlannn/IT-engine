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
    dest.write_text(content, encoding="utf-8", newline="\n")
    n_bytes = len(content.encode("utf-8"))
    return {
        "ok": True,
        "path": str(dest),
        "lines": len(content.splitlines()),
        "bytes": n_bytes,
        "est_tokens": _est_tokens(n_bytes),
    }


# Reference per-turn USD estimates by Gemini 4 effort tier (illustrative FinOps comparison vs all-Carbon)
_TIER_REF_USD: dict[str, float] = {
    "T0": 0.0012,       # Gemini 4 Hydrogen (flash_lite)
    "T1_fast": 0.0035,  # Gemini Helium (flash)
    "T1": 0.0055,       # Gemini 4 Neon (flash)
    "T2": 0.0240,       # Gemini 4 Carbon (pro)
    "T3": 0.0360,       # Gemini 4 Carbon (+ /boost)
}


def estimate_finops_usd(project_root: Path) -> dict[str, Any]:
    """Estimate FinOps spend by Gemini 4 tier vs an all-Carbon baseline from audit.jsonl."""
    audit_path = project_root.resolve() / "harness" / "state" / "audit.jsonl"
    tier_counts: dict[str, int] = {"T0": 0, "T1_fast": 0, "T1": 0, "T2": 0, "T3": 0}
    saved_bytes = 0
    if audit_path.is_file():
        for ln in audit_path.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                ev = json.loads(ln)
            except Exception:
                continue
            saved_bytes += int(ev.get("saved_bytes") or 0)
            if ev.get("event") in ("route", "subagent", "skill", "command"):
                t = str(ev.get("tier") or "")
                if t in tier_counts:
                    tier_counts[t] += 1

    total_events = sum(tier_counts.values())
    actual_usd = sum(cnt * _TIER_REF_USD[t] for t, cnt in tier_counts.items())
    baseline_usd = total_events * _TIER_REF_USD["T2"]
    saved_tokens = saved_bytes // 4
    exec_saved_usd = (saved_tokens / 1_000_000.0) * 3.50
    routing_saved_usd = max(0.0, baseline_usd - actual_usd)
    total_saved_usd = routing_saved_usd + exec_saved_usd
    saved_pct = round((routing_saved_usd / baseline_usd) * 100.0, 1) if baseline_usd > 0 else 0.0
    real_tel: dict[str, Any] = {}
    try:
        from runtime_detector import read_antigravity_transcript_telemetry  # noqa: E402

        real_tel = read_antigravity_transcript_telemetry()
    except Exception:
        real_tel = {"available": False}
    return {
        "events_counted": total_events,
        "tier_counts": tier_counts,
        "est_actual_usd": round(actual_usd, 4),
        "est_all_carbon_usd": round(baseline_usd, 4),
        "est_saved_usd": round(total_saved_usd, 4),
        "routing_saved_pct": saved_pct,
        "exec_test_saved_tokens": saved_tokens,
        "real_telemetry": real_tel,
    }


def detect_repo_profile(project_root: Path) -> dict[str, Any]:
    """Infer a minimal stack-scoped .harness-profile.json from repo files."""
    p_root = project_root.resolve()
    stacks: list[str] = []
    skills: list[str] = [
        "protocol", "quickstart", "git-workflow", "harness-doctor",
        "virtual-office", "role-developer", "role-qa-automation",
        "role-project-manager", "verification-loop", "search-first",
    ]
    agents: list[str] = ["planner", "implementer", "tester", "critic", "debugger", "doc-writer"]

    def _add(target: list[str], items: list[str]) -> None:
        for it in items:
            if it not in target:
                target.append(it)

    has_file = lambda rel: (p_root / rel).exists()
    pkg_text = ""
    if (p_root / "package.json").is_file():
        try:
            pkg_text = (p_root / "package.json").read_text(encoding="utf-8", errors="replace").lower()
        except OSError:
            pkg_text = ""

    if has_file("pyproject.toml") or has_file("requirements.txt") or any(p_root.glob("*.py")):
        stacks.append("python")
        _add(skills, ["role-backend-api", "tdd-workflow"])
    if pkg_text or has_file("tsconfig.json"):
        stacks.append("node")
        if any(k in pkg_text for k in ("react", "next", "vue", "vite", "svelte")):
            stacks.append("frontend")
            _add(skills, ["role-frontend", "role-ux-ui", "role-accessibility"])
        if any(k in pkg_text for k in ("express", "fastify", "nest", "hono", "prisma")):
            stacks.append("backend")
            _add(skills, ["role-backend-api", "role-api-security"])
    if has_file("Dockerfile") or has_file("docker-compose.yml") or has_file(".github/workflows"):
        stacks.append("devops")
        _add(skills, ["role-devops", "role-devsecops"])
    if any(p_root.rglob("*.tf")):
        stacks.append("terraform")
        _add(skills, ["role-solutions-architect", "role-devsecops", "role-cloud-finops"])
        _add(agents, ["architect", "security-reviewer"])
    if any(p_root.glob("*.sql")) or has_file("prisma/schema.prisma") or has_file("migrations"):
        stacks.append("database")
        _add(skills, ["role-dba"])
    if has_file("android") or has_file("pubspec.yaml") or has_file("ios"):
        stacks.append("mobile")
        _add(skills, ["role-mobile"])

    # Approximate savings vs full 54-skill pack (~24 tok per compact skill desc)
    est_tokens = len(skills) * 24 + len(agents) * 26
    return {
        "stacks": stacks or ["general"],
        "skills": skills,
        "agents": agents,
        "rules": [],
        "est_skills_tokens": len(skills) * 24,
        "est_total_static_tokens": est_tokens,
    }


def optimize_token_footprint(
    project_root: Path,
    harness_root: Path,
    pause_duplicate: bool = False,
    write_auto_profile: bool = False,
    dry_run: bool = True,
) -> dict[str, Any]:
    """Audit and optionally apply safe Eco optimizations (never touches 3rd-party plugins)."""
    p_root = project_root.resolve()
    audit = audit_token_footprint(p_root, harness_root)
    auto_prof = detect_repo_profile(p_root)
    actions: list[str] = []
    applied: list[str] = []

    if audit.get("duplicate_it_engine_lab"):
        actions.append(
            f"Pausar plugin global duplicado it-engine-lab (+{audit.get('duplicate_tokens_per_turn', 0)} tok/turno)"
        )
        if pause_duplicate and not dry_run:
            pjson = Path.home() / ".gemini" / "config" / "plugins" / "it-engine-lab" / "plugin.json"
            if pjson.is_file():
                try:
                    data = json.loads(pjson.read_text(encoding="utf-8", errors="replace"))
                    data["disabled"] = True
                    pjson.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
                    applied.append("paused_global_it_engine_lab")
                except Exception:
                    pass

    prof_path = p_root / ".harness-profile.json"
    if write_auto_profile:
        actions.append(
            f"Generar .harness-profile.json ({len(auto_prof['skills'])} skills, {len(auto_prof['agents'])} agents, ~{auto_prof['est_total_static_tokens']} tok)"
        )
        if not dry_run:
            payload = {
                "profile": "auto",
                "stacks": auto_prof["stacks"],
                "skills": auto_prof["skills"],
                "agents": auto_prof["agents"],
                "rules": auto_prof["rules"],
            }
            prof_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            applied.append(f"wrote:{prof_path.name}")

    third_party = audit.get("heavy_third_party_plugins") or []
    disable_cmds = [f"agy plugin disable {p}" for p in third_party]
    if third_party:
        actions.append(
            f"Plugins ajenos pesados detectados (NO se desactivan automaticamente): {', '.join(third_party)} -> {'; '.join(disable_cmds)}"
        )

    ws_tok = int(audit.get("workspace_tokens_per_turn") or 0)
    nano_savings = max(0, ws_tok - 340)
    plan_items: list[dict[str, Any]] = [
        {"action": "profile_nano", "est_save_tokens": nano_savings, "cmd": "python scripts/install_antigravity.py --into <repo> --profile nano"},
        {"action": "profile_auto", "est_save_tokens": max(0, ws_tok - int(auto_prof.get("est_total_static_tokens") or 0)), "cmd": "it-engine eco --profile-auto --apply"},
    ]
    if audit.get("duplicate_it_engine_lab"):
        plan_items.append({"action": "pause_duplicate", "est_save_tokens": int(audit.get("duplicate_tokens_per_turn") or 0), "cmd": "python scripts/install_antigravity.py --pause-plugin"})
    if third_party:
        for p_name in third_party:
            src_row = next((s for s in (audit.get("sources") or []) if s.get("plugin") == p_name), {})
            plan_items.append({"action": f"disable:{p_name}", "est_save_tokens": int(src_row.get("tokens") or 0), "cmd": f"agy plugin disable {p_name}"})

    return {
        "ok": True,
        "dry_run": bool(dry_run),
        "workspace": str(p_root),
        "audit": audit,
        "auto_profile": auto_prof,
        "plan": plan_items,
        "disable_commands": disable_cmds,
        "actions": actions,
        "applied": applied,
    }


def benchmark_session_savings(project_root: Path, harness_root: Path | None = None) -> dict[str, Any]:
    """Measure combined static footprint, log compaction savings, FinOps USD & live cache hit %."""
    p_root = project_root.resolve()
    h_root = (harness_root or p_root).resolve()
    audit = audit_token_footprint(p_root, h_root)

    saved_bytes = 0
    raw_bytes = 0
    route_counts: dict[str, int] = {}
    audit_path = p_root / "harness" / "state" / "audit.jsonl"
    if audit_path.is_file():
        for ln in audit_path.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                ev = json.loads(ln)
            except Exception:
                continue
            saved_bytes += int(ev.get("saved_bytes") or 0)
            raw_bytes += int(ev.get("raw_bytes") or 0)
            if ev.get("event") == "route":
                t = str(ev.get("tier") or "T1")
                route_counts[t] = route_counts.get(t, 0) + 1

    cache_hit_pct = 0.0
    in_tok = cache_tok = out_tok = 0
    active_model = "Sin detectar"
    try:
        from runtime_detector import detect_local_runtimes  # noqa: E402

        live = (detect_local_runtimes() or {}).get("antigravity_live") or {}
        if live.get("available"):
            cache_hit_pct = float(live.get("cache_hit_pct") or 0.0)
            in_tok = int(live.get("input_tokens") or 0)
            cache_tok = int(live.get("cache_read_tokens") or 0)
            out_tok = int(live.get("output_tokens") or 0)
            active_model = str(live.get("active_model_display") or active_model)
    except Exception:
        pass

    usd_saved = 0.0
    usd_pct = 0.0
    try:
        from office_data import collect_office_state  # noqa: E402

        st = collect_office_state(p_root)
        usd = (st.get("finops") or {}).get("usd_summary") or {}
        usd_saved = float(usd.get("routing_saved_usd") or 0.0)
        usd_pct = float(usd.get("routing_saved_pct") or 0.0)
    except Exception:
        pass

    return {
        "ok": True,
        "workspace": str(p_root),
        "static_tokens_per_turn": int(audit.get("total_tokens_per_turn") or 0),
        "workspace_tokens_per_turn": int(audit.get("workspace_tokens_per_turn") or 0),
        "potential_static_savings_tokens": int(audit.get("potential_savings_tokens_per_turn") or 0),
        "log_raw_bytes": raw_bytes,
        "log_saved_bytes": saved_bytes,
        "log_est_saved_tokens": saved_bytes // 4,
        "routing_saved_usd": round(usd_saved, 4),
        "routing_saved_pct": round(usd_pct, 1),
        "route_counts": route_counts,
        "live_model": active_model,
        "cache_hit_pct": round(cache_hit_pct, 1),
        "input_tokens": in_tok,
        "cache_read_tokens": cache_tok,
        "output_tokens": out_tok,
    }


def build_session_replay(project_root: Path, limit: int = 25) -> dict[str, Any]:
    """Build a concise chronological replay of recent harness events, tiers, guards, and token savings."""
    p_root = project_root.resolve()
    audit_path = p_root / "harness" / "state" / "audit.jsonl"
    events: list[dict[str, Any]] = []
    if audit_path.is_file():
        for ln in audit_path.read_text(encoding="utf-8", errors="replace").splitlines()[-max(1, limit * 2):]:
            try:
                ev = json.loads(ln)
            except Exception:
                continue
            kind = str(ev.get("event") or "event")
            summary = str(
                ev.get("summary")
                or ev.get("cmd")
                or ev.get("reason")
                or ev.get("type")
                or ""
            ).strip()[:100]
            events.append(
                {
                    "ts": str(ev.get("ts") or ""),
                    "event": kind,
                    "tier": str(ev.get("tier") or "-"),
                    "agent": str(ev.get("callee") or ev.get("type") or "orquestador"),
                    "decision": str(ev.get("decision") or ""),
                    "saved_tokens": int(ev.get("saved_bytes") or 0) // 4,
                    "summary": summary,
                }
            )
    tail = events[-max(1, limit):]
    usd = estimate_finops_usd(p_root)
    return {
        "ok": True,
        "workspace": str(p_root),
        "count": len(tail),
        "finops_usd": usd,
        "events": tail,
    }

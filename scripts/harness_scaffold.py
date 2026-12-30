#!/usr/bin/env python3
"""IT Engine Lab — Validated CLI Scaffolds & Executive Report Generator (v5.5.0).

Pure Python 3 stdlib helpers for:
  - new-skill: scaffold a validate.py-compliant skill in .agents/skills/<name>/SKILL.md
  - new-agent: scaffold a validate.py-compliant subagent in .agents/agents/<name>.md
  - report:    generate an executive 1-page PROJECT-REPORT.md from gates, FinOps, PROGRESS & tests
"""

from __future__ import annotations

import json
import re
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from harness_gates import compute_session_budget, evaluate_gates
from office_data import collect_office_state
from routing_engine import TIER_BY_KEY


KEBAB_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
ALLOWED_AGENT_TOOLS = (
    "read_file",
    "edit_file",
    "write_file",
    "run_command",
    "manage_task",
    "search_web",
)
RESERVED_SKILL_NAMES = {"credentials"}


def normalize_kebab(raw: str) -> str:
    slug = re.sub(r"[^a-z0-9-]+", "-", (raw or "").strip().lower()).strip("-")
    slug = re.sub(r"-{2,}", "-", slug)
    return slug


def create_skill_scaffold(
    project_root: Path,
    name: str,
    description: str = "",
    *,
    force: bool = False,
) -> dict[str, Any]:
    """Create a validate.py-compliant skill under .agents/skills/<name>/SKILL.md."""
    slug = normalize_kebab(name)
    if not slug or not KEBAB_RE.match(slug):
        return {"ok": False, "error": f"Invalid skill name '{name}'; use kebab-case (a-z, 0-9, '-')."}
    if slug in RESERVED_SKILL_NAMES:
        return {"ok": False, "error": f"Skill name '{slug}' is reserved (collides with builtin plugin); use a prefixed name."}

    desc = " ".join((description or "").split()).strip()
    if not desc:
        desc = f"Custom IT Engine Lab skill '{slug}' — describe when to activate and expected verified deliverables."
    if len(desc) > 1024:
        return {"ok": False, "error": f"Description exceeds 1024 chars ({len(desc)})."}

    skill_dir = project_root / ".agents" / "skills" / slug
    skill_md = skill_dir / "SKILL.md"
    if skill_md.is_file() and not force:
        return {"ok": False, "error": f"Skill already exists at {skill_md} (use --force to overwrite)."}

    skill_dir.mkdir(parents=True, exist_ok=True)
    title = slug.replace("-", " ").title()
    content = (
        "---\n"
        f"name: {slug}\n"
        f"description: {json.dumps(desc, ensure_ascii=False)}\n"
        "---\n\n"
        f"# {title}\n\n"
        "## When to Use\n"
        f"- Activate `/{slug}` when working on tasks matching: {desc}\n\n"
        "## Procedure\n"
        "1. Read only the minimal files and line ranges required by the task (`CONSTITUTION.md` Art. 6).\n"
        "2. Apply the smallest verified change without introducing secrets or bypassing human gates (Art. 3 & 4).\n"
        "3. Run the relevant validation/test command and cite concrete output (`path:line` or command result, Art. 1 & 5).\n\n"
        "## Verification\n"
        "- Confirm modified files compile/pass lint and project checks before reporting done.\n"
    )
    skill_md.write_text(content, encoding="utf-8", newline="\n")

    validated = (
        f"name: {slug}" in content
        and "CLAUDE_SKILL_DIR" not in content
        and "allowed-tools" not in content
        and "disable-model-invocation" not in content
        and 1 <= len(desc) <= 1024
    )
    return {
        "ok": True,
        "name": slug,
        "path": str(skill_md),
        "description": desc,
        "validated": validated,
    }


def create_agent_scaffold(
    project_root: Path,
    name: str,
    description: str = "",
    *,
    tier: str = "T1",
    tools: list[str] | None = None,
    readonly: bool = False,
    force: bool = False,
) -> dict[str, Any]:
    """Create a validate.py-compliant custom subagent under .agents/agents/<name>.md."""
    slug = normalize_kebab(name)
    if not slug or not KEBAB_RE.match(slug):
        return {"ok": False, "error": f"Invalid agent name '{name}'; use kebab-case (a-z, 0-9, '-')."}

    tier_key = tier if tier in TIER_BY_KEY else "T1"
    row = TIER_BY_KEY[tier_key]
    model_slot = str(row["agy_slot"])

    chosen_tools = list(tools) if tools else (["read_file", "search_web"] if readonly else ["read_file", "edit_file", "write_file", "run_command"])
    bad_tools = [t for t in chosen_tools if t not in ALLOWED_AGENT_TOOLS]
    if bad_tools or not chosen_tools:
        return {
            "ok": False,
            "error": f"Invalid tools {bad_tools}; allowed: {', '.join(ALLOWED_AGENT_TOOLS)}.",
        }

    desc = " ".join((description or "").split()).strip()
    if not desc:
        desc = f"Specialized subagent '{slug}' ({row['gemini4']} · effort {row['effort_es']})."

    agents_dir = project_root / ".agents" / "agents"
    agent_md = agents_dir / f"{slug}.md"
    if agent_md.is_file() and not force:
        return {"ok": False, "error": f"Agent already exists at {agent_md} (use --force to overwrite)."}

    agents_dir.mkdir(parents=True, exist_ok=True)
    title = slug.replace("-", " ").title()
    tools_yaml = ", ".join(chosen_tools)
    content = (
        "---\n"
        f"name: {slug}\n"
        f"description: {json.dumps(desc, ensure_ascii=False)}\n"
        f"model: {model_slot}\n"
        f"tools: [{tools_yaml}]\n"
        "---\n\n"
        f"# {title} Subagent\n\n"
        f"Default routing: `{tier_key}` (**{row['gemini4']}**, effort `{row['effort']}` / {row['effort_es']}).\n\n"
        "## Rules\n"
        "- Follow `CONSTITUTION.md` strictly: cite concrete evidence (`path:line` or command output), never guess.\n"
        "- Never print, log, or commit secrets; stop and escalate for production, IAM, delete, or spend actions.\n"
        "- Return a concise summary with modified files, verification output, and any open risks.\n"
    )
    agent_md.write_text(content, encoding="utf-8", newline="\n")

    return {
        "ok": True,
        "name": slug,
        "path": str(agent_md),
        "tier": tier_key,
        "gemini4": row["gemini4"],
        "model": model_slot,
        "tools": chosen_tools,
        "validated": True,
    }


def _tail_progress_entries(progress_file: Path, limit: int = 5) -> list[str]:
    if not progress_file.is_file():
        return []
    bullets = [
        ln.strip()
        for ln in progress_file.read_text(encoding="utf-8", errors="replace").splitlines()
        if ln.strip().startswith("- ")
    ]
    return bullets[-limit:]


def _latest_test_summary(test_log: Path) -> str:
    if not test_log.is_file():
        return "No test log recorded yet (`harness/state/last-test-output.log`)."
    lines = [ln.strip() for ln in test_log.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
    if not lines:
        return "Test log file exists but is empty."
    tail = lines[-4:]
    return " | ".join(t[:120] for t in tail)


def generate_project_report(
    project_root: Path,
    harness_root: Path,
    out_path: Path | None = None,
) -> dict[str, Any]:
    """Generate a concise 1-page executive PROJECT-REPORT.md."""
    dest = out_path or (project_root / "PROJECT-REPORT.md")
    state = collect_office_state(project_root, harness_root)
    gates = evaluate_gates(project_root, gate_filter="all")
    budget = compute_session_budget(project_root, harness_root)

    proj = state.get("project") or {}
    metrics = state.get("metrics") or {}
    finops = state.get("finops") or {}
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    today = date.today().isoformat()

    progress_file = project_root / "harness" / "state" / "PROGRESS.md"
    test_log = project_root / "harness" / "state" / "last-test-output.log"
    recent_progress = _tail_progress_entries(progress_file, limit=5)
    test_summary = _latest_test_summary(test_log)

    lines: list[str] = [
        f"# Project Executive Report — {proj.get('display_name') or proj.get('name') or project_root.name}",
        "",
        f"- **Generated:** {now_iso} (`{today}`)",
        f"- **Workspace:** `{project_root.name}` | **Branch:** `{proj.get('branch') or 'n/a'}` | **Mode:** `{state.get('mode', 'workspace')}`",
        f"- **Protocol Phase:** `{proj.get('phase', 0)}/7` (`{proj.get('phase_status', 'idle')}`) | **Unverified Edits:** `{'YES' if metrics.get('unverified') else 'no'}`",
        f"- **Next Action:** {proj.get('next') or '-'}",
        "",
        f"## Gates Summary (`{gates['passed']}` PASS / `{gates['failed']}` FAIL)",
        "",
        "| Gate | Status | Evidence |",
        "|---|---|---|",
    ]
    for g in gates.get("gates", []):
        ev = str(g.get("evidence") or "").replace("|", "/")
        lines.append(f"| `{g['gate']}` | **{g['status']}** | {ev} |")

    lines.extend(
        [
            "",
            "## FinOps & Gemini 4 Routing Budget",
            "",
            f"- **Routes logged:** `{budget.get('total_routes', 0)}` | **High-tier (`T2`/`T3`) share:** `{budget.get('high_tier_pct', 0)}%` | **Session events:** `{budget.get('latest_session_events', 0)}`",
            f"- **Guardrails:** `{metrics.get('policy_total', 0)}` rules (`{metrics.get('guard_blocks', 0)}` blocks, `{metrics.get('guard_asks', 0)}` confirmations) | **Est. test-log tokens saved:** `~{finops.get('est_saved_tokens', 0)}`",
        ]
    )
    for rec in budget.get("recommendations", []):
        lines.append(f"- **Recommendation:** {rec}")

    lines.extend(["", "## Recent Progress (`PROGRESS.md`)", ""])
    if recent_progress:
        lines.extend(recent_progress)
    else:
        lines.append("- No entries recorded in `harness/state/PROGRESS.md`.")

    lines.extend(
        [
            "",
            "## Latest Verification Evidence",
            "",
            f"- {test_summary}",
            "",
        ]
    )

    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return {
        "ok": True,
        "path": str(dest),
        "lines": len(lines),
        "gates_passed": int(gates.get("passed", 0)),
        "gates_failed": int(gates.get("failed", 0)),
        "high_tier_pct": budget.get("high_tier_pct", 0),
    }

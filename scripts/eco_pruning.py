#!/usr/bin/env python3
"""IT Engine Lab — Ultra-Eco Stack Profile Detection & Reversible Skill Pruning.

Pure Python 3 stdlib. Depends only on `eco_audit`.
"""

from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from eco_audit import (
        _est_tokens,
        _extract_skill_desc,
        _measure_agents_dir,
        _measure_skills_dir,
        audit_token_footprint,
    )
except ImportError:
    from .eco_audit import (
        _est_tokens,
        _extract_skill_desc,
        _measure_agents_dir,
        _measure_skills_dir,
        audit_token_footprint,
    )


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
                    pjson.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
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
            prof_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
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


def prune_skills_reversible(
    project_root: Path,
    *,
    dry_run: bool = True,
    force_source_repo: bool = False,
) -> dict[str, Any]:
    """Archive non-profile skills/agents reversibly into .agents/*.archived/ (never deletes)."""
    p_root = project_root.resolve()
    if (p_root / "scripts" / "build_antigravity_harness.py").is_file() and not force_source_repo:
        return {
            "ok": False,
            "protected": True,
            "error": "Source repository protected: pruning disabled without --force-source.",
        }
    skills_dir = p_root / ".agents" / "skills"
    agents_dir = p_root / ".agents" / "agents"
    arch_sk = p_root / ".agents" / "skills.archived"
    arch_ag = p_root / ".agents" / "agents.archived"
    manifest_p = p_root / ".agents" / ".prune-manifest.json"

    prof_file = p_root / ".harness-profile.json"
    if prof_file.is_file():
        try:
            prof = json.loads(prof_file.read_text(encoding="utf-8", errors="replace"))
        except Exception:
            prof = detect_repo_profile(p_root)
    else:
        prof = detect_repo_profile(p_root)

    keep_sk = set(prof.get("skills") or [])
    keep_ag = set(prof.get("agents") or [])

    before_sk_n, before_sk_b = _measure_skills_dir(skills_dir)
    before_ag_n, before_ag_b = _measure_agents_dir(agents_dir)

    to_archive_sk: list[str] = []
    if skills_dir.is_dir() and keep_sk:
        for sd in sorted(p for p in skills_dir.iterdir() if p.is_dir()):
            if sd.name not in keep_sk:
                to_archive_sk.append(sd.name)
    to_archive_ag: list[str] = []
    if agents_dir.is_dir() and keep_ag:
        for af in sorted(agents_dir.glob("*.md")):
            if af.stem not in keep_ag:
                to_archive_ag.append(af.name)

    if not dry_run:
        if to_archive_sk:
            arch_sk.mkdir(parents=True, exist_ok=True)
            for sname in to_archive_sk:
                dst = arch_sk / sname
                if dst.exists():
                    shutil.rmtree(dst)
                shutil.move(str(skills_dir / sname), str(dst))
        if to_archive_ag:
            arch_ag.mkdir(parents=True, exist_ok=True)
            for aname in to_archive_ag:
                dst = arch_ag / aname
                if dst.exists():
                    dst.unlink()
                shutil.move(str(agents_dir / aname), str(dst))
        manifest = {
            "archived_skills": to_archive_sk,
            "archived_agents": to_archive_ag,
            "kept_skills_count": before_sk_n - len(to_archive_sk),
            "kept_agents_count": before_ag_n - len(to_archive_ag),
            "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        manifest_p.parent.mkdir(parents=True, exist_ok=True)
        manifest_p.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    est_saved_b = 0
    for sname in to_archive_sk:
        smd = (arch_sk if not dry_run else skills_dir) / sname / "SKILL.md"
        if smd.is_file():
            est_saved_b += len(f"{sname}: {_extract_skill_desc(smd)} ({smd})".encode("utf-8"))
    for aname in to_archive_ag:
        amd = (arch_ag if not dry_run else agents_dir) / aname
        if amd.is_file():
            est_saved_b += len(f"{amd.stem}: {_extract_skill_desc(amd)}".encode("utf-8"))

    return {
        "ok": True,
        "dry_run": bool(dry_run),
        "archived_skills": to_archive_sk,
        "archived_agents": to_archive_ag,
        "before_skills": before_sk_n,
        "after_skills": before_sk_n - len(to_archive_sk),
        "before_agents": before_ag_n,
        "after_agents": before_ag_n - len(to_archive_ag),
        "est_saved_bytes_incl_paths": est_saved_b,
        "est_saved_tokens_incl_paths": _est_tokens(est_saved_b),
        "manifest": str(manifest_p) if not dry_run else "",
    }


def restore_pruned_skills(project_root: Path, *, dry_run: bool = True) -> dict[str, Any]:
    """Restore previously archived skills/agents back into .agents/skills and .agents/agents."""
    p_root = project_root.resolve()
    skills_dir = p_root / ".agents" / "skills"
    agents_dir = p_root / ".agents" / "agents"
    arch_sk = p_root / ".agents" / "skills.archived"
    arch_ag = p_root / ".agents" / "agents.archived"
    manifest_p = p_root / ".agents" / ".prune-manifest.json"

    restored_sk = sorted(p.name for p in arch_sk.iterdir() if p.is_dir()) if arch_sk.is_dir() else []
    restored_ag = sorted(p.name for p in arch_ag.glob("*.md")) if arch_ag.is_dir() else []

    if not dry_run:
        if restored_sk:
            skills_dir.mkdir(parents=True, exist_ok=True)
            for sname in restored_sk:
                dst = skills_dir / sname
                if not dst.exists():
                    shutil.move(str(arch_sk / sname), str(dst))
        if restored_ag:
            agents_dir.mkdir(parents=True, exist_ok=True)
            for aname in restored_ag:
                dst = agents_dir / aname
                if not dst.exists():
                    shutil.move(str(arch_ag / aname), str(dst))
        for d in (arch_sk, arch_ag):
            if d.is_dir() and not any(d.iterdir()):
                d.rmdir()
        if manifest_p.is_file():
            manifest_p.unlink(missing_ok=True)

    return {
        "ok": True,
        "dry_run": bool(dry_run),
        "restored_skills": restored_sk,
        "restored_agents": restored_ag,
        "restored_count": len(restored_sk) + len(restored_ag),
    }

#!/usr/bin/env python3
"""IT Engine Lab v7.3.0 — Modular Deep Diagnostic Engine (pure Python 3 stdlib)."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

from harness_company import read_company_context
from harness_eco import audit_token_footprint
from harness_meta import HARNESS_VERSION, RUNTIME_SCRIPT_FILES, check_sync_drift
from office_mcp_server import run_office_doctor, tools_definition


def collect_real_inventory(harness_root: Path) -> dict[str, Any]:
    """Discover real live component counts directly from disk (no hardcoded guesses)."""
    root = harness_root.resolve()
    skills = sorted((root / ".agents" / "skills").glob("*/SKILL.md")) if (root / ".agents" / "skills").is_dir() else []
    roles = [p for p in skills if p.parent.name.startswith("role-")]
    agents = sorted((root / ".agents" / "agents").glob("*.md")) if (root / ".agents" / "agents").is_dir() else []
    rules = sorted((root / ".agents" / "rules").glob("*.md")) if (root / ".agents" / "rules").is_dir() else []
    wfs = sorted((root / "harness" / "workflows").glob("*.py")) if (root / "harness" / "workflows").is_dir() else []
    crit_f = root / "harness" / "restrictions" / "critical-actions.txt"
    guardrails = (
        sum(1 for ln in crit_f.read_text(encoding="utf-8", errors="replace").splitlines() if " ::: " in ln and not ln.strip().startswith("#"))
        if crit_f.is_file()
        else 0
    )
    office_files = sorted(p for p in (root / "assets" / "office").rglob("*") if p.is_file()) if (root / "assets" / "office").is_dir() else []
    try:
        from office_roster import STAFF_DEFS  # noqa: E402
        staff_cnt = len(STAFF_DEFS)
    except Exception:
        staff_cnt = 0
    try:
        from harness_company import COMPANY_SQUADS  # noqa: E402
        squad_cnt = len(COMPANY_SQUADS)
    except Exception:
        squad_cnt = 0
    return {
        "version": HARNESS_VERSION,
        "skills": len(skills),
        "roles": len(roles),
        "cross_cutting_skills": len(skills) - len(roles),
        "subagents": len(agents),
        "specialists_office": staff_cnt,
        "rules": len(rules),
        "guardrails": guardrails,
        "workflows": len(wfs),
        "squads": squad_cnt,
        "mcp_tools": len(tools_definition()),
        "mcp_handlers_internal": len(tools_definition(compact=False)),
        "office_files": len(office_files),
        "runtime_scripts": len(RUNTIME_SCRIPT_FILES),
    }


def audit_docs_consistency(harness_root: Path) -> dict[str, Any]:
    """Detect stale counts or outdated versions in active documentation against real inventory."""
    import re as _re

    root = harness_root.resolve()
    inv = collect_real_inventory(root)
    evals_f = root / "scripts" / "run_evals_offline.py"
    evals_prompts = 0
    if evals_f.is_file():
        ev_src = evals_f.read_text(encoding="utf-8", errors="replace")
        # Count CALIBRATED_PROMPTS entries or regex fallback from run_evals_offline.py
        m_list = _re.search(r"CALIBRATED_PROMPTS\s*=\s*\[(.*?)\]", ev_src, _re.S)
        if m_list:
            evals_prompts = len(_re.findall(r"^\s*\(", m_list.group(1), _re.M))
        else:
            m_cnt = _re.search(r"calibrated-routing-(\d+)-prompts", ev_src)
            if m_cnt:
                evals_prompts = int(m_cnt.group(1))
    stale_patterns = [
        (_re.compile(r"\bv5\.6\.0\b"), f"stale version v5.6.0 (real: v{inv['version']})"),
        (_re.compile(r"\b108 policy rules\b", _re.I), f"stale 108 policy rules (real: {inv['guardrails']})"),
        (_re.compile(r"\b120 (?:reglas|guardrails)\b", _re.I), f"stale 120 rules/guardrails (real: {inv['guardrails']})"),
        (_re.compile(r"\b51 [Ee]specialistas\b"), f"stale 51 especialistas (real: {inv['specialists_office']})"),
        (_re.compile(r"\b33 roles\b", _re.I), f"stale 33 roles (real: {inv['roles']})"),
        (_re.compile(r"\b54 skills\b", _re.I), f"stale 54 skills (real: {inv['skills']})"),
        (_re.compile(r"`50` \(todos\)"), f"stale 50 enterprise skills (real: {inv['skills']})"),
        (_re.compile(r"\b13 tools MCP\b", _re.I), f"stale 13 tools MCP (real: {inv['mcp_tools']})"),
        (_re.compile(r"\b18 tools(?: MCP)?\b", _re.I), f"stale 18 tools MCP (real: {inv['mcp_tools']})"),
        (_re.compile(r"\b20 tools MCP\b", _re.I), f"stale 20 tools MCP (real: {inv['mcp_tools']} compact dispatchers, {inv['mcp_handlers_internal']} internal handlers)"),
        (_re.compile(r"\bGemini 4 Argon\b"), "stale Gemini 4 Argon (real: Gemini Helium)"),
        (_re.compile(r"\b10/10\b.*evaluaciones|\b10 evaluaciones\b", _re.I), "stale 10 evals count (real: 11)"),
    ]
    if evals_prompts >= 70:
        stale_patterns.append((_re.compile(r"\b45/45\b"), f"stale 45/45 prompts (real: {evals_prompts}/{evals_prompts})"))

    issues: list[dict[str, Any]] = []
    targets: list[tuple[Path, int | None]] = [(root / "README.md", None), (root / "scripts" / "harness_cli.py", 25)]
    if (root / "docs").is_dir():
        for doc_f in sorted((root / "docs").glob("*.md")):
            targets.append((doc_f, None))

    for fp, max_lines in targets:
        if not fp.is_file():
            continue
        lines = fp.read_text(encoding="utf-8", errors="replace").splitlines()
        if max_lines is not None:
            lines = lines[:max_lines]
        rel = fp.relative_to(root).as_posix()
        for ln_no, ln in enumerate(lines, 1):
            st = ln.strip()
            # Skip historical changelog bullets in README.md (e.g. "- **`v6.2.0`...") and historical benchmark table rows
            if fp.name == "README.md" and (
                _re.match(r"^-\s+\*\*`v[0-7]\.|^-\s+\*\*`v8\.[01]\.", st)
                or "97427ec" in ln
                or "v6.2.0" in ln and "|" in ln
                or "alias legado `argon`" in ln
                or "IT_ENGINE_LAB_MCP_COMPACT=0" in ln
                or "legacy" in ln.lower()
            ):
                continue
            for rx, msg in stale_patterns:
                if rx.search(ln):
                    issues.append({"file": rel, "line": ln_no, "issue": msg})

    # Cross-check active version across README badge, CHANGELOG top heading, and HARNESS_VERSION
    readme_f = root / "README.md"
    changelog_f = root / "CHANGELOG.md"
    if readme_f.is_file():
        rtxt = readme_f.read_text(encoding="utf-8", errors="replace")
        m_rm = _re.search(r"version-v(\d+\.\d+\.\d+)-", rtxt)
        if m_rm and m_rm.group(1) != inv["version"]:
            issues.append({
                "file": "README.md",
                "line": 1,
                "issue": f"badge version v{m_rm.group(1)} != HARNESS_VERSION v{inv['version']}",
            })
    if changelog_f.is_file():
        ctxt = changelog_f.read_text(encoding="utf-8", errors="replace")
        m_cl = _re.search(r"^## \[(\d+\.\d+\.\d+)\]", ctxt, _re.M)
        if m_cl and m_cl.group(1) != inv["version"]:
            issues.append({
                "file": "CHANGELOG.md",
                "line": 1,
                "issue": f"top release [{m_cl.group(1)}] != HARNESS_VERSION [{inv['version']}]",
            })
    return {"ok": len(issues) == 0, "inventory": inv, "issues": issues}


def run_deep_doctor(
    project_root: Path,
    harness_root: Path,
    *,
    deep: bool = False,
) -> dict[str, Any]:
    """Run deterministic integrity, sync drift, company, plugin, and optional deep hygiene checks."""
    checks: list[dict[str, Any]] = []

    val_rep = run_office_doctor(project_root, harness_root)
    checks.append({
        "id": "validate",
        "label": "validate.py integrity",
        "ok": bool(val_rep.get("ok")),
        "detail": f"rc={val_rep.get('returncode')} · {str(val_rep.get('summary') or '').strip()[:120]}",
    })

    drift_rep = check_sync_drift(harness_root)
    checks.append({
        "id": "drift",
        "label": "Workspace <-> Plugin sync drift",
        "ok": int(drift_rep.get("drift_count", 0)) == 0,
        "detail": f"drift={drift_rep.get('drift_count', 0)} · global=v{drift_rep.get('global_plugin_version') or 'n/a'}",
    })

    co = read_company_context(project_root)
    checks.append({
        "id": "company",
        "label": "BRAND-CONTEXT.md company profile",
        "ok": True,
        "warn": not bool(co.get("configured")),
        "detail": f"configured={bool(co.get('configured'))} name={co.get('name') or '(pendiente)'}",
    })

    tok_rep = audit_token_footprint(project_root, harness_root)
    heavy_plugins = [
        p["name"] for p in (tok_rep.get("plugins") or [])
        if p.get("enabled", True) and p.get("name") != "it-engine-lab" and int(p.get("tokens", 0)) >= 800
    ]
    checks.append({
        "id": "plugins",
        "label": "Heavy external plugins",
        "ok": True,
        "warn": bool(heavy_plugins),
        "detail": ", ".join(heavy_plugins) if heavy_plugins else "none active (eco clean)",
    })

    if deep:
        crlf_files: list[str] = []
        if (harness_root / ".git").exists():
            try:
                gp = subprocess.run(
                    ["git", "-C", str(harness_root), "ls-files", "--eol"],
                    capture_output=True, text=True, timeout=10,
                )
                if gp.returncode == 0:
                    for ln in gp.stdout.splitlines():
                        if "w/crlf" in ln and "\t" in ln:
                            fpath = ln.split("\t", 1)[1].strip()
                            if not fpath.lower().endswith((".cmd", ".bat")):
                                crlf_files.append(fpath)
            except Exception:
                pass
        checks.append({
            "id": "eol_lf",
            "label": "LF line endings (non-.cmd/.bat)",
            "ok": len(crlf_files) == 0,
            "detail": f"crlf={len(crlf_files)}" + (f" sample={crlf_files[:3]}" if crlf_files else ""),
        })

        argon_hits: list[str] = []
        scan_paths: list[Path] = []
        docs_dir = harness_root / "docs"
        if docs_dir.is_dir():
            scan_paths.extend(sorted(docs_dir.glob("*.md")))
        for extra_p in (
            harness_root / "plugin" / "it-engine-lab" / "README.md",
            harness_root / ".agents" / "skills" / "route" / "SKILL.md",
        ):
            if extra_p.is_file():
                scan_paths.append(extra_p)
        for sp in scan_paths:
            for ln_no, ln in enumerate(sp.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if "Gemini 4 Argon" in ln:
                    argon_hits.append(f"{sp.relative_to(harness_root).as_posix()}:{ln_no}")
        checks.append({
            "id": "stale_argon",
            "label": "Zero stale 'Gemini 4 Argon' refs",
            "ok": len(argon_hits) == 0,
            "detail": f"hits={len(argon_hits)}" + (f" sample={argon_hits[:3]}" if argon_hits else ""),
        })

        office_dir = harness_root / "assets" / "office"
        office_files = sorted(p for p in office_dir.rglob("*") if p.is_file()) if office_dir.is_dir() else []
        over_220: list[str] = []
        emoji_hits: list[str] = []
        for fp in office_files:
            lines = fp.read_text(encoding="utf-8", errors="replace").splitlines()
            if len(lines) >= 220:
                over_220.append(f"{fp.name}:{len(lines)}")
            for ln_no, ln in enumerate(lines, 1):
                if any(ord(c) >= 0x1F300 or (0x2600 <= ord(c) <= 0x27BF) or ord(c) == 0xFE0F for c in ln):
                    emoji_hits.append(f"{fp.name}:{ln_no}")
                    break
        checks.append({
            "id": "office_hygiene",
            "label": "Office 19 files <220L & 0 emojis",
            "ok": len(office_files) == 19 and not over_220 and not emoji_hits,
            "detail": f"files={len(office_files)} over_220={over_220} emojis={emoji_hits}",
        })

        docs_aud = audit_docs_consistency(harness_root)
        checks.append({
            "id": "docs_sync",
            "label": "Docs <-> real inventory sync",
            "ok": bool(docs_aud.get("ok")),
            "detail": f"issues={len(docs_aud.get('issues') or [])}" + (f" sample={docs_aud['issues'][:2]}" if docs_aud.get("issues") else ""),
        })

    all_ok = all(bool(c.get("ok")) for c in checks)
    return {
        "ok": all_ok,
        "deep": bool(deep),
        "version": HARNESS_VERSION,
        "workspace": str(project_root),
        "checks": checks,
    }

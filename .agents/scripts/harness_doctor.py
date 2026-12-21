#!/usr/bin/env python3
"""IT Engine Lab v7.3.0 — Modular Deep Diagnostic Engine (pure Python 3 stdlib)."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

from harness_company import read_company_context
from harness_eco import audit_token_footprint
from harness_meta import HARNESS_VERSION, check_sync_drift
from office_mcp_server import run_office_doctor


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

    all_ok = all(bool(c.get("ok")) for c in checks)
    return {
        "ok": all_ok,
        "deep": bool(deep),
        "version": HARNESS_VERSION,
        "workspace": str(project_root),
        "checks": checks,
    }

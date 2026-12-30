#!/usr/bin/env python3
"""IT Engine Lab — Single Source of Truth for Version, Profiles & Drift Sync (Pure Python 3 stdlib)."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any


HARNESS_VERSION = "8.3.0"
HARNESS_SHORT_VERSION = "8.3"

RUNTIME_SCRIPT_FILES: tuple[str, ...] = (
    "harness_meta.py",
    "harness_secrets.py",
    "hooks_core.py",
    "hooks_exec.py",
    "hooks_guards.py",
    "hooks_session.py",
    "harness_hookify.py",
    "harness_instincts.py",
    "harness_audit.py",
    "harness_ui.py",
    "routing_engine.py",
    "runtime_detector.py",
    "harness_adapters.py",
    "harness_provider_client.py",
    "harness_agent_runtime.py",
    "harness_universal_config.py",
    "harness_orchestrator.py",
    "harness_benchmarks.py",
    "office_roster.py",
    "office_data.py",
    "office_mcp_schema.py",
    "office_mcp_handlers.py",
    "office_mcp_server.py",
    "office_http_server.py",
    "render_office_snapshot.py",
    "harness_gates.py",
    "harness_scaffold.py",
    "harness_company.py",
    "harness_doctor.py",
    "harness_evidence.py",
    "harness_runs.py",
    "harness_memory.py",
    "intel_impact.py",
    "intel_scanner.py",
    "intel_slice.py",
    "harness_intel.py",
    "harness_eval_lab.py",
    "harness_data_lab.py",
    "eco_audit.py",
    "eco_pruning.py",
    "eco_benchmarks.py",
    "harness_eco.py",
    "harness_cli.py",
    "v9_security.py",
    "v9_intelligence.py",
    "v9_memory.py",
    "v9_verifier.py",
    "v9_router.py",
    "v9_core.py",
)

ENTERPRISE_SKILL_NAMES: frozenset[str] = frozenset(
    {
        "role-marketing-pm",
        "role-growth-seo",
        "role-copywriter-brand",
        "role-sales-revops",
        "role-customer-success",
        "role-legal-compliance",
        "role-finance-bizops",
        "role-presales-solutions",
    }
)
ENTERPRISE_AGENT_NAMES: frozenset[str] = frozenset({"gtm-strategist", "business-analyst"})

BUSINESS_CORE_SKILLS: frozenset[str] = frozenset(
    {
        "protocol",
        "quickstart",
        "sdd-spec",
        "sdd-plan",
        "sdd-tasks",
        "route",
        "runbook",
        "retro",
        "harness-doctor",
        "virtual-office",
        "role-product-owner",
        "role-project-manager",
        "role-data-analyst",
        "role-ux-ui",
        *ENTERPRISE_SKILL_NAMES,
    }
)
BUSINESS_CORE_AGENTS: frozenset[str] = frozenset(
    {
        "planner",
        "critic",
        "researcher",
        "doc-writer",
        "retro",
        *ENTERPRISE_AGENT_NAMES,
    }
)

LEAN_CORE_SKILLS: frozenset[str] = frozenset(
    {
        "protocol",
        "quickstart",
        "git-workflow",
        "harness-doctor",
        "virtual-office",
        "role-developer",
        "role-ux-ui",
        "role-backend-api",
        "role-qa-automation",
        "role-project-manager",
    }
)
LEAN_CORE_AGENTS: frozenset[str] = frozenset(
    {"planner", "implementer", "tester", "critic", "debugger", "doc-writer"}
)

NANO_CORE_SKILLS: frozenset[str] = frozenset({"protocol", "harness-doctor", "virtual-office"})
NANO_CORE_AGENTS: frozenset[str] = frozenset({"planner", "implementer", "critic"})

GLOBAL_PLUGIN_DIR = Path.home() / ".gemini" / "config" / "plugins" / "it-engine-lab"


def load_custom_profile(target_root: Path) -> dict[str, list[str]] | None:
    """Load optional per-repo .harness-profile.json (skills, agents, extra_rules allowlists)."""
    for cand in (target_root / ".harness-profile.json", target_root / "harness" / ".harness-profile.json"):
        if cand.is_file():
            try:
                data = json.loads(cand.read_text(encoding="utf-8", errors="replace"))
                if isinstance(data, dict):
                    return {
                        "skills": [str(x).strip() for x in (data.get("skills") or []) if str(x).strip()],
                        "agents": [str(x).strip() for x in (data.get("agents") or []) if str(x).strip()],
                        "rules": [str(x).strip() for x in (data.get("rules") or []) if str(x).strip()],
                    }
            except Exception:
                return None
    return None


def _file_sha256(path: Path) -> str:
    if not path.is_file():
        return ""
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()[:12]
    except OSError:
        return ""


def read_plugin_meta(plugin_dir: Path) -> dict[str, Any]:
    pjson = plugin_dir / "plugin.json"
    if not pjson.is_file():
        return {"present": False, "version": "", "disabled": False}
    try:
        data = json.loads(pjson.read_text(encoding="utf-8", errors="replace"))
        return {
            "present": True,
            "version": str(data.get("version") or ""),
            "disabled": bool(data.get("disabled", False)),
        }
    except Exception:
        return {"present": True, "version": "invalid", "disabled": False}


def check_sync_drift(
    project_root: Path,
    global_plugin_dir: Path | None = None,
) -> dict[str, Any]:
    """Compare SHA-256 hashes & versions across workspace, .agents/, plugin/, and global plugin."""
    root = project_root.resolve()
    gdir = global_plugin_dir if global_plugin_dir is not None else GLOBAL_PLUGIN_DIR
    is_source_repo = (root / "scripts" / "build_antigravity_harness.py").is_file()
    local_plugin = root / "plugin" / "it-engine-lab"
    gmeta = read_plugin_meta(gdir)
    lmeta = read_plugin_meta(local_plugin)

    drifted: list[dict[str, str]] = []
    checked = 0

    def _cmp(scope: str, label: str, src: Path, dst: Path) -> None:
        nonlocal checked
        if not src.is_file():
            return
        checked += 1
        hs = _file_sha256(src)
        hd = _file_sha256(dst)
        if not dst.is_file():
            drifted.append({"scope": scope, "path": label, "reason": "missing"})
        elif hs != hd:
            drifted.append({"scope": scope, "path": label, "reason": f"hash_mismatch ({hs} != {hd})"})

    if is_source_repo:
        _cmp("workspace", ".agents/scripts/agy_hooks.py", root / "scripts" / "agy_hooks_src.py", root / ".agents" / "scripts" / "agy_hooks.py")
        for fname in RUNTIME_SCRIPT_FILES:
            _cmp("workspace", f".agents/scripts/{fname}", root / "scripts" / fname, root / ".agents" / "scripts" / fname)
        if (root / "assets" / "office").is_dir():
            for fp in sorted((root / "assets" / "office").rglob("*")):
                if fp.is_file():
                    rel = fp.relative_to(root / "assets" / "office").as_posix()
                    _cmp("workspace", f".agents/assets/office/{rel}", fp, root / ".agents" / "assets" / "office" / rel)

        if local_plugin.is_dir():
            if lmeta["version"] != HARNESS_VERSION:
                drifted.append(
                    {
                        "scope": "local_plugin",
                        "path": "plugin/it-engine-lab/plugin.json",
                        "reason": f"version_mismatch ({lmeta['version']} != {HARNESS_VERSION})",
                    }
                )
            _cmp("local_plugin", "plugin/it-engine-lab/rules/AGENTS.md", root / "AGENTS.md", local_plugin / "rules" / "AGENTS.md")
            _cmp("local_plugin", "plugin/it-engine-lab/scripts/agy_hooks.py", root / "scripts" / "agy_hooks_src.py", local_plugin / "scripts" / "agy_hooks.py")
            for fname in RUNTIME_SCRIPT_FILES:
                _cmp("local_plugin", f"plugin/it-engine-lab/scripts/{fname}", root / "scripts" / fname, local_plugin / "scripts" / fname)
            if (root / "assets" / "office").is_dir():
                for fp in sorted((root / "assets" / "office").rglob("*")):
                    if fp.is_file():
                        rel = fp.relative_to(root / "assets" / "office").as_posix()
                        _cmp("local_plugin", f"plugin/it-engine-lab/assets/office/{rel}", fp, local_plugin / "assets" / "office" / rel)

    ref_plugin = local_plugin if local_plugin.is_dir() else None
    if gmeta["present"]:
        if gmeta["version"] != HARNESS_VERSION:
            drifted.append(
                {
                    "scope": "global_plugin",
                    "path": str(gdir / "plugin.json"),
                    "reason": f"version_mismatch ({gmeta['version']} != {HARNESS_VERSION})",
                }
            )
        if ref_plugin is not None:
            _cmp("global_plugin", "global:rules/AGENTS.md", ref_plugin / "rules" / "AGENTS.md", gdir / "rules" / "AGENTS.md")
            _cmp("global_plugin", "global:scripts/agy_hooks.py", ref_plugin / "scripts" / "agy_hooks.py", gdir / "scripts" / "agy_hooks.py")
            for fname in RUNTIME_SCRIPT_FILES:
                _cmp("global_plugin", f"global:scripts/{fname}", ref_plugin / "scripts" / fname, gdir / "scripts" / fname)
            if (ref_plugin / "assets" / "office").is_dir():
                for fp in sorted((ref_plugin / "assets" / "office").rglob("*")):
                    if fp.is_file():
                        rel = fp.relative_to(ref_plugin / "assets" / "office").as_posix()
                        _cmp("global_plugin", f"global:assets/office/{rel}", fp, gdir / "assets" / "office" / rel)

    return {
        "ok": len(drifted) == 0,
        "version": HARNESS_VERSION,
        "workspace": str(root),
        "is_source_repo": is_source_repo,
        "checked_files": checked,
        "local_plugin_version": lmeta["version"],
        "global_plugin_present": gmeta["present"],
        "global_plugin_version": gmeta["version"],
        "global_plugin_disabled": gmeta["disabled"],
        "drift_count": len(drifted),
        "drifted": drifted,
    }


def _safe_copy_tree(src: Path, dst: Path) -> None:
    if dst.exists():
        try:
            shutil.rmtree(dst)
        except PermissionError:
            shutil.copytree(src, dst, dirs_exist_ok=True)
            return
    shutil.copytree(src, dst)


def fix_sync_drift(
    project_root: Path,
    global_plugin_dir: Path | None = None,
    preserve_disabled: bool = True,
) -> dict[str, Any]:
    """Synchronize workspace .agents/, local plugin/, and global plugin to eliminate drift."""
    root = project_root.resolve()
    gdir = global_plugin_dir if global_plugin_dir is not None else GLOBAL_PLUGIN_DIR
    is_source_repo = (root / "scripts" / "build_antigravity_harness.py").is_file()
    local_plugin = root / "plugin" / "it-engine-lab"
    synced: list[str] = []

    if is_source_repo:
        ws_scripts = root / ".agents" / "scripts"
        ws_scripts.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / "scripts" / "agy_hooks_src.py", ws_scripts / "agy_hooks.py")
        synced.append(".agents/scripts/agy_hooks.py")
        for fname in RUNTIME_SCRIPT_FILES:
            sf = root / "scripts" / fname
            if sf.is_file():
                shutil.copy2(sf, ws_scripts / fname)
                synced.append(f".agents/scripts/{fname}")
        if (root / "assets" / "office").is_dir():
            _safe_copy_tree(root / "assets" / "office", root / ".agents" / "assets" / "office")
            synced.append(".agents/assets/office/")

        if local_plugin.is_dir():
            lp_scripts = local_plugin / "scripts"
            lp_scripts.mkdir(parents=True, exist_ok=True)
            shutil.copy2(root / "scripts" / "agy_hooks_src.py", lp_scripts / "agy_hooks.py")
            for fname in RUNTIME_SCRIPT_FILES:
                sf = root / "scripts" / fname
                if sf.is_file():
                    shutil.copy2(sf, lp_scripts / fname)
            if (root / "scripts" / "install_antigravity.py").is_file():
                shutil.copy2(root / "scripts" / "install_antigravity.py", lp_scripts / "install_antigravity.py")
            if (root / "AGENTS.md").is_file():
                (local_plugin / "rules").mkdir(parents=True, exist_ok=True)
                shutil.copy2(root / "AGENTS.md", local_plugin / "rules" / "AGENTS.md")
            if (root / "assets" / "office").is_dir():
                _safe_copy_tree(root / "assets" / "office", local_plugin / "assets" / "office")
            if (root / "harness" / "restrictions" / "critical-actions.txt").is_file():
                dst_ca = local_plugin / "harness" / "restrictions" / "critical-actions.txt"
                dst_ca.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(root / "harness" / "restrictions" / "critical-actions.txt", dst_ca)
            synced.append("plugin/it-engine-lab/")

    if local_plugin.is_dir() and gdir.exists():
        was_disabled = read_plugin_meta(gdir)["disabled"] if preserve_disabled else False
        _safe_copy_tree(local_plugin, gdir)
        if was_disabled:
            pjson = gdir / "plugin.json"
            if pjson.is_file():
                try:
                    data = json.loads(pjson.read_text(encoding="utf-8", errors="replace"))
                    data["disabled"] = True
                    pjson.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")
                except Exception:
                    pass
        synced.append(str(gdir))

    after = check_sync_drift(root, global_plugin_dir=gdir)
    after["synced"] = synced
    return after

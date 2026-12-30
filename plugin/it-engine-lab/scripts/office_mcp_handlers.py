#!/usr/bin/env python3
"""IT Engine Lab — Shared Office Operations & Handlers (VIEW / STATE / ACTION / AUDIT).

Single source of truth for Virtual Office business logic consumed identically by:
  - `office_mcp_server.py` (JSON-RPC 2.0 / MCP stdio transport)
  - `office_http_server.py` (`office --serve` HTTP Control Center)

Zero imports of `office_mcp_server`, `office_http_server`, or `harness_cli`.
Pure Python 3 stdlib.
"""

from __future__ import annotations

import ctypes
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent

try:
    from harness_audit import run_harness_audit
    from harness_company import export_deliverable_html, run_squad, write_company_context
    from harness_eco import audit_token_footprint, generate_handoff_snapshot
    from harness_gates import (
        create_checkpoint,
        evaluate_gates,
        list_checkpoints,
        set_work_mode,
        verify_checkpoint,
    )
    from harness_hookify import set_hook_profile
    from harness_instincts import add_instinct, list_instincts, reinforce_instinct
    from harness_meta import HARNESS_VERSION
    from harness_runs import transition_run
    from harness_scaffold import generate_project_report
    from office_data import collect_office_state, parse_progress
    from render_office_snapshot import find_roots
    from routing_engine import set_pinned_office_workspace
    from runtime_detector import detect_local_runtimes
except ImportError:
    from .harness_audit import run_harness_audit
    from .harness_company import export_deliverable_html, run_squad, write_company_context
    from .harness_eco import audit_token_footprint, generate_handoff_snapshot
    from .harness_gates import (
        create_checkpoint,
        evaluate_gates,
        list_checkpoints,
        set_work_mode,
        verify_checkpoint,
    )
    from .harness_hookify import set_hook_profile
    from .harness_instincts import add_instinct, list_instincts, reinforce_instinct
    from .harness_meta import HARNESS_VERSION
    from .harness_runs import transition_run
    from .harness_scaffold import generate_project_report
    from .office_data import collect_office_state, parse_progress
    from .render_office_snapshot import find_roots
    from .routing_engine import set_pinned_office_workspace
    from .runtime_detector import detect_local_runtimes


ALLOWED_ARTIFACTS: dict[str, tuple[str, ...]] = {
    "spec.md": ("spec", "spec.md"),
    "plan.md": ("spec", "plan.md"),
    "tasks.md": ("spec", "tasks.md"),
    "credentials.md": ("spec", "credentials.md"),
    "runbook.md": ("spec", "runbook.md"),
    "PROGRESS.md": ("state", "PROGRESS.md"),
    "DECISIONS.md": ("state", "DECISIONS.md"),
    "HANDOFF.md": ("state", "HANDOFF.md"),
    "CODEBASE-MAP.md": ("state", "CODEBASE-MAP.md"),
    "LESSONS.md": ("feedback", "LESSONS.md"),
    "BRAND-CONTEXT.md": ("company", "BRAND-CONTEXT.md"),
}


# ---------------------------------------------------------------------------
# VIEW operations
# ---------------------------------------------------------------------------

def op_get_state(project_root: Path, harness_root: Path) -> tuple[dict[str, Any], str]:
    state = collect_office_state(project_root, harness_root)
    proj = state["project"]
    m = state["metrics"]
    summary = (
        f"IT Engine Office v{HARNESS_VERSION} ({state['mode']} mode) | Workspace: {state['workspace']} | "
        f"Project: {proj.get('display_name', proj['name'])} (phase {proj['phase']}/7, status={proj['phase_status']}) | "
        f"Skills: {m['skills_count']}, Subagents: {m['subagents_count']}, Guardrails: {m['policy_total']}"
    )
    return state, summary


def copy_text_to_os_clipboard(text: str) -> dict[str, Any]:
    """Copy UTF-8 text directly to the host OS clipboard (pure Python stdlib, bypasses iframe sandbox)."""
    val = str(text or "")
    if not val:
        return {"ok": False, "error": "empty text"}
    if len(val) > 65536:
        val = val[:65536]
    if os.environ.get("IT_ENGINE_LAB_CLIPBOARD_DRYRUN") == "1":
        return {"ok": True, "backend": "dryrun", "length": len(val)}

    if os.name == "nt":
        try:
            u32 = ctypes.windll.user32
            k32 = ctypes.windll.kernel32
            k32.GlobalAlloc.argtypes = [ctypes.c_uint, ctypes.c_size_t]
            k32.GlobalAlloc.restype = ctypes.c_void_p
            k32.GlobalLock.argtypes = [ctypes.c_void_p]
            k32.GlobalLock.restype = ctypes.c_void_p
            k32.GlobalUnlock.argtypes = [ctypes.c_void_p]
            k32.GlobalUnlock.restype = ctypes.c_int
            k32.GlobalFree.argtypes = [ctypes.c_void_p]
            k32.GlobalFree.restype = ctypes.c_void_p
            u32.OpenClipboard.argtypes = [ctypes.c_void_p]
            u32.OpenClipboard.restype = ctypes.c_int
            u32.EmptyClipboard.argtypes = []
            u32.EmptyClipboard.restype = ctypes.c_int
            u32.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]
            u32.SetClipboardData.restype = ctypes.c_void_p
            u32.CloseClipboard.argtypes = []
            u32.CloseClipboard.restype = ctypes.c_int

            raw_u16 = (val + "\x00").encode("utf-16-le")
            hmem = k32.GlobalAlloc(0x0002, len(raw_u16))
            if not hmem:
                raise OSError("GlobalAlloc failed")
            ptr = k32.GlobalLock(hmem)
            if not ptr:
                k32.GlobalFree(hmem)
                raise OSError("GlobalLock failed")
            ctypes.memmove(ptr, raw_u16, len(raw_u16))
            k32.GlobalUnlock(hmem)

            opened = False
            for _ in range(5):
                if u32.OpenClipboard(None):
                    opened = True
                    break
                time.sleep(0.02)
            if not opened:
                k32.GlobalFree(hmem)
                raise OSError("OpenClipboard busy")
            try:
                u32.EmptyClipboard()
                if not u32.SetClipboardData(13, hmem):  # CF_UNICODETEXT = 13
                    k32.GlobalFree(hmem)
                    raise OSError("SetClipboardData failed")
            finally:
                u32.CloseClipboard()
            return {"ok": True, "backend": "win32", "length": len(val)}
        except Exception as exc:
            clip_bin = shutil.which("clip")
            if clip_bin:
                try:
                    subprocess.run([clip_bin], input=val.encode("utf-16-le"), check=True, timeout=5)
                    return {"ok": True, "backend": "clip.exe", "length": len(val)}
                except Exception:
                    pass
            return {"ok": False, "error": str(exc)}

    for cmd in (["pbcopy"], ["wl-copy"], ["xclip", "-selection", "clipboard"], ["xsel", "--clipboard", "--input"]):
        if shutil.which(cmd[0]):
            try:
                subprocess.run(cmd, input=val.encode("utf-8"), check=True, timeout=5)
                return {"ok": True, "backend": cmd[0], "length": len(val)}
            except Exception:
                continue
    return {"ok": False, "error": "No OS clipboard utility found"}


def read_whitelisted_artifact(project_root: Path, name: str, max_chars: int = 12000) -> dict[str, Any]:
    clean = str(name or "").strip()
    if clean.startswith("squad:"):
        sq_name = clean[6:].strip()
        if not sq_name or "/" in sq_name or "\\" in sq_name or ".." in sq_name or not re.match(r"^[A-Za-z0-9._-]+\.md$", sq_name):
            return {"ok": False, "name": clean, "error": f"Invalid squad artifact: {clean}"}
        target = project_root / "harness" / "specs" / "squads" / sq_name
    elif "/" in clean or "\\" in clean or ".." in clean or clean not in ALLOWED_ARTIFACTS:
        return {"ok": False, "name": clean, "error": f"Artifact not in read-only whitelist: {clean}"}
    else:
        kind, fname = ALLOWED_ARTIFACTS[clean]
        if kind == "spec":
            prog, _ = parse_progress(project_root / "harness" / "state" / "PROGRESS.md")
            slug = str(prog.get("slug") or prog.get("project") or "none").strip()
            if not slug or slug == "none":
                return {"ok": False, "name": clean, "error": "No active project slug in PROGRESS.md"}
            target = project_root / "harness" / "specs" / "projects" / slug / fname
        elif kind == "state":
            target = project_root / "harness" / "state" / fname
        elif kind == "feedback":
            target = project_root / "harness" / "feedback" / fname
        else:
            target = project_root / "harness" / "company" / fname

    try:
        resolved = target.resolve()
        root_res = project_root.resolve()
        if root_res not in resolved.parents:
            return {"ok": False, "name": clean, "error": "Path escapes workspace root"}
    except Exception:
        return {"ok": False, "name": clean, "error": "Invalid artifact path"}

    if not resolved.is_file():
        return {"ok": False, "name": clean, "exists": False, "error": f"File not found: {clean}"}
    txt = resolved.read_text(encoding="utf-8", errors="replace")
    truncated = len(txt) > max_chars
    return {
        "ok": True,
        "name": clean,
        "exists": True,
        "path": str(resolved.relative_to(project_root.resolve()).as_posix()),
        "file_uri": resolved.as_uri(),
        "lines": len(txt.splitlines()),
        "truncated": truncated,
        "content": txt[:max_chars],
    }


# ---------------------------------------------------------------------------
# STATE operations
# ---------------------------------------------------------------------------

def op_select_workspace(workspace_path: str | None) -> dict[str, Any]:
    ws_sel = str(workspace_path or "").strip() or None
    return set_pinned_office_workspace(ws_sel)


def switch_office_project(project_root: Path, slug: str) -> dict[str, Any]:
    """Switch active project slug in harness/state/PROGRESS.md after validating directory exists."""
    clean = str(slug or "").strip()
    if not clean or "/" in clean or "\\" in clean or ".." in clean:
        return {"ok": False, "error": f"Invalid project slug: {clean}"}
    pdir = project_root.resolve() / "harness" / "specs" / "projects" / clean
    if not pdir.is_dir():
        return {"ok": False, "error": f"Project not found: {clean}"}
    prog = project_root.resolve() / "harness" / "state" / "PROGRESS.md"
    if not prog.is_file():
        return {"ok": False, "error": "PROGRESS.md not found"}

    today = date.today().isoformat()
    text = prog.read_text(encoding="utf-8", errors="replace")
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) == 3:
            kv: dict[str, str] = {}
            order: list[str] = []
            for ln in parts[1].strip().splitlines():
                if ":" in ln:
                    k, v = ln.split(":", 1)
                    k = k.strip()
                    kv[k] = v.strip()
                    order.append(k)
            for k, v in (("project", clean), ("slug", clean), ("updated", today)):
                if k not in kv:
                    order.append(k)
                kv[k] = v
            text = "---\n" + "\n".join(f"{k}: {kv[k]}" for k in order) + "\n---" + parts[2]
    if not text.endswith("\n"):
        text += "\n"
    text += f"- {today}: Proyecto activo cambiado a `{clean}` desde Oficina Virtual.\n"
    prog.write_text(text, encoding="utf-8", newline="\n")
    return {"ok": True, "active": clean, "workspace": str(project_root.resolve())}


def op_set_mode(project_root: Path, mode: str) -> dict[str, Any]:
    return set_work_mode(project_root, str(mode or "auto"))


def op_set_hook_profile(project_root: Path, profile: str) -> dict[str, Any]:
    return set_hook_profile(project_root, str(profile or "standard"))


def op_set_company(project_root: Path, name: str, stack: str = "", value_prop: str = "") -> dict[str, Any]:
    return write_company_context(
        project_root,
        name=str(name or ""),
        stack=str(stack or ""),
        value_prop=str(value_prop or ""),
    )


# ---------------------------------------------------------------------------
# ACTION operations
# ---------------------------------------------------------------------------

def op_generate_handoff(project_root: Path, harness_root: Path) -> dict[str, Any]:
    rep = generate_handoff_snapshot(project_root, harness_root)
    try:
        rep["content"] = Path(rep["path"]).read_text(encoding="utf-8", errors="replace")
    except OSError:
        rep["content"] = ""
    return rep


def export_office_report(project_root: Path, harness_root: Path) -> dict[str, Any]:
    """Generate PROJECT-REPORT.md from live gates, FinOps, and PROGRESS telemetry."""
    rep = generate_project_report(project_root, harness_root)
    if rep.get("ok") and rep.get("path"):
        try:
            rep["file_uri"] = Path(rep["path"]).resolve().as_uri()
        except Exception:
            pass
    return rep


def op_checkpoint(project_root: Path, harness_root: Path, action: str = "list", name: str = "") -> tuple[dict[str, Any], str]:
    act = str(action or "list").strip().lower()
    cp_name = str(name or "").strip()
    if act == "create":
        if not cp_name:
            cp_name = "cp-" + datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        rep = create_checkpoint(project_root, harness_root, cp_name)
        txt = f"Checkpoint created: {cp_name}" if rep.get("ok") else str(rep.get("error"))
    elif act == "verify":
        if not cp_name:
            cps = list_checkpoints(project_root)
            cp_name = str(cps[-1].get("name") or "") if cps else ""
        rep = verify_checkpoint(project_root, harness_root, cp_name)
        txt = f"Checkpoint verified: {cp_name}" if rep.get("ok") else str(rep.get("error"))
    else:
        cps = list_checkpoints(project_root)
        rep = {"ok": True, "checkpoints": cps[-10:], "count": len(cps)}
        txt = f"Checkpoints: {len(cps)}"
    return rep, txt


def op_manage_instincts(
    project_root: Path,
    action: str = "list",
    instinct_id: str = "",
    trigger: str = "",
    rule: str = "",
    domain: str = "workflow",
) -> tuple[dict[str, Any], str]:
    act = str(action or "list").strip().lower()
    iid = str(instinct_id or "").strip()
    if act == "add":
        trig = str(trigger or f"when working in {project_root.name}").strip()
        rule_txt = str(rule or "").strip()
        dom = str(domain or "workflow").strip()
        rep = add_instinct(project_root, iid, trig, rule_txt, domain=dom)
        txt = f"Instinct added: {iid}" if rep.get("ok") else str(rep.get("error"))
    elif act == "reinforce":
        rep = reinforce_instinct(project_root, iid)
        txt = f"Instinct reinforced: {iid}" if rep.get("ok") else str(rep.get("error"))
    else:
        items = list_instincts(project_root)
        rep = {"ok": True, "instincts": items[:20], "count": len(items)}
        txt = f"Instincts: {len(items)}"
    return rep, txt


def op_run_squad(project_root: Path, squad: str = "proposal", target: str = "demo", *, apply: bool = True) -> dict[str, Any]:
    return run_squad(
        project_root,
        str(squad or "proposal"),
        str(target or "demo"),
        apply=bool(apply),
    )


def op_run_action(project_root: Path, run_id: str, action: str = "pause") -> dict[str, Any]:
    return transition_run(
        project_root,
        str(run_id or ""),
        str(action or "pause"),
    )


def op_export_squad_deliverable(project_root: Path, filename: str) -> tuple[int, dict[str, Any]]:
    fname = str(filename or "").strip()
    if not fname or "/" in fname or "\\" in fname or ".." in fname or not fname.endswith(".md"):
        return 400, {"ok": False, "error": "Invalid squad deliverable filename."}
    src_md = (project_root / "harness" / "specs" / "squads" / fname).resolve()
    squads_root = (project_root / "harness" / "specs" / "squads").resolve()
    if not src_md.is_relative_to(squads_root) or not src_md.is_file():
        return 404, {"ok": False, "error": f"Deliverable not found: {fname}"}
    rep = export_deliverable_html(project_root, src_md)
    return (200 if rep.get("ok") else 400), rep


# ---------------------------------------------------------------------------
# AUDIT operations
# ---------------------------------------------------------------------------

def run_office_doctor(project_root: Path, harness_root: Path) -> dict[str, Any]:
    candidates = [
        project_root / ".agents" / "skills" / "harness-doctor" / "scripts" / "validate.py",
        harness_root / "skills" / "harness-doctor" / "scripts" / "validate.py",
        harness_root / ".agents" / "skills" / "harness-doctor" / "scripts" / "validate.py",
    ]
    val_script = next((p for p in candidates if p.is_file()), None)
    if val_script is None:
        return {"ok": False, "returncode": 1, "output": "validate.py not found in workspace or plugin.", "target": str(project_root)}
    target = harness_root if (harness_root / "plugin.json").is_file() and not (project_root / ".agents").is_dir() else project_root
    proc = subprocess.run(
        [sys.executable, str(val_script), str(target)],
        capture_output=True,
        text=True,
        timeout=25,
    )
    out = (proc.stdout + "\n" + proc.stderr).strip()
    return {"ok": proc.returncode == 0, "returncode": proc.returncode, "output": out, "target": str(target)}


def op_run_gate_check(project_root: Path) -> dict[str, Any]:
    return evaluate_gates(project_root)


def op_token_audit(project_root: Path, harness_root: Path) -> dict[str, Any]:
    return audit_token_footprint(project_root, harness_root)


def run_office_guard_test(project_root: Path, harness_root: Path, command: str) -> dict[str, Any]:
    cmd_str = (command or "").strip()
    if not cmd_str:
        return {"ok": False, "decision": "allow", "reason": "empty command", "command": ""}
    candidates = [
        project_root / ".agents" / "scripts" / "agy_hooks.py",
        harness_root / ".agents" / "scripts" / "agy_hooks.py",
        harness_root / "scripts" / "agy_hooks.py",
        SCRIPT_DIR / "agy_hooks.py",
        SCRIPT_DIR / "agy_hooks_src.py",
    ]
    hook_script = next((p for p in candidates if p.is_file()), None)
    if hook_script is None:
        return {"ok": False, "decision": "error", "reason": "agy_hooks.py not found", "command": cmd_str}
    payload = {"toolCall": {"name": "run_command", "args": {"CommandLine": cmd_str}}, "cwd": str(project_root)}
    env = dict(os.environ)
    env["IT_ENGINE_LAB_AUDIT"] = "0"
    env["IT_ENGINE_LAB_ACTIVE_POINTER"] = "0"
    proc = subprocess.run(
        [sys.executable, str(hook_script), "guard-command"],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        timeout=15,
        env=env,
    )
    try:
        res = json.loads((proc.stdout or "").strip() or "{}")
    except Exception:
        res = {"decision": "error", "reason": (proc.stdout + proc.stderr).strip()}
    return {
        "ok": proc.returncode == 0,
        "command": cmd_str,
        "decision": str(res.get("decision") or "allow"),
        "reason": str(res.get("reason") or "allowed by policy"),
    }


def op_run_audit(project_root: Path, harness_root: Path) -> dict[str, Any]:
    return run_harness_audit(project_root, harness_root)


def op_detect_runtimes(include_ollama: bool = True) -> dict[str, Any]:
    return detect_local_runtimes(include_ollama=bool(include_ollama))


# ---------------------------------------------------------------------------
# Unified Operation Dispatcher (shared by MCP & HTTP)
# ---------------------------------------------------------------------------

def _result(
    data: dict[str, Any],
    summary: str,
    *,
    is_error: bool = False,
    http_status: int | None = None,
    meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    ok = bool(data.get("ok", not is_error))
    status = http_status if http_status is not None else (200 if ok else 400)
    return {
        "known": True,
        "ok": ok,
        "is_error": is_error,
        "http_status": status,
        "summary": summary,
        "data": data,
        "meta": meta,
    }


def _op_universal_diagnose(project_root: Path, harness_root: Path, args: dict[str, Any], default_include_ollama: bool) -> dict[str, Any]:
    from harness_universal_config import diagnose_ecosystem  # noqa: E402

    rep = diagnose_ecosystem(project_root, probe_local=bool(args.get("probe_local", False)), probe_version=False)
    txt = f"Mode={rep['recommended_mode']} | Providers={len(rep['available_providers'])} | Agents={len(rep['available_agents'])}"
    return _result(rep, txt, is_error=False, http_status=200)


def _op_set_universal_config(project_root: Path, harness_root: Path, args: dict[str, Any], default_include_ollama: bool) -> dict[str, Any]:
    from harness_universal_config import update_universal_config  # noqa: E402

    updates: dict[str, Any] = {}
    if args.get("mode"):
        updates["mode"] = str(args["mode"]).strip().lower()
    if args.get("strategy") or args.get("routing_strategy"):
        updates["routing_strategy"] = str(args.get("strategy") or args.get("routing_strategy")).strip().lower()
    if "primary_provider" in args:
        updates["primary_provider"] = str(args.get("primary_provider") or "").strip().lower()
    if "local_only" in args:
        updates["privacy"] = {"local_only": bool(args["local_only"]), "allow_remote_cloud": not bool(args["local_only"])}
    scope = str(args.get("scope") or "project")
    rep = update_universal_config(project_root, updates, scope=scope)
    txt = f"Universal config updated ({scope}): {list(updates.keys())}" if rep.get("ok") else str(rep.get("error"))
    return _result(rep, txt, is_error=not rep.get("ok"))


def _op_orchestrate_workflow(project_root: Path, harness_root: Path, args: dict[str, Any], default_include_ollama: bool) -> dict[str, Any]:
    from harness_orchestrator import run_adaptive_workflow  # noqa: E402

    obj = str(args.get("objective") or args.get("target") or "Verify workspace").strip()
    wf_ovr: dict[str, Any] = {}
    if args.get("mode"):
        wf_ovr["mode"] = str(args["mode"]).strip().lower()
    if args.get("strategy"):
        wf_ovr["routing_strategy"] = str(args["strategy"]).strip().lower()
    rep = run_adaptive_workflow(
        project_root,
        obj,
        workflow_overrides=wf_ovr or None,
        dry_run=bool(args.get("dry_run", True)),
    )
    txt = f"Workflow {rep.get('session_id', '-')}: {rep.get('status')} ({rep.get('mode')}/{rep.get('strategy')})"
    return _result(rep, txt, is_error=not rep.get("ok"), http_status=200)


def _op_v9_status(project_root: Path, harness_root: Path, args: dict[str, Any], default_include_ollama: bool) -> dict[str, Any]:
    from v9_core import EngineeringControlCenter  # noqa: E402

    rep = EngineeringControlCenter(project_root).status()
    ri = rep.get("repo_intelligence") or {}
    txt = f"v9 {rep.get('engine_version')}: {ri.get('file_count', 0)} py files, {ri.get('cycle_count', 0)} cycles, last={rep['last_run']['status']}"
    return _result(rep, txt, is_error=not rep.get("ok"), http_status=200)


def _op_v9_plan(project_root: Path, harness_root: Path, args: dict[str, Any], default_include_ollama: bool) -> dict[str, Any]:
    from v9_core import EngineeringControlCenter  # noqa: E402

    obj = str(args.get("objective") or args.get("target") or "Audit and verify module").strip()
    rep = EngineeringControlCenter(project_root).plan_objective(obj)
    txt = f"v9 Plan: {rep.get('task_count', 0)} tasks, {len(rep.get('conflict_safe_waves') or [])} conflict-safe waves"
    return _result(rep, txt, is_error=not rep.get("ok"), http_status=200)


def _op_v9_verify(project_root: Path, harness_root: Path, args: dict[str, Any], default_include_ollama: bool) -> dict[str, Any]:
    from v9_verifier import run_static_checks  # noqa: E402

    raw_files = args.get("files") or []
    files = [str(f) for f in raw_files if str(f).strip()]
    if not files:
        files = [str(p.relative_to(project_root).as_posix()) for p in sorted((project_root / "scripts").glob("v9_*.py"))] if (project_root / "scripts").is_dir() else []
    rep = run_static_checks(project_root, files)
    txt = f"v9 Static Verify: {rep['checked_files']} file(s), {len(rep['issues'])} issue(s)"
    return _result(rep, txt, is_error=not rep.get("ok"), http_status=200)


def _op_open_or_state(name: str, pr: Path, hr: Path, args: dict[str, Any], inc: bool) -> dict[str, Any]:
    state, summary = op_get_state(pr, hr)
    meta = {"ui": {"resourceUri": "ui://it-engine-lab/office.html"}} if name == "open_virtual_office" else None
    return _result(state, summary, http_status=200, meta=meta)


def _op_detect_runtimes_wrap(pr: Path, hr: Path, args: dict[str, Any], inc: bool) -> dict[str, Any]:
    rep = op_detect_runtimes(include_ollama=bool(args.get("include_ollama", inc)))
    live = rep.get("antigravity_live") or {}
    txt = f"Runtimes: {', '.join(rep.get('installed_ids') or []) or 'none'} | Live model: {live.get('active_model_display', 'Sin detectar')} | Cache hit: {live.get('cache_hit_pct', 0)}%"
    return _result(rep, txt, is_error=False, http_status=200)


def _op_read_artifact_wrap(pr: Path, hr: Path, args: dict[str, Any], inc: bool) -> dict[str, Any]:
    rep = read_whitelisted_artifact(pr, str(args.get("name") or ""))
    if not rep.get("ok"):
        return _result(rep, str(rep.get("error") or "Error"), is_error=True, http_status=400)
    return _result(rep, f"{rep['name']} ({rep['lines']} lines)", http_status=200)


def _op_export_squad_wrap(pr: Path, hr: Path, args: dict[str, Any], inc: bool) -> dict[str, Any]:
    sc, rep = op_export_squad_deliverable(pr, str(args.get("file") or ""))
    return _result(rep, f"Squad export: {rep.get('path') or rep.get('error')}", is_error=(sc >= 400), http_status=sc)


def _op_token_audit_wrap(pr: Path, hr: Path, args: dict[str, Any], inc: bool) -> dict[str, Any]:
    rep = op_token_audit(pr, hr)
    txt = f"Token Audit: ~{rep['total_tokens_per_turn']} tok/turn (workspace ~{rep['workspace_tokens_per_turn']}, plugins ~{rep['plugins_tokens_per_turn']}, potential savings ~{rep['potential_savings_tokens_per_turn']} tok/turn)"
    return _result(rep, txt, http_status=200)


def _op_checkpoint_wrap(pr: Path, hr: Path, args: dict[str, Any], inc: bool) -> dict[str, Any]:
    rep, txt = op_checkpoint(pr, hr, action=str(args.get("action") or "list"), name=str(args.get("name") or ""))
    return _result(rep, txt, is_error=not rep.get("ok"))


def _op_instincts_wrap(pr: Path, hr: Path, args: dict[str, Any], inc: bool) -> dict[str, Any]:
    rep, txt = op_manage_instincts(
        pr,
        action=str(args.get("action") or "list"),
        instinct_id=str(args.get("id") or ""),
        trigger=str(args.get("trigger") or ""),
        rule=str(args.get("rule") or args.get("action_text") or ""),
        domain=str(args.get("domain") or "workflow"),
    )
    return _result(rep, txt, is_error=not rep.get("ok"))


_OP_DISPATCH: dict[str, Any] = {
    "open_virtual_office": lambda pr, hr, a, inc: _op_open_or_state("open_virtual_office", pr, hr, a, inc),
    "office_get_state": lambda pr, hr, a, inc: _op_open_or_state("office_get_state", pr, hr, a, inc),
    "office_run_doctor": lambda pr, hr, a, inc: (lambda r: _result(r, r["output"], is_error=not r["ok"], http_status=200))(run_office_doctor(pr, hr)),
    "office_run_gate_check": lambda pr, hr, a, inc: (lambda r: _result(r, f"Gate Check ({r['project']}): {r['passed']} PASS, {r['failed']} FAIL", http_status=200))(op_run_gate_check(pr)),
    "office_token_audit": _op_token_audit_wrap,
    "office_generate_handoff": lambda pr, hr, a, inc: (lambda r: _result(r, f"Handoff generated: {r['path']} ({r['lines']} lines, ~{r['est_tokens']} tok)", http_status=200))(op_generate_handoff(pr, hr)),
    "office_test_guard": lambda pr, hr, a, inc: (lambda r: _result(r, f"Guard [{r['decision']}]: {r['reason']}", http_status=200))(run_office_guard_test(pr, hr, str(a.get("command") or ""))),
    "office_read_artifact": _op_read_artifact_wrap,
    "office_copy_text": lambda pr, hr, a, inc: (lambda r: _result(r, "Copied" if r.get("ok") else str(r.get("error") or "Copy failed"), is_error=not r.get("ok"), http_status=200))(copy_text_to_os_clipboard(str(a.get("text") or ""))),
    "office_switch_project": lambda pr, hr, a, inc: (lambda r: _result(r, f"Switched to {r['active']}" if r.get("ok") else str(r.get("error") or "Switch failed"), is_error=not r.get("ok")))(switch_office_project(pr, str(a.get("slug") or ""))),
    "office_export_report": lambda pr, hr, a, inc: (lambda r: _result(r, f"Report written -> {r.get('path')}" if r.get("ok") else "Report failed", is_error=not r.get("ok"), http_status=200))(export_office_report(pr, hr)),
    "office_run_audit": lambda pr, hr, a, inc: (lambda r: _result(r, f"Harness Audit: {r['overall_score']}/{r['max_score']} ({r['pct']}% · Grade {r['grade']})", http_status=200))(op_run_audit(pr, hr)),
    "office_set_mode": lambda pr, hr, a, inc: (lambda r: _result(r, f"Work mode -> {r.get('mode')}" if r.get("ok") else str(r.get("error")), is_error=not r.get("ok")))(op_set_mode(pr, str(a.get("mode") or "auto"))),
    "office_set_hook_profile": lambda pr, hr, a, inc: (lambda r: _result(r, f"Hook profile -> {r.get('profile')}" if r.get("ok") else str(r.get("error")), is_error=not r.get("ok")))(op_set_hook_profile(pr, str(a.get("profile") or "standard"))),
    "office_checkpoint": _op_checkpoint_wrap,
    "office_manage_instincts": _op_instincts_wrap,
    "office_detect_runtimes": _op_detect_runtimes_wrap,
    "office_run_squad": lambda pr, hr, a, inc: (lambda r: _result(r, f"Squad {r.get('squad')}: {r.get('deliverable_rel')}" if r.get("ok") else str(r.get("error")), is_error=not r.get("ok")))(op_run_squad(pr, squad=str(a.get("squad") or "proposal"), target=str(a.get("target") or "demo"), apply=bool(a.get("apply", True)))),
    "office_set_company": lambda pr, hr, a, inc: (lambda r: _result(r, f"Company saved: {a.get('name')}" if r.get("ok") else str(r.get("error")), is_error=not r.get("ok")))(op_set_company(pr, name=str(a.get("name") or ""), stack=str(a.get("stack") or ""), value_prop=str(a.get("value_prop") or ""))),
    "office_run_action": lambda pr, hr, a, inc: (lambda r: _result(r, f"Run {a.get('run_id')}: {a.get('action')}" if r.get("ok") else str(r.get("error")), is_error=not r.get("ok")))(op_run_action(pr, run_id=str(a.get("run_id") or ""), action=str(a.get("action") or "pause"))),
    "office_export_squad_deliverable": _op_export_squad_wrap,
    "office_universal_diagnose": _op_universal_diagnose,
    "office_set_universal_config": _op_set_universal_config,
    "office_orchestrate_workflow": _op_orchestrate_workflow,
    "office_v9_status": _op_v9_status,
    "office_v9_plan": _op_v9_plan,
    "office_v9_verify": _op_v9_verify,
}


def execute_office_operation(
    name: str,
    args: dict[str, Any],
    *,
    project_root: Path | None = None,
    harness_root: Path | None = None,
    default_include_ollama: bool = True,
) -> dict[str, Any]:
    """Execute one internal Office operation via flat dispatch table (transport-neutral)."""
    if name == "office_select_workspace":
        ws_sel = str(args.get("workspace_path") or args.get("workspace") or "").strip() or None
        rep = op_select_workspace(ws_sel)
        summary = f"Office workspace mode -> {rep.get('mode')} ({rep.get('workspace') or 'auto'})" if rep.get("ok") else str(rep.get("error") or "Workspace switch failed")
        return _result(rep, summary, is_error=not rep.get("ok"))

    handler = _OP_DISPATCH.get(name)
    if handler is None:
        return {
            "known": False,
            "ok": False,
            "is_error": True,
            "http_status": 404,
            "summary": f"Unknown tool: {name}",
            "data": {"ok": False, "error": f"Unknown tool: {name}"},
            "meta": None,
        }
    if project_root is None or harness_root is None:
        ws_arg = str(args.get("workspace_path") or "").strip() or None
        project_root, harness_root = find_roots(ws_arg, follow_active=(ws_arg is None))
    return handler(project_root, harness_root, args, default_include_ollama)

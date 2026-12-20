#!/usr/bin/env python3
"""IT Engine Lab — Pure stdlib MCP App Server for the Virtual Agent Office.

Supports stdio JSON-RPC 2.0 (both newline-delimited MCP stdio and Content-Length framing)
and Antigravity MCP Apps (SEP-1865 + aux_pane / global entrypoints).
"""

from __future__ import annotations

import ctypes
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any


SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from harness_eco import audit_token_footprint, generate_handoff_snapshot  # noqa: E402
from harness_gates import evaluate_gates  # noqa: E402
from harness_meta import HARNESS_VERSION  # noqa: E402
from harness_scaffold import generate_project_report  # noqa: E402
from office_data import collect_office_state  # noqa: E402
from render_office_snapshot import find_roots, render_office_html  # noqa: E402


APP_URI = "ui://it-engine-lab/office.html"
SERVER_INFO = {"name": "it-engine-lab-office", "version": HARNESS_VERSION}
FRAMING_MODE: str | None = None  # "line" or "cl"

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


def read_whitelisted_artifact(project_root: Path, name: str, max_chars: int = 12000) -> dict[str, Any]:
    clean = str(name or "").strip()
    if "/" in clean or "\\" in clean or ".." in clean or clean not in ALLOWED_ARTIFACTS:
        return {"ok": False, "name": clean, "error": f"Artifact not in read-only whitelist: {clean}"}
    kind, fname = ALLOWED_ARTIFACTS[clean]
    if kind == "spec":
        from office_data import parse_progress  # noqa: E402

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
    from datetime import date  # noqa: E402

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
    prog.write_text(text, encoding="utf-8")
    return {"ok": True, "active": clean, "workspace": str(project_root.resolve())}


def export_office_report(project_root: Path, harness_root: Path) -> dict[str, Any]:
    """Generate PROJECT-REPORT.md from live gates, FinOps, and PROGRESS telemetry."""
    rep = generate_project_report(project_root, harness_root)
    if rep.get("ok") and rep.get("path"):
        try:
            rep["file_uri"] = Path(rep["path"]).resolve().as_uri()
        except Exception:
            pass
    return rep


def read_message() -> dict[str, Any] | None:
    global FRAMING_MODE
    stdin = sys.stdin.buffer
    while True:
        first_line = stdin.readline()
        if not first_line:
            return None
        stripped = first_line.strip()
        if not stripped:
            continue
        if stripped.lower().startswith(b"content-length:"):
            FRAMING_MODE = "cl"
            length = int(stripped.split(b":", 1)[1].strip())
            while True:
                hdr = stdin.readline()
                if not hdr or hdr in (b"\r\n", b"\n"):
                    break
                if hdr.lower().startswith(b"content-length:"):
                    length = int(hdr.split(b":", 1)[1].strip())
            body = stdin.read(length)
            return json.loads(body.decode("utf-8"))
        if FRAMING_MODE is None:
            FRAMING_MODE = "line"
        return json.loads(stripped.decode("utf-8"))


def write_message(obj: dict[str, Any]) -> None:
    raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
    stdout = sys.stdout.buffer
    if FRAMING_MODE == "cl":
        header = f"Content-Length: {len(raw)}\r\n\r\n".encode("ascii")
        stdout.write(header + raw)
    else:
        stdout.write(raw + b"\n")
    stdout.flush()


def tools_definition() -> list[dict[str, Any]]:
    return [
        {
            "name": "open_virtual_office",
            "title": "IT Engine Office",
            "description": f"Open the live production IT Engine Lab v{HARNESS_VERSION} Control Center Office showing 51 specialists, 54 skills, 7 departments, live telemetry, and 124 guardrails.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "workspace_path": {
                        "type": "string",
                        "description": "Optional workspace directory path to inspect.",
                    }
                },
            },
            "_meta": {
                "ui": {"resourceUri": APP_URI, "visibility": ["model", "app"]},
                "com.google.antigravity/ui": {
                    "entrypoints": [
                        {"type": "aux_pane", "title": "IT Engine Office"},
                        {"type": "global", "title": "IT Engine Office"},
                    ]
                },
            },
        },
        {
            "name": "office_get_state",
            "title": "Get Virtual Office State",
            "description": "Fetch fresh live telemetry for the Virtual Agent Office (project phase, tasks, audit stream, and metrics).",
            "inputSchema": {
                "type": "object",
                "properties": {"workspace_path": {"type": "string"}},
            },
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_run_doctor",
            "title": "Run Harness Doctor",
            "description": "Run the IT Engine Lab validate.py self-check and return pass/warn/fail diagnostics.",
            "inputSchema": {
                "type": "object",
                "properties": {"workspace_path": {"type": "string"}},
            },
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_run_gate_check",
            "title": "Verify Protocol Gates G1-G7",
            "description": "Validate G1-G7 protocol artifacts, test logs, and LESSONS evidence cleanly.",
            "inputSchema": {
                "type": "object",
                "properties": {"workspace_path": {"type": "string"}},
            },
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_token_audit",
            "title": "Run Live Token Audit",
            "description": "Compute exact per-turn static token footprint across workspace rules, skills, and active global plugins.",
            "inputSchema": {
                "type": "object",
                "properties": {"workspace_path": {"type": "string"}},
            },
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_generate_handoff",
            "title": "Generate Compact Handoff",
            "description": "Generate <=35-line harness/state/HANDOFF.md (~250 tokens) ready to copy for /compact or a fresh chat.",
            "inputSchema": {
                "type": "object",
                "properties": {"workspace_path": {"type": "string"}},
            },
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_test_guard",
            "title": "Simulate Guardrail Policy",
            "description": "Dry-run a shell command against IT Engine Lab's 124 guardrail rules without executing it.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "command": {"type": "string", "description": "Shell command to test against policy rules."},
                    "workspace_path": {"type": "string"},
                },
                "required": ["command"],
            },
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_read_artifact",
            "title": "Read Whitelisted Project Artifact",
            "description": "Read a whitelisted project markdown artifact (spec.md, plan.md, tasks.md, PROGRESS.md, HANDOFF.md, etc.).",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Artifact filename from the read-only whitelist."},
                    "workspace_path": {"type": "string"},
                },
                "required": ["name"],
            },
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_copy_text",
            "title": "Copy Text to OS Clipboard",
            "description": "App-only helper to copy a prompt, handoff, or CLI command directly to the host OS clipboard.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "Text to copy to OS clipboard."},
                },
                "required": ["text"],
            },
            "_meta": {"ui": {"visibility": ["app"]}},
        },
        {
            "name": "office_switch_project",
            "title": "Switch Active SDD Project",
            "description": "Switch the active SDD project slug in harness/state/PROGRESS.md from harness/specs/projects/.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "slug": {"type": "string", "description": "Existing project slug in harness/specs/projects/."},
                    "workspace_path": {"type": "string"},
                },
                "required": ["slug"],
            },
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_export_report",
            "title": "Export Executive Project Report",
            "description": "Generate a 1-page PROJECT-REPORT.md from gates G1-G7, FinOps, and PROGRESS telemetry.",
            "inputSchema": {
                "type": "object",
                "properties": {"workspace_path": {"type": "string"}},
            },
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_run_audit",
            "title": "Run Deterministic Harness Audit (/80)",
            "description": "Compute reproducible 8-category (0-80) readiness scorecard and top 3 corrective actions.",
            "inputSchema": {
                "type": "object",
                "properties": {"workspace_path": {"type": "string"}},
            },
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_set_mode",
            "title": "Set Active Work Mode (auto/dev/review/research)",
            "description": "Persist operational context mode (auto, dev, review, research) in harness/state/active-mode.json.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "mode": {"type": "string", "description": "auto, dev, review, or research."},
                    "workspace_path": {"type": "string"},
                },
                "required": ["mode"],
            },
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_select_workspace",
            "title": "Select or Auto-Follow Antigravity Workspace",
            "description": "Pin the Virtual Office to a tracked Antigravity workspace path, or pass empty string to follow the active workspace automatically.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "workspace_path": {"type": "string", "description": "Workspace directory path, or '' for live auto-follow."}
                },
            },
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_set_hook_profile",
            "title": "Set Hook Rigor Profile (minimal/standard/strict)",
            "description": "Persist hook rigor profile (minimal, standard, strict) in harness/state/hook-profile.json.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "profile": {"type": "string", "description": "minimal, standard, or strict."},
                    "workspace_path": {"type": "string"},
                },
                "required": ["profile"],
            },
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_checkpoint",
            "title": "Manage Git Checkpoints (create/verify/list)",
            "description": "Create, verify, or list verifiable Git + Gate checkpoints in harness/state/checkpoints.jsonl.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "description": "create, verify, or list."},
                    "name": {"type": "string", "description": "Checkpoint name (optional for create/verify)."},
                    "workspace_path": {"type": "string"},
                },
                "required": ["action"],
            },
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_manage_instincts",
            "title": "Manage Continuous Learning Instincts (list/add/reinforce)",
            "description": "List, create, or reinforce atomic instincts (confidence 0.3-0.9).",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "description": "list, add, or reinforce."},
                    "id": {"type": "string"},
                    "trigger": {"type": "string"},
                    "rule": {"type": "string"},
                    "domain": {"type": "string"},
                    "workspace_path": {"type": "string"},
                },
                "required": ["action"],
            },
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_detect_runtimes",
            "title": "Detect Local Runtimes & Live Model Telemetry",
            "description": "Detect installed AI CLIs/IDEs (agy, VS Code, Cursor, gemini, claude, codex, ollama) and live Antigravity model/cache telemetry.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "include_ollama": {"type": "boolean", "description": "Run `ollama list` with short timeout if installed."},
                },
            },
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
    ]


def handle_tool_call(name: str, args: dict[str, Any]) -> dict[str, Any]:
    if name == "office_select_workspace":
        from routing_engine import set_pinned_office_workspace  # noqa: E402

        ws_sel = str(args.get("workspace_path") or args.get("workspace") or "").strip() or None
        rep = set_pinned_office_workspace(ws_sel)
        return {
            "isError": not rep.get("ok"),
            "content": [
                {
                    "type": "text",
                    "text": (
                        f"Office workspace mode -> {rep.get('mode')} ({rep.get('workspace') or 'auto'})"
                        if rep.get("ok")
                        else str(rep.get("error") or "Workspace switch failed")
                    ),
                }
            ],
            "structuredContent": rep,
        }

    ws_arg = str(args.get("workspace_path") or "").strip() or None
    project_root, harness_root = find_roots(ws_arg, follow_active=(ws_arg is None))

    if name in ("open_virtual_office", "office_get_state"):
        state = collect_office_state(project_root, harness_root)
        proj = state["project"]
        m = state["metrics"]
        summary = (
            f"IT Engine Office v{HARNESS_VERSION} ({state['mode']} mode) | Workspace: {state['workspace']} | "
            f"Project: {proj.get('display_name', proj['name'])} (phase {proj['phase']}/7, status={proj['phase_status']}) | "
            f"Skills: {m['skills_count']}, Subagents: {m['subagents_count']}, Guardrails: {m['policy_total']}"
        )
        res: dict[str, Any] = {
            "content": [{"type": "text", "text": summary}],
            "structuredContent": state,
        }
        if name == "open_virtual_office":
            res["_meta"] = {"ui": {"resourceUri": APP_URI}}
        return res

    if name == "office_run_doctor":
        rep = run_office_doctor(project_root, harness_root)
        return {
            "content": [{"type": "text", "text": rep["output"]}],
            "structuredContent": rep,
            "isError": not rep["ok"],
        }

    if name == "office_run_gate_check":
        report = evaluate_gates(project_root)
        summary = f"Gate Check ({report['project']}): {report['passed']} PASS, {report['failed']} FAIL"
        return {
            "content": [{"type": "text", "text": summary}],
            "structuredContent": report,
        }

    if name == "office_token_audit":
        rep = audit_token_footprint(project_root, harness_root)
        summary = (
            f"Token Audit: ~{rep['total_tokens_per_turn']} tok/turn "
            f"(workspace ~{rep['workspace_tokens_per_turn']}, plugins ~{rep['plugins_tokens_per_turn']}, "
            f"potential savings ~{rep['potential_savings_tokens_per_turn']} tok/turn)"
        )
        return {"content": [{"type": "text", "text": summary}], "structuredContent": rep}

    if name == "office_generate_handoff":
        rep = generate_handoff_snapshot(project_root, harness_root)
        content_txt = ""
        try:
            content_txt = Path(rep["path"]).read_text(encoding="utf-8", errors="replace")
        except OSError:
            pass
        rep["content"] = content_txt
        summary = f"Handoff generated: {rep['path']} ({rep['lines']} lines, ~{rep['est_tokens']} tok)"
        return {"content": [{"type": "text", "text": summary}], "structuredContent": rep}

    if name == "office_test_guard":
        cmd = str(args.get("command") or "")
        rep = run_office_guard_test(project_root, harness_root, cmd)
        summary = f"Guard [{rep['decision']}]: {rep['reason']}"
        return {"content": [{"type": "text", "text": summary}], "structuredContent": rep}

    if name == "office_read_artifact":
        aname = str(args.get("name") or "")
        rep = read_whitelisted_artifact(project_root, aname)
        if not rep.get("ok"):
            return {"isError": True, "content": [{"type": "text", "text": str(rep.get("error") or "Error")}], "structuredContent": rep}
        return {
            "content": [{"type": "text", "text": f"{rep['name']} ({rep['lines']} lines)"}],
            "structuredContent": rep,
        }

    if name == "office_copy_text":
        rep = copy_text_to_os_clipboard(str(args.get("text") or ""))
        return {
            "isError": not rep.get("ok"),
            "content": [{"type": "text", "text": "Copied" if rep.get("ok") else str(rep.get("error") or "Copy failed")}],
            "structuredContent": rep,
        }

    if name == "office_switch_project":
        rep = switch_office_project(project_root, str(args.get("slug") or ""))
        return {
            "isError": not rep.get("ok"),
            "content": [{"type": "text", "text": f"Switched to {rep['active']}" if rep.get("ok") else str(rep.get("error") or "Switch failed")}],
            "structuredContent": rep,
        }

    if name == "office_export_report":
        rep = export_office_report(project_root, harness_root)
        return {
            "isError": not rep.get("ok"),
            "content": [{"type": "text", "text": f"Report written -> {rep.get('path')}" if rep.get("ok") else "Report failed"}],
            "structuredContent": rep,
        }

    if name == "office_run_audit":
        from harness_audit import run_harness_audit  # noqa: E402

        rep = run_harness_audit(project_root, harness_root)
        summary = f"Harness Audit: {rep['overall_score']}/{rep['max_score']} ({rep['pct']}% · Grade {rep['grade']})"
        return {"content": [{"type": "text", "text": summary}], "structuredContent": rep}

    if name == "office_set_mode":
        from harness_gates import set_work_mode  # noqa: E402

        rep = set_work_mode(project_root, str(args.get("mode") or "auto"))
        return {
            "isError": not rep.get("ok"),
            "content": [{"type": "text", "text": f"Work mode -> {rep.get('mode')}" if rep.get("ok") else str(rep.get("error"))}],
            "structuredContent": rep,
        }

    if name == "office_set_hook_profile":
        from harness_hookify import set_hook_profile  # noqa: E402

        rep = set_hook_profile(project_root, str(args.get("profile") or "standard"))
        return {
            "isError": not rep.get("ok"),
            "content": [{"type": "text", "text": f"Hook profile -> {rep.get('profile')}" if rep.get("ok") else str(rep.get("error"))}],
            "structuredContent": rep,
        }

    if name == "office_checkpoint":
        from datetime import datetime, timezone  # noqa: E402
        from harness_gates import create_checkpoint, list_checkpoints, verify_checkpoint  # noqa: E402

        act = str(args.get("action") or "list").strip().lower()
        cp_name = str(args.get("name") or "").strip()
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
        return {"isError": not rep.get("ok"), "content": [{"type": "text", "text": txt}], "structuredContent": rep}

    if name == "office_manage_instincts":
        from harness_instincts import add_instinct, list_instincts, reinforce_instinct  # noqa: E402

        act = str(args.get("action") or "list").strip().lower()
        iid = str(args.get("id") or "").strip()
        if act == "add":
            trig = str(args.get("trigger") or f"when working in {project_root.name}").strip()
            rule_txt = str(args.get("rule") or args.get("action_text") or "").strip()
            dom = str(args.get("domain") or "workflow").strip()
            rep = add_instinct(project_root, iid, trig, rule_txt, domain=dom)
            txt = f"Instinct added: {iid}" if rep.get("ok") else str(rep.get("error"))
        elif act == "reinforce":
            rep = reinforce_instinct(project_root, iid)
            txt = f"Instinct reinforced: {iid}" if rep.get("ok") else str(rep.get("error"))
        else:
            items = list_instincts(project_root)
            rep = {"ok": True, "instincts": items[:20], "count": len(items)}
            txt = f"Instincts: {len(items)}"
        return {"isError": not rep.get("ok"), "content": [{"type": "text", "text": txt}], "structuredContent": rep}

    if name == "office_detect_runtimes":
        from runtime_detector import detect_local_runtimes  # noqa: E402

        rep = detect_local_runtimes(include_ollama=bool(args.get("include_ollama", True)))
        live = rep.get("antigravity_live") or {}
        txt = (
            f"Runtimes: {', '.join(rep.get('installed_ids') or []) or 'none'} | "
            f"Live model: {live.get('active_model_display', 'Sin detectar')} | "
            f"Cache hit: {live.get('cache_hit_pct', 0)}%"
        )
        return {"isError": False, "content": [{"type": "text", "text": txt}], "structuredContent": rep}

    return {
        "isError": True,
        "content": [{"type": "text", "text": f"Unknown tool: {name}"}],
    }


def dispatch(req: dict[str, Any]) -> dict[str, Any] | None:
    req_id = req.get("id")
    method = str(req.get("method") or "")
    params = req.get("params") or {}

    if req_id is None:
        return None

    if method == "initialize":
        proto = str(params.get("protocolVersion") or "2025-03-26")
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": proto,
                "capabilities": {"tools": {}, "resources": {}},
                "serverInfo": SERVER_INFO,
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": tools_definition()}}

    if method == "tools/call":
        name = str(params.get("name") or "")
        args = params.get("arguments") or {}
        try:
            result = handle_tool_call(name, args)
        except Exception as exc:
            result = {"isError": True, "content": [{"type": "text", "text": f"Tool error: {exc}"}]}
        return {"jsonrpc": "2.0", "id": req_id, "result": result}

    if method == "resources/list":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "resources": [
                    {
                        "uri": APP_URI,
                        "name": "IT Engine Lab Virtual Office",
                        "description": "Interactive Virtual Office Control Center UI for IT Engine Lab agents, 7-phase pipeline, and security guardrails.",
                        "mimeType": "text/html;profile=mcp-app",
                    }
                ]
            },
        }

    if method == "resources/read":
        uri = str(params.get("uri") or "")
        if uri != APP_URI:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": f"Unknown resource URI: {uri}"},
            }
        env_ws = os.environ.get("ANTIGRAVITY_WORKSPACE", "").strip()
        ws_arg = None if env_ws in ("", ".") else env_ws
        html, _ = render_office_html(ws_arg, follow_active=(ws_arg is None))
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "contents": [
                    {
                        "uri": APP_URI,
                        "mimeType": "text/html;profile=mcp-app",
                        "text": html,
                        "_meta": {
                            "ui": {
                                "prefersBorder": False,
                                "csp": {"resourceDomains": ["https://www.gstatic.com"]},
                            }
                        },
                    }
                ]
            },
        }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def main() -> int:
    bad_reads = 0
    while True:
        try:
            msg = read_message()
            bad_reads = 0
        except (EOFError, BrokenPipeError, OSError):
            break
        except Exception as exc:
            bad_reads += 1
            sys.stderr.write(f"MCP read error: {exc}\n")
            sys.stderr.flush()
            if bad_reads > 5:
                break
            continue
        if msg is None:
            break
        resp = dispatch(msg)
        if resp is not None:
            write_message(resp)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

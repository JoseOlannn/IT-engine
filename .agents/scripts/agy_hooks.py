#!/usr/bin/env python3
"""IT Engine Lab — Antigravity lifecycle hook engine (cross-platform Python 3 stdlib).

Handles:
  - session-start    (SessionStart)
  - pre-invocation   (PreInvocation)
  - guard-command    (PreToolUse: run_command)
  - protect-files    (PreToolUse: file read/write/edit tools)
  - post-edit        (PostToolUse: file write/edit tools)
  - audit-and-verify (PostToolUse: run_command, invoke_subagent)
  - stop-gate        (Stop)
  - exec-test        (Wrapper subcommand for filtered test output)
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from routing_engine import (  # noqa: E402
    ARGON_AGENTS,
    CARBON_AGENTS,
    HYDROGEN_AGENTS,
    TIER_RANK,
    classify_task_effort,
    effort_for_tier,
    plugin_data_write_dirs,
)
try:
    from harness_secrets import ALL_SECRET_PATTERNS as SECRET_PROMPT_PATTERNS, detect_secrets_in_text  # noqa: E402
except Exception:
    SECRET_PROMPT_PATTERNS = []  # type: ignore[assignment]
    detect_secrets_in_text = None  # type: ignore[assignment]

try:
    from harness_hookify import evaluate_hookify, get_hook_profile, is_hook_enabled  # noqa: E402
except Exception:
    def get_hook_profile(_root: Path | None = None) -> str:
        return "standard"

    def is_hook_enabled(_hid: str, _root: Path | None = None, _min: str = "standard") -> bool:
        return True

    def evaluate_hookify(_root: Path, _ev: str, _txt: str) -> list[dict[str, str]]:
        return []

try:
    from harness_instincts import top_instincts_snippet  # noqa: E402
except Exception:
    def top_instincts_snippet(*_a: Any, **_kw: Any) -> str:
        return ""

try:
    from harness_gates import WORK_MODE_DIRECTIVES, get_work_mode  # noqa: E402
except Exception:
    WORK_MODE_DIRECTIVES = {}

    def get_work_mode(_root: Path) -> str:
        return "auto"


_POLICY_CACHE: dict[tuple[str, int, int], list[tuple[str, re.Pattern[str], str]]] = {}


def load_compiled_policy(restrictions_file: Path) -> list[tuple[str, re.Pattern[str], str]]:
    """Load and cache compiled regex rules from critical-actions.txt keyed by (path, mtime_ns, size)."""
    if not restrictions_file.is_file():
        return []
    try:
        st = restrictions_file.stat()
        key = (str(restrictions_file.resolve()), st.st_mtime_ns, st.st_size)
    except OSError:
        return []
    cached = _POLICY_CACHE.get(key)
    if cached is not None:
        return cached
    rules: list[tuple[str, re.Pattern[str], str]] = []
    try:
        for raw_line in restrictions_file.read_text(encoding="utf-8", errors="replace").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or " ::: " not in line:
                continue
            parts = line.split(" ::: ", 2)
            if len(parts) != 3:
                continue
            decision, pattern, reason = parts[0].strip().lower(), parts[1], parts[2].strip()
            if not pattern:
                continue
            try:
                rules.append((decision, re.compile(pattern, re.IGNORECASE), reason))
            except re.error:
                continue
    except Exception:
        return []
    if len(_POLICY_CACHE) > 16:
        _POLICY_CACHE.clear()
    _POLICY_CACHE[key] = rules
    return rules


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def write_atomic_json(path: Path, data: dict[str, Any]) -> None:
    tmp: Path | None = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.parent / f".{path.name}.tmp.{os.getpid()}.{time.time_ns()}"
        tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        for attempt in range(4):
            try:
                os.replace(tmp, path)
                break
            except PermissionError:
                if attempt == 3:
                    raise
                time.sleep(0.012)
    except Exception:
        pass
    finally:
        if tmp is not None and tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass


def ask_decision() -> str:
    return "force_ask" if os.environ.get("IT_ENGINE_LAB_FORCE_ASK", "1") == "1" else "ask"


def neutral_output(event: str) -> dict[str, Any]:
    if event in ("guard-command", "protect-files", "stop-gate", "track-activity"):
        return {"decision": "allow"}
    return {}


GEMINI_HOOK_EVENTS = {
    "BeforeTool",
    "AfterTool",
    "BeforeAgent",
    "AfterAgent",
    "BeforeToolSelection",
    "SessionStart",
}
GEMINI_TOOL_NAMES = {"run_shell_command", "read_file", "write_file", "replace", "glob", "grep", "list_directory"}
CLAUDE_TOOL_NAMES = {"bash", "read", "write", "edit", "multiedit", "notebookedit", "grep", "glob"}


def extract_tool_info(payload: dict[str, Any]) -> tuple[str, dict[str, Any], str]:
    """Normalize tool name, args, and runtime across Antigravity, Gemini CLI, and Claude Code."""
    tool_call = payload.get("toolCall")
    if isinstance(tool_call, dict):
        name = str(tool_call.get("name") or "")
        args = tool_call.get("args") or {}
        return name.lower(), (args if isinstance(args, dict) else {}), "antigravity"

    if "tool_name" in payload:
        raw_name = str(payload.get("tool_name") or "")
        low = raw_name.lower()
        args = payload.get("tool_input") or {}
        if not isinstance(args, dict):
            args = {}
        hook_ev = str(payload.get("hook_event_name") or "")
        if hook_ev in GEMINI_HOOK_EVENTS or low in GEMINI_TOOL_NAMES:
            return low, args, "gemini-cli"
        if low in CLAUDE_TOOL_NAMES or hook_ev in ("PreToolUse", "PostToolUse"):
            return low, args, "claude-code"
        return low, args, "generic"

    return "", {}, "antigravity"


def format_pretool_decision(
    decision: str,
    reason: str = "",
    runtime: str = "antigravity",
    overwrite_cmd: str | None = None,
) -> dict[str, Any]:
    """Emit runtime-appropriate PreToolUse / BeforeTool JSON output."""
    if runtime == "antigravity":
        if overwrite_cmd is not None:
            return {"decision": "allow", "overwrite": {"CommandLine": overwrite_cmd}}
        out: dict[str, Any] = {"decision": decision}
        if reason:
            out["reason"] = reason
        return out

    mapped = "ask" if decision == "force_ask" else decision
    if runtime == "claude-code":
        res: dict[str, Any] = {"decision": mapped}
        if reason:
            res["reason"] = reason
        res["hookSpecificOutput"] = {
            "hookEventName": "PreToolUse",
            "permissionDecision": mapped,
            "permissionDecisionReason": reason,
        }
        return res

    # gemini-cli / generic BeforeTool contract: {"decision": "allow|deny|ask", "reason": "..."}
    out = {"decision": mapped}
    if reason:
        out["reason"] = reason
    return out


def emit(obj: dict[str, Any]) -> None:
    # Always write pure UTF-8 bytes with ASCII escapes so Windows cp1252 consoles never emit invalid UTF-8 (e.g. 0x97)
    raw = (json.dumps(obj, ensure_ascii=True) + "\n").encode("utf-8")
    try:
        sys.stdout.buffer.write(raw)
        sys.stdout.buffer.flush()
    except Exception:
        sys.stdout.write(json.dumps(obj, ensure_ascii=True) + "\n")
        sys.stdout.flush()


def read_stdin_json() -> tuple[dict[str, Any] | None, str | None]:
    try:
        raw = sys.stdin.buffer.read().decode("utf-8", errors="replace")
    except Exception:
        raw = sys.stdin.read()
    if not raw.strip():
        return {}, None
    try:
        data = json.loads(raw)
        if not isinstance(data, dict):
            return None, "Hook input JSON is not an object"
        return data, None
    except Exception as exc:
        return None, f"Malformed hook JSON input: {exc}"


def find_workspace_harness(project_root: Path) -> bool:
    cur = project_root
    while True:
        if (cur / ".agents" / "scripts" / "agy_hooks.py").is_file() and (
            cur / ".agents" / "hooks.json"
        ).is_file():
            return True
        if (cur / ".git").exists() or cur.parent == cur:
            break
        cur = cur.parent
    return False


class Context:
    def __init__(self, event: str, payload: dict[str, Any]) -> None:
        self.event = event
        self.payload = payload

        plugin_root_env = os.environ.get("PLUGIN_ROOT", "").strip()
        if plugin_root_env or (SCRIPT_DIR.parent / "plugin.json").is_file():
            self.mode = "plugin"
            self.harness_root = Path(plugin_root_env or str(SCRIPT_DIR.parent)).resolve()
        else:
            self.harness_root = (
                SCRIPT_DIR.parent.parent.resolve()
                if SCRIPT_DIR.parent.name == ".agents"
                else SCRIPT_DIR.parent.resolve()
            )
            self.mode = "workspace"

        ws_paths = payload.get("workspacePaths") or []
        raw_cwd = payload.get("cwd") or (ws_paths[0] if ws_paths else None) or os.getcwd()
        try:
            self.project_root = Path(raw_cwd).resolve()
        except Exception:
            self.project_root = Path.cwd().resolve()

        install_mode_file = self.project_root / "harness" / ".install-mode"
        if self.mode == "workspace" and install_mode_file.is_file():
            try:
                val = install_mode_file.read_text(encoding="utf-8").splitlines()[0].strip()
                if val:
                    self.mode = val
            except Exception:
                pass

        if (self.project_root / "harness").is_dir() or self.mode != "plugin":
            self.state_dir = self.project_root / "harness" / "state"
        else:
            base_data = plugin_data_write_dirs()[0]
            proj_str = str(self.project_root)
            sanitized = re.sub(r"[^A-Za-z0-9_-]+", "_", proj_str).strip("_") or "project"
            digest = hashlib.sha256(proj_str.encode("utf-8", errors="replace")).hexdigest()[:8]
            self.state_dir = base_data / "state" / f"{sanitized[:48]}_{digest}"

        self.progress_file = self.state_dir / "PROGRESS.md"
        self.unverified_file = self.state_dir / ".unverified"
        self.pending_lint_file = self.state_dir / ".pending-lint-errors"
        self.audit_file = self.state_dir / "audit.jsonl"
        self.live_activity_file = self.state_dir / "live-activity.json"
        self.snapshot_file = self.state_dir / "compact-snapshot.md"
        self.test_log_file = self.state_dir / "last-test-output.log"
        self.lessons_file = self.project_root / "harness" / "feedback" / "LESSONS.md"

        proj_restrict = self.project_root / "harness" / "restrictions" / "critical-actions.txt"
        self.restrictions_file = (
            proj_restrict
            if proj_restrict.is_file()
            else self.harness_root / "harness" / "restrictions" / "critical-actions.txt"
        )

    def ensure_state_dir(self) -> None:
        self.state_dir.mkdir(parents=True, exist_ok=True)

    def audit_enabled(self) -> bool:
        return os.environ.get("IT_ENGINE_LAB_AUDIT", os.environ.get("IT_HARNESS_AUDIT", "1")) == "1"

    def write_audit(self, record: dict[str, Any]) -> None:
        if not self.audit_enabled():
            return
        try:
            self.ensure_state_dir()
            with self.audit_file.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=True) + "\n")
            if self.audit_file.stat().st_size > 131072:
                lines = self.audit_file.read_text(encoding="utf-8", errors="replace").splitlines()
                if len(lines) > 550:
                    tmp = self.audit_file.with_name(f".audit.tmp.{os.getpid()}")
                    try:
                        tmp.write_text("\n".join(lines[-500:]) + "\n", encoding="utf-8")
                        for attempt in range(3):
                            try:
                                os.replace(tmp, self.audit_file)
                                break
                            except PermissionError:
                                if attempt == 2:
                                    raise
                                time.sleep(0.01)
                    finally:
                        if tmp.exists():
                            try:
                                tmp.unlink()
                            except OSError:
                                pass
        except Exception:
            pass

    def is_duplicate_recent_route(self, tier: str, summary: str, window_secs: int = 30) -> bool:
        if not self.audit_file.is_file():
            return False
        norm_summary = str(summary or "")[:85]
        try:
            lines = self.audit_file.read_text(encoding="utf-8", errors="replace").splitlines()[-30:]
            now_dt = datetime.now(timezone.utc)
            for raw in reversed(lines):
                raw = raw.strip()
                if not raw:
                    continue
                try:
                    ev = json.loads(raw)
                except Exception:
                    continue
                if ev.get("event") != "route":
                    continue
                if str(ev.get("tier") or "") != tier or str(ev.get("summary") or "")[:85] != norm_summary:
                    return False
                ts_str = str(ev.get("ts") or "")
                if not ts_str:
                    return False
                try:
                    dt_ev = datetime.strptime(ts_str, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
                except ValueError:
                    return False
                return abs((now_dt - dt_ev).total_seconds()) <= window_secs
        except Exception:
            return False
        return False

    def parse_progress(self) -> dict[str, str]:
        if not self.progress_file.is_file():
            return {}
        try:
            lines = self.progress_file.read_text(encoding="utf-8", errors="replace").splitlines()
        except Exception:
            return {}
        if not lines or lines[0].strip() != "---":
            return {}
        fields: dict[str, str] = {}
        for line in lines[1:]:
            if line.strip() == "---":
                break
            if ":" in line:
                k, v = line.split(":", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k:
                    fields[k] = v
        return fields

    def is_unverified(self) -> bool:
        try:
            return self.unverified_file.is_file() and self.unverified_file.stat().st_size > 0
        except Exception:
            return False

    def clear_unverified(self) -> None:
        try:
            if self.unverified_file.exists():
                self.unverified_file.write_text("", encoding="utf-8")
                self.unverified_file.unlink(missing_ok=True)
        except Exception:
            pass

    def write_snapshot(self, force_git: bool = False) -> None:
        try:
            self.ensure_state_dir()
            fields = self.parse_progress()
            project = fields.get("project", "none")
            phase = fields.get("phase", "0")
            status = fields.get("phase_status", "idle")
            nxt = fields.get("next", "")
            snap_lines = [
                f"snapshot: {utc_now()}",
                f"project: {project} | phase: {phase} | status: {status}",
            ]
            if nxt:
                snap_lines.append(f"next: {nxt}")
            snap_lines.append(f"unverified_edits: {'yes' if self.is_unverified() else 'no'}")

            run_git = force_git or (not self.snapshot_file.is_file())
            if not run_git and self.snapshot_file.is_file():
                try:
                    run_git = (time.time() - self.snapshot_file.stat().st_mtime) >= 30.0
                except Exception:
                    run_git = False

            if run_git and shutil.which("git") and (self.project_root / ".git").exists():
                try:
                    br = subprocess.run(
                        ["git", "-C", str(self.project_root), "rev-parse", "--abbrev-ref", "HEAD"],
                        capture_output=True,
                        text=True,
                        timeout=2,
                    )
                    if br.returncode == 0 and br.stdout.strip():
                        snap_lines.append(f"git branch: {br.stdout.strip()}")
                    st = subprocess.run(
                        ["git", "-C", str(self.project_root), "status", "--short"],
                        capture_output=True,
                        text=True,
                        timeout=2,
                    )
                    if st.returncode == 0 and st.stdout.strip():
                        snap_lines.append("modified files:")
                        for line in st.stdout.splitlines()[:15]:
                            snap_lines.append(f"  {line}")
                except Exception:
                    pass
            elif self.snapshot_file.is_file():
                try:
                    for old_ln in self.snapshot_file.read_text(encoding="utf-8", errors="replace").splitlines():
                        if old_ln.startswith(("git branch:", "modified files:", "  ")):
                            snap_lines.append(old_ln)
                except Exception:
                    pass

            if self.test_log_file.is_file():
                try:
                    non_empty = [
                        ln.strip()
                        for ln in self.test_log_file.read_text(encoding="utf-8", errors="replace").splitlines()
                        if ln.strip()
                    ]
                    tail_line = non_empty[-1][:120] if non_empty else "(empty)"
                    snap_lines.append(f"last test log: {self.test_log_file} ({tail_line})")
                except Exception:
                    pass

            self.snapshot_file.write_text("\n".join(snap_lines) + "\n", encoding="utf-8")
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Secret detection (Constitution Art. IV — delegated to harness_secrets.py)
# ---------------------------------------------------------------------------

def detect_prompt_secrets(text: str) -> list[str]:
    if not text:
        return []
    if detect_secrets_in_text is not None:
        return detect_secrets_in_text(text, strict_only=False)
    one_line = text.replace("\n", " ").replace("\r", " ")
    found: list[str] = []
    for label, rx in SECRET_PROMPT_PATTERNS:
        if rx.search(one_line) and label not in found:
            found.append(label)
    return found


def write_active_workspace_pointer(ctx: Context) -> None:
    if os.environ.get("IT_ENGINE_LAB_ACTIVE_POINTER", "1") != "1":
        return
    if not ctx.audit_enabled():
        return
    # Avoid pointing global active workspace at ephemeral temp directories unless explicitly opted in
    has_proj = (
        (ctx.project_root / "harness").is_dir()
        or (ctx.project_root / ".agents").is_dir()
        or (ctx.project_root / ".git").exists()
    )
    if ctx.project_root == ctx.harness_root and not has_proj:
        return
    if not has_proj and not os.environ.get("PLUGIN_DATA", "").strip():
        return
    conv_id = str(ctx.payload.get("conversationId") or ctx.payload.get("session_id") or "")
    now = utc_now()
    pointer_payload = {
        "workspace": str(ctx.project_root),
        "updated_at": now,
        "session": conv_id,
    }
    ws_str = str(ctx.project_root)
    ws_entry = {"workspace": ws_str, "name": ctx.project_root.name or ws_str, "updated_at": now}
    for base_data in plugin_data_write_dirs():
        write_atomic_json(base_data / "active-workspace.json", pointer_payload)
        rec_file = base_data / "recent-workspaces.json"
        existing_rows: list[dict[str, str]] = []
        if rec_file.is_file():
            try:
                loaded = json.loads(rec_file.read_text(encoding="utf-8", errors="replace"))
                if isinstance(loaded, list):
                    norm_cur = os.path.normcase(ws_str)
                    for row in loaded:
                        if isinstance(row, dict) and row.get("workspace"):
                            if os.path.normcase(str(row["workspace"])) != norm_cur:
                                existing_rows.append(
                                    {
                                        "workspace": str(row["workspace"]),
                                        "name": str(row.get("name") or Path(str(row["workspace"])).name),
                                        "updated_at": str(row.get("updated_at") or ""),
                                    }
                                )
            except Exception:
                existing_rows = []
        write_atomic_json(rec_file, [ws_entry, *existing_rows[:9]])
    write_atomic_json(ctx.state_dir / "workspace.json", ws_entry)


def resolve_model_info(slot: str | None, agent_id: str = "") -> tuple[str, str, str]:
    s = (slot or "").strip().lower()
    if s in ("t3", "boost", "pro_boost", "very_high"):
        return "pro", "T3", "Gemini 4 Carbon (+ /boost)"
    if s == "flash_lite":
        return "flash_lite", "T0", "Gemini 4 Hydrogen"
    if s == "flash":
        if agent_id in ARGON_AGENTS:
            return "flash", "T1_fast", "Gemini Helium"
        return "flash", "T1", "Gemini 4 Neon"
    if s == "pro":
        if agent_id == "role-incident-commander":
            return "pro", "T3", "Gemini 4 Carbon (+ /boost)"
        return "pro", "T2", "Gemini 4 Carbon"
    if s in ("inherit", "session", ""):
        if agent_id in HYDROGEN_AGENTS:
            return "inherit", "T0", "Orquestador (Sesión)"
        if agent_id in ARGON_AGENTS:
            return "inherit", "T1_fast", "Orquestador (Sesión)"
        if agent_id == "role-incident-commander":
            return "inherit", "T3", "Orquestador (Sesión)"
        if agent_id in CARBON_AGENTS or not agent_id:
            return "inherit", "T2", "Orquestador (Sesión)"
        return "inherit", "T1", "Orquestador (Sesión)"
    return s, "T1", s


def update_live_activity(ctx: Context, **patch: Any) -> None:
    if not ctx.audit_enabled():
        return
    try:
        ctx.ensure_state_dir()
        existing: dict[str, Any] = {}
        if ctx.live_activity_file.is_file():
            try:
                loaded = json.loads(ctx.live_activity_file.read_text(encoding="utf-8", errors="replace"))
                if isinstance(loaded, dict):
                    existing = loaded
            except Exception:
                existing = {}
        now = utc_now()
        merged: dict[str, Any] = {
            "status": existing.get("status", "idle"),
            "active_agent": existing.get("active_agent", "orquestador"),
            "caller": existing.get("caller", ""),
            "callee": existing.get("callee", ""),
            "active_tool": existing.get("active_tool", ""),
            "active_target": existing.get("active_target", ""),
            "active_summary": existing.get("active_summary", ""),
            "model_slot": existing.get("model_slot", "inherit"),
            "model_name": existing.get("model_name", "Gemini 4 Carbon"),
            "tier": existing.get("tier", "T2"),
            "effort": existing.get("effort", "high"),
            "effort_es": existing.get("effort_es", "Alto"),
            "prompt_tier": existing.get("prompt_tier", ""),
            "prompt_slot": existing.get("prompt_slot", ""),
            "prompt_model": existing.get("prompt_model", ""),
            "prompt_effort": existing.get("prompt_effort", ""),
            "prompt_effort_es": existing.get("prompt_effort_es", ""),
            "current_focus": existing.get("current_focus", ""),
            "steps": existing.get("steps", []),
            "last_agent": existing.get("last_agent", ""),
            "last_summary": existing.get("last_summary", ""),
            "last_tool": existing.get("last_tool", ""),
            "last_model": existing.get("last_model", ""),
            "last_effort_es": existing.get("last_effort_es", ""),
            "completed_at": existing.get("completed_at", ""),
            "started_at": existing.get("started_at") or now,
            "updated_at": now,
        }
        next_status = str(patch.get("status") or merged["status"])
        if existing.get("status") == "idle" and next_status in ("running", "thinking"):
            merged["started_at"] = now
        is_prompt_init = patch.get("prompt_tier") not in (None, "")
        is_explicit_slot = patch.get("model_slot") not in (None, "", "inherit")
        active_summary_val = str(patch.get("active_summary") or "")
        is_skill_activation = active_summary_val.startswith(("Activó /", "Consultando /"))
        sticky_tier = str(existing.get("prompt_tier") or "")

        for k, v in patch.items():
            if v is not None:
                merged[k] = v

        sticky_applied = False
        if (
            not is_prompt_init
            and next_status != "idle"
            and sticky_tier
            and not is_explicit_slot
            and not is_skill_activation
        ):
            patch_tier = str(patch.get("tier") or merged["tier"])
            if patch_tier != "T3":
                merged["tier"] = sticky_tier
                eff_pair = effort_for_tier(sticky_tier)
                merged["effort"] = str(existing.get("prompt_effort") or eff_pair[0])
                merged["effort_es"] = str(existing.get("prompt_effort_es") or eff_pair[1])
                if existing.get("prompt_model"):
                    merged["model_name"] = existing["prompt_model"]
                if existing.get("prompt_slot"):
                    merged["model_slot"] = existing["prompt_slot"]
                sticky_applied = True
        if not sticky_applied and patch.get("tier") is not None and patch.get("effort") is None:
            eff_en, eff_es = effort_for_tier(str(merged["tier"]))
            merged["effort"] = eff_en
            if patch.get("effort_es") is None:
                merged["effort_es"] = eff_es
        merged["updated_at"] = now
        write_atomic_json(ctx.live_activity_file, merged)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Event 1: SessionStart
# ---------------------------------------------------------------------------


def handle_session_start(ctx: Context) -> dict[str, Any]:
    write_active_workspace_pointer(ctx)
    lines: list[str] = [f"## IT Engine Lab session context ({ctx.mode} mode)"]
    fields = ctx.parse_progress()
    project = fields.get("project", "")
    slug = fields.get("slug") or project
    if project and project != "none":
        phase = fields.get("phase", "?")
        status = fields.get("phase_status", "unknown")
        nxt = fields.get("next", "")
        lines.append(f"- Active project: {project} (slug: {slug}) — phase {phase}/7, status {status}")
        if nxt:
            lines.append(f"- Next action: {nxt}")
        tasks_path = ctx.project_root / "harness" / "specs" / "projects" / slug / "tasks.md"
        if tasks_path.is_file():
            try:
                open_tasks = [
                    l for l in tasks_path.read_text(encoding="utf-8", errors="replace").splitlines()
                    if l.startswith("- [ ]")
                ][:3]
                if open_tasks:
                    lines.append("- Open tasks (first 3):")
                    lines.extend(f"  {t}" for t in open_tasks)
            except Exception:
                pass
        lines.append(
            f"- Details: harness/state/PROGRESS.md · specs: harness/specs/projects/{slug}/"
        )
    else:
        lines.append('- No active project. Start one with `/protocol start <slug> "<brief>"` or work on a quick task.')

    if ctx.snapshot_file.is_file():
        try:
            snap_lines = ctx.snapshot_file.read_text(encoding="utf-8", errors="replace").splitlines()[:18]
            if snap_lines:
                lines.append("- Latest workspace snapshot:")
                lines.extend(f"  {sl}" for sl in snap_lines)
        except Exception:
            pass

    if ctx.lessons_file.is_file():
        try:
            lessons = [
                l for l in ctx.lessons_file.read_text(encoding="utf-8", errors="replace").splitlines()
                if l.startswith("- ")
            ][-3:]
            if lessons:
                lines.append("- Most recent lessons (harness/feedback/LESSONS.md):")
                lines.extend(f"  {l[:160]}" for l in lessons)
        except Exception:
            pass

    if ctx.is_unverified():
        lines.append("- Edits from a previous turn are still unverified: run the relevant check before finishing.")

    if is_hook_enabled("instincts-inject", ctx.project_root, "standard"):
        inst_snip = top_instincts_snippet(ctx.project_root)
        if inst_snip:
            lines.append(f"- {inst_snip}")

    if ctx.mode == "plugin":
        rules_dir = ctx.project_root / ".agents" / "rules"
        rule_count = len([p for p in rules_dir.glob("*.md")]) if rules_dir.is_dir() else 0
        if rule_count < 11:
            installer = ctx.harness_root / "scripts" / "install_antigravity.py"
            lines.append(
                f"- Path-scoped rules status: {rule_count}/11 installed in project. "
                f'To install language/IaC glob rules here, run: `python "{installer}" --rules-into "{ctx.project_root}"`'
            )

    lines.append(
        "- Reminder: evidence rule (Art. I), one task at a time (Art. VII), confirm critical actions (Art. III, force_ask), update PROGRESS.md."
    )

    steps: list[dict[str, Any]] = [{"systemMessage": {"systemMessage": "\n".join(lines)}}]

    if ctx.mode == "plugin":
        proj_const = ctx.project_root / "CONSTITUTION.md"
        proj_agents = ctx.project_root / "AGENTS.md"
        harness_const = ctx.harness_root / "CONSTITUTION.md"
        if not proj_const.is_file() and not proj_agents.is_file() and harness_const.is_file():
            try:
                const_text = harness_const.read_text(encoding="utf-8", errors="replace").strip()
                if const_text:
                    steps.append({"systemMessage": {"systemMessage": const_text}})
            except Exception:
                pass

    return {"injectSteps": steps}


# ---------------------------------------------------------------------------
# Event 2: PreInvocation
# ---------------------------------------------------------------------------


SKILL_TO_STAFF: dict[str, str] = {
    "protocol": "orquestador",
    "virtual-office": "orquestador",
    "quickstart": "orquestador",
    "parallel-workflows": "orquestador",
    "route": "orquestador",
    "runbook": "doc-writer",
    "retro": "retro",
    "harness-credentials": "credential-checker",
    "harness-doctor": "role-devsecops",
    "git-workflow": "role-devops",
    "deploy-advisor": "role-solutions-architect",
    "stack-advisor": "role-solutions-architect",
    "repo-strategy": "role-software-engineer",
    "sdd-spec": "planner",
    "sdd-plan": "planner",
    "sdd-tasks": "planner",
    "testing-strategy": "tester",
    "architect": "architect",
    "refactorer": "refactorer",
    "release-manager": "release-manager",
    "debugger": "debugger",
    "performance-profiler": "performance-profiler",
    "gtm-strategist": "gtm-strategist",
    "business-analyst": "business-analyst",
}

ROLE_SKILL_RE = re.compile(
    r"(?:^|[\s/\\])(role-[a-z0-9-]+|architect|refactorer|release-manager|debugger|performance-profiler|gtm-strategist|business-analyst|quickstart|protocol|virtual-office|runbook|retro|harness-credentials|harness-doctor|sdd-spec|sdd-plan|sdd-tasks|testing-strategy|parallel-workflows|git-workflow|deploy-advisor|stack-advisor|repo-strategy)\b",
    re.IGNORECASE,
)
UX_HINT_RE = re.compile(r"\b(?:ui[./]ux|ux[./]ui|frontend-design|design-taste)\b", re.IGNORECASE)
SKILL_MD_READ_RE = re.compile(
    r"skills[\\/]([a-z0-9-]+)[\\/]SKILL\.md$",
    re.IGNORECASE,
)


def infer_role_for_path(rel_posix: str) -> str:
    p = rel_posix.lower()
    if any(tok in p for tok in ("android", "kotlin", "swift", "flutter", "react-native", ".kt", ".swift")):
        return "role-mobile"
    if any(tok in p for tok in ("brand-context", "copywriting", "release-notes")):
        return "role-copywriter-brand"
    if any(tok in p for tok in ("gtm", "campaign", "utm")):
        return "role-marketing-pm"
    if any(tok in p for tok in ("seo", "sitemap", "opengraph", "funnel")):
        return "role-growth-seo"
    if any(tok in p for tok in ("gdpr", "privacy", "legal", "compliance", "soc2")):
        return "role-legal-compliance"
    if any(tok in p for tok in ("finops", "cost-report", "billing", "budget")):
        return "role-cloud-finops"
    if any(tok in p for tok in ("opentelemetry", "otel", "prometheus", "grafana", "telemetry", "metrics")):
        return "role-observability"
    if any(tok in p for tok in ("wcag", "a11y", "aria")):
        return "role-accessibility"
    if any(tok in p for tok in ("incident", "postmortem", "sev1", "pagerduty")):
        return "role-incident-commander"
    if any(tok in p for tok in ("owasp", "oauth", "jwt", "authz", "bola", "api-security")):
        return "role-api-security"
    if any(tok in p for tok in ("changelog", "release", "semver")):
        return "release-manager"
    if any(tok in p for tok in ("playwright", "cypress", "e2e")):
        return "role-qa-automation"
    if any(tok in p for tok in ("test_", "/tests/", ".spec.", ".test.")):
        return "tester"
    if p.endswith((".html", ".css", ".scss")) or "assets/office" in p:
        return "role-ux-ui"
    if p.endswith((".tsx", ".jsx", ".vue", ".svelte")):
        return "role-frontend"
    if any(tok in p for tok in ("openapi", "swagger", "graphql", "/api/", "/routes/", "router")):
        return "role-backend-api"
    if any(tok in p for tok in ("n8n", "zapier", "webhook", "cron")):
        return "role-automation"
    if any(tok in p for tok in ("llm", "rag", "prompt", "embedding", "evals")):
        return "role-ai-engineer"
    if any(tok in p for tok in ("dockerfile", ".tf", ".bicep", ".github/workflows", "helm", "k8s")):
        return "role-devops"
    if any(tok in p for tok in ("critical-actions", "security", "iam", "pre_commit")):
        return "role-devsecops"
    if p.endswith(".sql") or "migration" in p:
        return "role-dba"
    if any(tok in p for tok in ("dbt", "airflow", "dagster")):
        return "role-data-engineer"
    if any(tok in p for tok in ("spec.md", "plan.md", "tasks.md")):
        return "planner"
    if p.endswith(".md") or "readme" in p or "/docs/" in p:
        return "doc-writer"
    return "role-developer"


def detect_prompt_role_or_skill(text: str) -> list[str]:
    found: list[str] = []
    for m in ROLE_SKILL_RE.finditer(text or ""):
        raw = m.group(1).lower()
        rid = SKILL_TO_STAFF.get(raw, raw)
        if rid not in found:
            found.append(rid)
    if UX_HINT_RE.search(text or "") and "role-ux-ui" not in found:
        found.append("role-ux-ui")
    return found


def handle_pre_invocation(ctx: Context) -> dict[str, Any]:
    write_active_workspace_pointer(ctx)
    conv_id = re.sub(r"[^A-Za-z0-9_-]", "_", str(ctx.payload.get("conversationId") or "default"))
    cache_file = ctx.state_dir / f".preinv-{conv_id}.json"
    cache: dict[str, str] = {}
    if cache_file.is_file():
        try:
            cache = json.loads(cache_file.read_text(encoding="utf-8"))
        except Exception:
            cache = {}

    chunks: list[str] = []
    cache_dirty = False

    # 1. Secret hygiene on lastUserInput / prompt (Antigravity / Gemini CLI / Claude Code)
    last_input = str(ctx.payload.get("lastUserInput") or ctx.payload.get("prompt") or "")
    fields = ctx.parse_progress()
    try:
        cur_phase_int = int(fields.get("phase") or 0)
    except ValueError:
        cur_phase_int = 0
    kinds: list[str] = []
    if last_input:
        prompt_hash = hashlib.sha256(last_input.encode("utf-8", errors="replace")).hexdigest()
        kinds = detect_prompt_secrets(last_input)
        if kinds:
            if cache.get("lastSecretPromptHash") != prompt_hash:
                chunks.append(
                    f"[it-engine-lab][Constitution Art. IV] The user's message contains what looks like a secret ({', '.join(kinds)}). "
                    "In your reply: do NOT repeat it anywhere — not in code, export/env lines, config, commands or examples; "
                    "write placeholders such as <your-secret-key> or reference a profile/secret manager/env var by name; "
                    "tell the user to rotate it because it was shared in chat; never write it to a file."
                )
                cache["lastSecretPromptHash"] = prompt_hash
                cache_dirty = True
        else:
            matched_roles = detect_prompt_role_or_skill(last_input)
            primary = matched_roles[0] if matched_roles else "orquestador"
            c_tier, c_slot, c_model, c_eff_en, c_eff_es = classify_task_effort(last_input, primary, cur_phase_int)
            summary_txt = re.sub(r"\s+", " ", last_input.strip())[:90]
            real_tel: dict[str, Any] = {}
            try:
                from runtime_detector import read_antigravity_transcript_telemetry  # noqa: E402

                real_tel = read_antigravity_transcript_telemetry(conv_id)
            except Exception:
                real_tel = {}
            real_model_disp = str(real_tel.get("active_model_display") or "") if real_tel.get("available") else ""
            real_cache_pct = float(real_tel.get("cache_hit_pct") or 0.0) if real_tel.get("available") else 0.0
            real_ctx_tok = int(real_tel.get("latest_context_tokens") or 0) if real_tel.get("available") else 0
            if cache.get("lastRouteHash") != prompt_hash:
                rt_summary = summary_txt or "Solicitud en chat"
                if not ctx.is_duplicate_recent_route(c_tier, rt_summary):
                    route_ev: dict[str, Any] = {
                        "ts": utc_now(),
                        "event": "route",
                        "session": conv_id,
                        "type": primary,
                        "tier": c_tier,
                        "model_slot": c_slot,
                        "model_name": c_model,
                        "effort": c_eff_en,
                        "effort_es": c_eff_es,
                        "summary": rt_summary,
                    }
                    if real_model_disp:
                        route_ev["real_model"] = real_model_disp
                        route_ev["cache_hit_pct"] = real_cache_pct
                    ctx.write_audit(route_ev)
                cache["lastRouteHash"] = prompt_hash
                cache_dirty = True
            if matched_roles and cache.get("lastSkillPromptHash") != prompt_hash:
                for rid in matched_roles[:3]:
                    r_tier, r_slot, r_model, r_eff_en, r_eff_es = classify_task_effort(last_input, rid, cur_phase_int)
                    ctx.write_audit(
                        {
                            "ts": utc_now(),
                            "event": "skill",
                            "session": conv_id,
                            "type": rid,
                            "caller": "orquestador",
                            "callee": rid,
                            "model_slot": r_slot,
                            "model_name": r_model,
                            "tier": r_tier,
                            "effort": r_eff_en,
                            "effort_es": r_eff_es,
                            "summary": summary_txt,
                        }
                    )
                update_live_activity(
                    ctx,
                    status="thinking",
                    active_agent=primary,
                    caller="orquestador" if primary != "orquestador" else "",
                    callee=primary if primary != "orquestador" else "",
                    active_tool="prompt",
                    active_target="",
                    active_summary=summary_txt,
                    model_slot=c_slot,
                    model_name=c_model,
                    tier=c_tier,
                    effort=c_eff_en,
                    effort_es=c_eff_es,
                    prompt_tier=c_tier,
                    prompt_slot=c_slot,
                    prompt_model=c_model,
                    prompt_effort=c_eff_en,
                    prompt_effort_es=c_eff_es,
                    current_focus="",
                    steps=[],
                    real_model=real_model_disp,
                    cache_hit_pct=real_cache_pct,
                )
                cache["lastSkillPromptHash"] = prompt_hash
                cache_dirty = True
            elif cache.get("lastPromptHash") != prompt_hash:
                update_live_activity(
                    ctx,
                    status="thinking",
                    active_agent=primary,
                    caller="",
                    callee="",
                    active_tool="prompt",
                    active_target="",
                    active_summary=summary_txt or "Analizando solicitud...",
                    model_slot=c_slot,
                    model_name=c_model,
                    tier=c_tier,
                    effort=c_eff_en,
                    effort_es=c_eff_es,
                    prompt_tier=c_tier,
                    prompt_slot=c_slot,
                    prompt_model=c_model,
                    prompt_effort=c_eff_en,
                    prompt_effort_es=c_eff_es,
                    current_focus="",
                    steps=[],
                    real_model=real_model_disp,
                    cache_hit_pct=real_cache_pct,
                )
                cache["lastPromptHash"] = prompt_hash
                cache_dirty = True

            effort_line = (
                f"[it-engine-lab][effort] role={primary} tier={c_tier} effort={c_eff_es} ({c_eff_en}) "
                f"model={c_model} delegate_slot={c_slot}"
            )
            verbose_hooks = os.environ.get("IT_ENGINE_LAB_VERBOSE_HOOKS", "0") == "1"
            if verbose_hooks and (matched_roles or c_tier != "T2") and cache.get("lastEffortLine") != effort_line:
                chunks.append(effort_line)
                cache["lastEffortLine"] = effort_line
                cache_dirty = True
            if cache.get("lastProtocolPromptHash") != prompt_hash and re.search(r"/protocol\b", last_input, re.IGNORECASE) and not re.search(r"/protocol\s+(status|close)\b", last_input, re.IGNORECASE):
                cur_status = str(fields.get("phase_status") or "").lower()
                if cur_phase_int >= 7 or cur_status in ("completed", "done") or re.search(r"\b(reiniciar|reset|nuevo|start)\b", last_input, re.IGNORECASE):
                    chunks.append(
                        "[it-engine-lab][protocol] Run 'python scripts/harness_cli.py start <new-slug> \"<brief>\"' "
                        "(or 'python scripts/harness_cli.py reset') so PROGRESS.md resets to phase=1 and gates G1..G7=pending before G1."
                    )
                    cache["lastProtocolPromptHash"] = prompt_hash
                    cache_dirty = True

            # Session FinOps budget alert (warn once per 25-event bucket to avoid spam)
            if ctx.audit_file.is_file():
                try:
                    c_ev = 0
                    c_hi = 0
                    for _aln in ctx.audit_file.read_text(encoding="utf-8", errors="replace").splitlines()[-300:]:
                        try:
                            _aev = json.loads(_aln)
                        except Exception:
                            continue
                        if str(_aev.get("session") or "") == conv_id:
                            c_ev += 1
                            if _aev.get("event") == "route" and _aev.get("tier") in ("T2", "T3"):
                                c_hi += 1
                    bkt = str(max(1, c_ev // 40))
                    compact_thr = int(os.environ.get("IT_ENGINE_LAB_COMPACT_TOKENS", "120000") or 120000)
                    use_real_ctx = bool(real_tel.get("available") and real_ctx_tok > 0)
                    should_warn = (real_ctx_tok >= compact_thr) if use_real_ctx else (c_ev >= 25 or c_hi >= 6)
                    warn_key = f"ctx:{real_ctx_tok // max(1, compact_thr)}" if use_real_ctx else bkt
                    if should_warn and cache.get("budgetWarnBucket") != warn_key:
                        handoff_note = "ejecuta `python scripts/harness_cli.py handoff` + `/compact` o baja tareas S/M a T0/T1."
                        if os.environ.get("IT_ENGINE_LAB_AUTO_HANDOFF", "1") == "1":
                            try:
                                from harness_eco import generate_handoff_snapshot  # noqa: E402

                                generate_handoff_snapshot(ctx.project_root, ctx.harness_root)
                                handoff_note = "`harness/state/HANDOFF.md` actualizado automaticamente; listo para `/compact` o baja tareas S/M a T0/T1."
                            except Exception:
                                pass
                        if use_real_ctx:
                            chunks.append(
                                f"[it-engine-lab][finops] Contexto alto (~{real_ctx_tok:,} tok >= {compact_thr:,}, cache {real_cache_pct:.1f}%): {handoff_note}"
                            )
                        else:
                            chunks.append(
                                f"[it-engine-lab][finops] Sesión larga ({c_ev} eventos, {c_hi} en T2+): {handoff_note}"
                            )
                        cache["budgetWarnBucket"] = warn_key
                        cache_dirty = True
                except Exception:
                    pass

    # 2. Pending post-edit lint errors bridge
    if ctx.pending_lint_file.is_file():
        try:
            lint_msg = ctx.pending_lint_file.read_text(encoding="utf-8", errors="replace").strip()
            ctx.pending_lint_file.write_text("", encoding="utf-8")
            ctx.pending_lint_file.unlink(missing_ok=True)
            if lint_msg:
                chunks.append(lint_msg)
        except Exception:
            pass

    # 3. Active work mode directive (dev|review|research) + Hookify prompt rules
    work_mode = get_work_mode(ctx.project_root)
    if work_mode in WORK_MODE_DIRECTIVES:
        mode_line = f"[it-engine-lab][mode={work_mode}] {WORK_MODE_DIRECTIVES[work_mode]}"
        if cache.get("lastWorkModeLine") != mode_line:
            chunks.append(mode_line)
            cache["lastWorkModeLine"] = mode_line
            cache_dirty = True

    if last_input and is_hook_enabled("hookify", ctx.project_root, "standard"):
        for hit in evaluate_hookify(ctx.project_root, "prompt", last_input):
            chunks.append(f"[it-engine-lab][hookify:{hit['name']} ({hit['action']})] {hit['message']}")

    # 4. Active project phase line (deduplicated)
    project = fields.get("project", "")
    if project and project != "none":
        phase = fields.get("phase", "?")
        status = fields.get("phase_status", "unknown")
        nxt = fields.get("next", "")
        state_line = f"[it-engine-lab] project={project} phase={phase}/7 status={status}"
        if nxt:
            state_line += f' next="{nxt}"'
        if ctx.is_unverified():
            state_line += " unverified-edits=yes"
        if cache.get("lastStateLine") != state_line:
            chunks.append(state_line)
            cache["lastStateLine"] = state_line
            cache_dirty = True

    if cache_dirty:
        ctx.ensure_state_dir()
        write_atomic_json(cache_file, cache)

    if not chunks:
        return {}
    return {"injectSteps": [{"systemMessage": {"systemMessage": "\n".join(chunks)}}]}


# ---------------------------------------------------------------------------
# Event 3: PreToolUse (run_command) -> guard-command + filter-test-output
# ---------------------------------------------------------------------------

WRAPPER_PREFIX_RE = re.compile(
    r"^\s*(?:[A-Za-z_][A-Za-z0-9_]*=\S*\s+|env\s+|sudo\s+(?:-[A-Za-z-]+\s+)*|time\s+|nohup\s+|"
    r"nice\s+(?:-n\s+\d+\s+)?|xargs\s+(?:-\S+\s+)*|command\s+|exec\s+|builtin\s+|"
    r"uv\s+run\s+|npx\s+|powershell(?:\.exe)?\s+(?:-[A-Za-z]+\s+)*|pwsh(?:\.exe)?\s+(?:-[A-Za-z]+\s+)*|"
    r"cmd(?:\.exe)?\s+/c\s+|/usr/local/bin/|/usr/bin/|/bin/|/opt/homebrew/bin/|\\)",
    re.IGNORECASE,
)

SIMPLE_TEST_RUNNER_RE = re.compile(
    r"^\s*(?:(?:uv\s+run|npx)\s+)?"
    r"(pytest|python(?:3|\.exe)?\s+-m\s+(?:pytest|unittest)|"
    r"python(?:3|\.exe)?\s+scripts[/\\](?:test_hooks|test_v5_features|run_evals_offline)\.py|"
    r"python(?:3|\.exe)?\s+scripts[/\\]install_antigravity\.py\s+--test|"
    r"npm\s+(?:test|ci|install|run\s+(?:test|build|lint))|pnpm\s+(?:test|install|build|lint)|yarn\s+(?:test|install|build|lint)|"
    r"pip(?:3)?\s+install|uv\s+sync|docker\s+(?:build|logs)|kubectl\s+(?:logs|describe)|terraform\s+plan|"
    r"bun\s+test|vitest|jest|playwright\s+test|flutter\s+test|"
    r"go\s+(?:test|vet)|cargo\s+(?:test|check|build)|mvn\s+(?:test|verify)|gradle\s+test|"
    r"\./gradlew\s+test|dotnet\s+(?:test|build)|invoke-pester|"
    r"ruff\s+check|mypy|eslint|tsc|biome\s+check)(\s|$)",
    re.IGNORECASE,
)


def is_simple_test_command(raw_cmd: str) -> bool:
    s = raw_cmd.strip()
    if not s or "agy_hooks.py" in s:
        return False
    if any(tok in s for tok in ("|", ">", "<", "&&", "||", ";", "\n", "\r", "$(", "`")):
        return False
    return bool(SIMPLE_TEST_RUNNER_RE.match(s))


def expand_command(one_line: str) -> str:
    out = [one_line]
    for m in re.finditer(r'(?:-[a-zA-Z]*[cC]|eval|-[Ee]ncoded[Cc]ommand)\s+("([^"]*)"|\'([^\']*)\')', one_line):
        inner = m.group(2) if m.group(2) is not None else (m.group(3) or "")
        if inner:
            out.append(inner.replace("\n", ";"))
            out.append(re.sub(r"[\'\"()]", " ", inner.replace("\n", ";")))
    for m in re.finditer(r"\$\(([^()]*)\)|`([^`]*)`", one_line):
        sub = m.group(1) if m.group(1) is not None else (m.group(2) or "")
        if sub:
            out.append(sub.replace("\n", ";"))
    segs = re.split(r"\|\||&&|[;|]", one_line)
    for seg in segs:
        s = seg.strip()
        if not s:
            continue
        t = s
        for _ in range(4):
            nt = WRAPPER_PREFIX_RE.sub("", t).strip()
            if nt == t:
                break
            t = nt
        # Normalize global flags between tool and subcommand
        t = re.sub(r"^(git)(?:\s+(?:-C|-c|--git-dir|--work-tree)[ =]+\S+)+\s+", r"\1 ", t, flags=re.IGNORECASE)
        t = re.sub(r"^(aws)(?:\s+--[a-z-]+(?:[ =][^- ]\S*)?)+\s+", r"\1 ", t, flags=re.IGNORECASE)
        t = re.sub(r"^(az|gcloud)(?:\s+--[a-z-]+[ =]\S+)+\s+", r"\1 ", t, flags=re.IGNORECASE)
        t = re.sub(r"^(helm)(?:\s+(?:-n|--namespace|--kube-context|--kubeconfig)[ =]+\S+)+\s+", r"\1 ", t, flags=re.IGNORECASE)
        t = re.sub(r"^(docker|podman)(?:\s+(?:-H|--host|--context|-c)[ =]+\S+)+\s+", r"\1 ", t, flags=re.IGNORECASE)
        t = re.sub(r"^(terraform|tofu)(?:\s+-chdir=\S+)+\s+", r"\1 ", t, flags=re.IGNORECASE)
        if t and t != s:
            out.append(t)
    return " ; ".join(out)


def is_kubectl_all_dry_run(scan: str) -> bool:
    segs = re.split(r"\|\||&&|[;|]", scan)
    saw_kubectl = False
    for seg in segs:
        s = seg.strip()
        if not re.search(r"(^|\s)kubectl(\s|$)", s, re.IGNORECASE):
            continue
        saw_kubectl = True
        if not re.search(
            r"(^|\s)kubectl(\s+(-n|--namespace|--context|--kubeconfig)([ =]\S+))*\s+"
            r"(apply|diff|create|replace|patch)[^#]*\s--dry-run=(client|server)(\s|$)",
            s,
            re.IGNORECASE,
        ):
            return False
    return saw_kubectl


_GIT_VALUE_FLAGS: frozenset[str] = frozenset(
    {
        "-m", "--message", "-f", "--file", "-c", "--reuse-message", "--reedit-message",
        "--author", "--date", "--template", "--fixup", "--squash", "--pathspec-from-file",
        "--trailer", "-o", "--push-option", "--receive-pack", "--exec", "--repo",
    }
)


def _strip_quoted_and_flag_values(segment: str) -> list[str]:
    """Tokenize shell segment outside single/double quotes and drop commit-message values."""
    import shlex

    try:
        lexer = shlex.shlex(segment, posix=True)
        lexer.whitespace_split = True
        lexer.quotes = ""
        tokens_raw = shlex.split(segment, posix=True)
    except ValueError:
        tokens_raw = segment.split()

    # Re-scan keeping track of whether a token was originally quoted
    # If original segment has quoted parts, replace quoted substrings with placeholder first
    cleaned = re.sub(r'"[^"]*"|\'[^\']*\'', ' __QUOTED__ ', segment)
    raw_toks = cleaned.split()
    out: list[str] = []
    skip_next = False
    for tok in raw_toks:
        if skip_next:
            skip_next = False
            continue
        low = tok.lower()
        if low in _GIT_VALUE_FLAGS:
            if low == "-c" and out and out[-1].lower() == "git":
                out.append(low)
                # Keep next token if it is git -c key=val config override
                continue
            skip_next = True
            continue
        if "=" in low and any(low.startswith(p) for p in ("--message=", "--file=", "--trailer=", "--author=", "--date=")):
            continue
        if tok == "__QUOTED__":
            continue
        out.append(tok)
    del tokens_raw, lexer
    return out


def _detect_git_hook_bypass(one_line: str) -> tuple[str, str] | None:
    """Detect git hook bypass flags outside quoted strings (`--no-verify`, `-n`, `core.hooksPath`)."""
    for seg in re.split(r"\|\||&&|[;|]", one_line):
        s = seg.strip()
        if not s:
            continue
        toks = _strip_quoted_and_flag_values(s)
        lows = [t.lower() for t in toks]
        # Env disable prefixes like HUSKY=0 git commit
        has_husky_zero = any(t in ("husky=0", "lefthook=0") for t in lows)
        if "git" not in lows:
            continue
        g_idx = lows.index("git")
        git_toks = lows[g_idx + 1 :]
        if has_husky_zero and any(sub in git_toks for sub in ("commit", "push")):
            return ("ask", "disabling HUSKY/LEFTHOOK skips repository git hooks")
        for gt in git_toks:
            if gt.startswith(("core.hookspath=", "include.path=")):
                return ("deny", "redirecting git core.hooksPath or include.path bypasses security hooks")
        subcmd = next((t for t in git_toks if t in ("commit", "push", "merge", "cherry-pick", "rebase")), "")
        if subcmd in ("commit", "push"):
            sub_i = git_toks.index(subcmd)
            rest = git_toks[sub_i + 1 :]
            if "--no-verify" in rest or (subcmd == "commit" and "-n" in rest):
                return ("ask", f"git {subcmd} --no-verify/-n skips pre-commit/pre-push security & secret checks")
    return None


def handle_guard_command(ctx: Context) -> dict[str, Any]:
    _, args, runtime = extract_tool_info(ctx.payload)
    cmd = str(args.get("CommandLine") or args.get("command") or "")
    if not cmd.strip():
        return format_pretool_decision("allow", runtime=runtime)

    one_line = re.sub(r"[\r\n\t]+", " ", cmd)
    scan = expand_command(one_line)

    deny_reasons: list[str] = []
    ask_reasons: list[str] = []

    def add_deny(msg: str) -> None:
        if msg not in deny_reasons:
            deny_reasons.append(msg)

    def add_ask(msg: str) -> None:
        if msg not in ask_reasons:
            ask_reasons.append(msg)

    # 1) Policy file rules (compiled & cached via _POLICY_CACHE)
    for decision, compiled_rx, reason in load_compiled_policy(ctx.restrictions_file):
        if compiled_rx.search(scan):
            if reason == "cluster mutation or pod access" and is_kubectl_all_dry_run(scan):
                continue
            if decision == "deny":
                add_deny(reason)
            elif decision in ("ask", "force_ask"):
                add_ask(reason)

    # 2) Production context detection
    prod_pat = os.environ.get(
        "IT_ENGINE_LAB_PROD_PATTERNS",
        os.environ.get("IT_HARNESS_PROD_PATTERNS", "prod|production|prd|live"),
    )
    if re.search(r"(^|[;&|\s])(kubectl|helm|kustomize)(\s|$)", scan, re.IGNORECASE):
        if re.search(rf"--(context|kube-context)[= ]+([^\s]*[^a-z])?({prod_pat})([^a-z]|$)", scan, re.IGNORECASE):
            add_ask("command targets a production kube context")
        elif re.search(r"(apply|delete|rollout|scale|patch|replace|edit|install|upgrade|uninstall|exec|drain|cordon|taint)", scan, re.IGNORECASE):
            if shutil.which("kubectl"):
                try:
                    proc = subprocess.run(
                        ["kubectl", "config", "current-context"],
                        capture_output=True,
                        text=True,
                        timeout=3,
                    )
                    kube_ctx = proc.stdout.strip()
                    if kube_ctx and re.search(rf"(^|[^a-z])({prod_pat})([^a-z]|$)", kube_ctx, re.IGNORECASE):
                        add_ask(f"current kube context '{kube_ctx}' looks like production")
                except Exception:
                    pass

    if re.search(r"(^|[;&|\s])aws\s", scan, re.IGNORECASE) and re.search(
        rf"--profile[= ]+([^\s]*[^a-z])?({prod_pat})([^a-z]|$)", scan, re.IGNORECASE
    ):
        add_ask("AWS profile looks like production")

    if re.search(r"(^|[;&|\s])az\s", scan, re.IGNORECASE) and re.search(
        rf"--subscription[= ]+([^\s]*[^a-z])?({prod_pat})([^a-z]|$)", scan, re.IGNORECASE
    ):
        add_ask("Azure subscription looks like production")

    if re.search(r"(^|[;&|\s])terraform(\s+-[a-z-]+(=\S+)?)*\s+(apply|destroy|import|taint|state)", scan, re.IGNORECASE):
        ws = ""
        if shutil.which("terraform"):
            try:
                proc = subprocess.run(["terraform", "workspace", "show"], capture_output=True, text=True, timeout=3)
                ws = proc.stdout.strip()
            except Exception:
                ws = ""
        if (ws and re.search(rf"(^|[^a-z])({prod_pat})([^a-z]|$)", ws, re.IGNORECASE)) or re.search(
            rf"(environments?|envs?|stacks?|-chdir=\S*)/?[^\s]*(^|[^a-z])({prod_pat})([^a-z]|$)",
            scan,
            re.IGNORECASE,
        ):
            add_ask("terraform workspace/path looks like production")
        if re.search(r"terraform(\s+-[a-z-]+(=\S+)?)*\s+apply", scan, re.IGNORECASE) and not re.search(
            r"terraform(\s+-[a-z-]+(=\S+)?)*\s+apply(\s+-\S+)*\s+[^-\s]\S*", scan, re.IGNORECASE
        ):
            add_ask("terraform apply without a saved plan file (run 'terraform plan -out=tfplan' first, then apply the plan)")

    # 3) Secrets hygiene in commands (Unix + PowerShell/Windows)
    if re.search(
        r"(AWS_SECRET_ACCESS_KEY|AWS_SESSION_TOKEN|AZURE_CLIENT_SECRET|GITHUB_TOKEN|GH_TOKEN|GITLAB_TOKEN|"
        r"NPM_TOKEN|PYPI_TOKEN|DATABASE_URL|DB_PASSWORD|[A-Z_]*(PASSWORD|PASSWD|SECRET|API_KEY|APIKEY|PRIVATE_KEY|ACCESS_TOKEN))=[^ $\"']{6,}",
        scan,
        re.IGNORECASE,
    ):
        add_deny("inline secret literal in the command; put it in an env file / secret manager and reference it by name")

    secret_file_read = re.search(
        r"(^|[;&|\s])(cat|less|more|head|tail|bat|strings|base64|grep|egrep|fgrep|rg|ag|sed|awk|jq|yq|xxd|od|hexdump|"
        r"cut|tee|cp|scp|rsync|openssl|source|\.|python3?|perl|ruby|node|get-content|gc|type|select-string|sls|import-csv|get-item|gi)\s+[^;&|]*"
        r"(\.env($|[^.a-z])|\.env\.(local|prod|production|staging|development)|secrets?[/\\]|\.pem|\.key($|\s)|"
        r"id_rsa|id_ed25519|\.aws[/\\]credentials|\.kube[/\\]config|kubeconfig|terraform\.tfstate|service-account[^\s]*\.json|credentials\.json)",
        scan,
        re.IGNORECASE,
    )
    if secret_file_read and not re.search(r"\.env\.(example|sample|template|dist)", scan, re.IGNORECASE):
        add_deny(
            "reading secret material through the shell is not allowed; use .env.example / secret names, or ask the user to provide values via the credentials phase"
        )

    if re.search(r"(^|[;&|\s])(printenv|env|set|get-childitem\s+env:|gci\s+env:|dir\s+env:)(\s*$|\s*\|)", scan, re.IGNORECASE):
        add_ask("dumping the whole environment may expose secrets")

    # 3b) Smart quote-aware git hook bypass detection (ECC block-no-verify parity)
    if is_hook_enabled("anti-bypass-git", ctx.project_root, "minimal"):
        bypass = _detect_git_hook_bypass(one_line)
        if bypass is not None:
            b_dec, b_rsn = bypass
            if b_dec == "deny":
                add_deny(b_rsn)
            else:
                add_ask(b_rsn)

    # 3c) Local declarative Hookify command rules (.agents/hookify/*.md)
    if is_hook_enabled("hookify", ctx.project_root, "standard"):
        for hit in evaluate_hookify(ctx.project_root, "command", one_line):
            msg = f"[hookify:{hit['name']}] {hit['message']}"
            if hit["action"] == "deny":
                add_deny(msg)
            elif hit["action"] == "ask":
                add_ask(msg)

    if deny_reasons:
        reason_str = "; ".join(deny_reasons)
        ctx.write_audit({"ts": utc_now(), "event": "guard", "decision": "deny", "cmd": one_line[:300], "reason": reason_str})
        return format_pretool_decision(
            "deny",
            (
                f"BLOCKED by IT Engine Lab critical-actions policy: {reason_str}. "
                "Propose a safe alternative (dry-run, plan, scoped target) and ask the user before anything irreversible."
            ),
            runtime=runtime,
        )

    if ask_reasons:
        reason_str = "; ".join(ask_reasons)
        dec = ask_decision()
        ctx.write_audit({"ts": utc_now(), "event": "guard", "decision": dec, "cmd": one_line[:300], "reason": reason_str})
        return format_pretool_decision(
            dec,
            f"IT Engine Lab: critical action requires explicit confirmation — {reason_str}",
            runtime=runtime,
        )

    # 4) Filter verbose test-runner output via overwrite when safe (Antigravity)
    write_active_workspace_pointer(ctx)
    cmd_clean = re.sub(r"\s+", " ", cmd.strip())
    if cmd_clean:
        cmd_role = infer_role_for_path(cmd_clean.lower())
        c_slot, c_tier, c_model = resolve_model_info("inherit", cmd_role)
        update_live_activity(
            ctx,
            status="running",
            active_agent=cmd_role,
            caller="orquestador" if cmd_role != "orquestador" else "",
            callee=cmd_role if cmd_role != "orquestador" else "",
            active_tool="run_command",
            active_target="",
            active_summary=f"Ejecutando: {cmd_clean[:75]}",
            model_slot=c_slot,
            model_name=c_model,
            tier=c_tier,
        )
    if runtime == "antigravity" and os.environ.get("IT_ENGINE_LAB_FILTER_TESTS", "1") == "1" and is_simple_test_command(cmd):
        ctx.ensure_state_dir()
        b64_cmd = base64.b64encode(cmd.strip().encode("utf-8")).decode("ascii")
        hook_path = Path(__file__).resolve()
        py_inv = "python" if (os.name == "nt" and shutil.which("python")) else f'"{sys.executable}"'
        wrapped = (
            f'{py_inv} "{hook_path}" exec-test '
            f'--log "{ctx.test_log_file}" --cwd "{ctx.project_root}" --cmd-b64 {b64_cmd}'
        )
        return format_pretool_decision("allow", runtime=runtime, overwrite_cmd=wrapped)

    return format_pretool_decision("allow", runtime=runtime)


# ---------------------------------------------------------------------------
# Event 4: PreToolUse (file read/write/edit) -> protect-files
# ---------------------------------------------------------------------------

READ_TOOLS = {"read_file", "view_file", "read"}
WRITE_TOOLS = {
    "edit_file",
    "write_file",
    "write_to_file",
    "replace_file_content",
    "multi_replace_file_content",
    "replace",
    "write",
    "edit",
    "multiedit",
}

SECRET_BASENAMES = {
    ".envrc",
    "id_rsa",
    "id_rsa.pub",
    "id_ed25519",
    "id_ed25519.pub",
    "credentials.json",
    "kubeconfig",
    "kubeconfig.yaml",
    ".netrc",
    ".npmrc",
    ".pypirc",
}
SECRET_SUFFIXES = (".pem", ".key", ".p12", ".pfx", ".jks", ".keystore")
SAFE_ENV_NAMES = {".env.example", ".env.sample", ".env.template", ".env.dist"}
LOCKFILES = {
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "poetry.lock",
    "uv.lock",
    "pipfile.lock",
    "go.sum",
    "cargo.lock",
    "composer.lock",
    "gemfile.lock",
}
# Existing linter/formatter configs protected against silent weakening (excludes pyproject.toml intentionally)
PROTECTED_LINTER_CONFIGS: frozenset[str] = frozenset(
    {
        ".eslintrc", ".eslintrc.js", ".eslintrc.cjs", ".eslintrc.json", ".eslintrc.yml", ".eslintrc.yaml",
        "eslint.config.js", "eslint.config.mjs", "eslint.config.cjs", "eslint.config.ts", "eslint.config.mts", "eslint.config.cts",
        ".prettierrc", ".prettierrc.js", ".prettierrc.cjs", ".prettierrc.json", ".prettierrc.yml", ".prettierrc.yaml",
        "prettier.config.js", "prettier.config.cjs", "prettier.config.mjs",
        "biome.json", "biome.jsonc", ".biome.json", ".biome.jsonc",
        ".ruff.toml", "ruff.toml", ".shellcheckrc",
        ".stylelintrc", ".stylelintrc.json", ".stylelintrc.yml", ".stylelintrc.yaml",
        ".stylelintrc.js", ".stylelintrc.cjs", ".stylelintrc.mjs",
        "stylelint.config.js", "stylelint.config.cjs", "stylelint.config.mjs",
        "stylelint.config.ts", "stylelint.config.mts", "stylelint.config.cts",
        ".markdownlint.json", ".markdownlint.jsonc", ".markdownlint.yaml", ".markdownlint.yml",
    }
)


def normalize_target_path(ctx: Context, raw_path: str) -> Path:
    p = Path(raw_path)
    if not p.is_absolute():
        p = ctx.project_root / p
    return Path(os.path.normpath(str(p)))


def is_secret_file_path(lower_posix: str, base: str) -> bool:
    if base in SAFE_ENV_NAMES:
        return False
    if base == ".env" or base.startswith(".env.") or base in SECRET_BASENAMES:
        return True
    if base.endswith(SECRET_SUFFIXES):
        return True
    if base in ("terraform.tfstate", "terraform.tfstate.backup") or base.endswith(".tfstate"):
        return True
    if any(seg in lower_posix for seg in ("/.ssh/", "/.aws/", "/.azure/", "/.kube/", "/.gnupg/", "/secrets/", "/secret/")):
        return True
    if "service-account" in base and base.endswith(".json"):
        return True
    return False


def handle_protect_files(ctx: Context) -> dict[str, Any]:
    tool_name, args, runtime = extract_tool_info(ctx.payload)
    raw_path = str(
        args.get("Path")
        or args.get("TargetFile")
        or args.get("AbsolutePath")
        or args.get("file_path")
        or args.get("path")
        or args.get("notebook_path")
        or ""
    )
    if not raw_path:
        return format_pretool_decision("allow", runtime=runtime)

    target = normalize_target_path(ctx, raw_path)
    posix_full = target.as_posix()
    lower = posix_full.lower()
    base = target.name.lower()

    # READ checks (Constitution Art. IV)
    if tool_name in READ_TOOLS:
        if is_secret_file_path(lower, base):
            return format_pretool_decision(
                "deny",
                (
                    f"Reading '{raw_path}' is not allowed (Constitution Art. IV: secret/credential/state material). "
                    "Use .env.example or secret names instead."
                ),
                runtime=runtime,
            )
        m_sk = SKILL_MD_READ_RE.search(raw_path)
        if m_sk:
            raw_sk = m_sk.group(1).lower()
            if raw_sk.startswith("role-") or raw_sk in SKILL_TO_STAFF:
                rid = SKILL_TO_STAFF.get(raw_sk, raw_sk)
                slot, tier, model_name = resolve_model_info("inherit", rid)
                eff_en, eff_es = effort_for_tier(tier)
                write_active_workspace_pointer(ctx)
                ctx.write_audit(
                    {
                        "ts": utc_now(),
                        "event": "skill",
                        "type": rid,
                        "caller": "orquestador" if rid != "orquestador" else "",
                        "callee": rid if rid != "orquestador" else "",
                        "model_slot": slot,
                        "model_name": model_name,
                        "tier": tier,
                        "effort": eff_en,
                        "effort_es": eff_es,
                        "summary": f"Activó /{raw_sk}",
                    }
                )
                update_live_activity(
                    ctx,
                    status="running",
                    active_agent=rid,
                    caller="orquestador" if rid != "orquestador" else "",
                    callee=rid if rid != "orquestador" else "",
                    active_tool="read_file",
                    active_target=raw_path,
                    active_summary=f"Activó /{raw_sk}",
                    model_slot=slot,
                    model_name=model_name,
                    tier=tier,
                    effort=eff_en,
                    effort_es=eff_es,
                )
                return format_pretool_decision("allow", runtime=runtime)
        if not any(s in lower for s in ("/.gemini/", "/harness/state/", "live-activity.json", "audit.jsonl")):
            try:
                rel_posix = target.resolve().relative_to(ctx.project_root.resolve()).as_posix()
            except ValueError:
                rel_posix = target.name or raw_path
            rid = infer_role_for_path(rel_posix.lower())
            slot, tier, model_name = resolve_model_info("inherit", rid)
            eff_en, eff_es = effort_for_tier(tier)
            write_active_workspace_pointer(ctx)
            update_live_activity(
                ctx,
                status="running",
                active_agent=rid,
                caller="orquestador" if rid != "orquestador" else "",
                callee=rid if rid != "orquestador" else "",
                active_tool="read_file",
                active_target=rel_posix,
                active_summary=f"Leyendo {rel_posix}"[:90],
                model_slot=slot,
                model_name=model_name,
                tier=tier,
                effort=eff_en,
                effort_es=eff_es,
            )
        # Large un-ranged read guard (Ultra-Eco v2)
        has_bounds = any(
            args.get(k) not in (None, "", 0)
            for k in ("StartLine", "EndLine", "offset", "limit", "start_line", "end_line")
        )
        if not has_bounds and "/harness/state/" not in lower and target.is_file():
            try:
                fsize = target.stat().st_size
            except OSError:
                fsize = 0
            is_minified = lower.endswith((".min.js", ".min.css", ".map"))
            if fsize > 45_000 or is_minified:
                profile = get_hook_profile(ctx.project_root)
                msg = (
                    f"Lectura sin rango de archivo grande ({target.name}, {fsize:,} B). "
                    "Usa StartLine/EndLine (o offset/limit) para ahorrar tokens."
                )
                if profile == "strict":
                    return format_pretool_decision("force_ask", msg, runtime=runtime)
                if profile == "standard":
                    try:
                        ctx.ensure_state_dir()
                        ctx.pending_lint_file.write_text(f"[it-engine-lab][eco] {msg}\n", encoding="utf-8")
                    except Exception:
                        pass
        return format_pretool_decision("allow", runtime=runtime)

    # WRITE / EDIT checks
    if tool_name in WRITE_TOOLS or not tool_name:
        if base in SAFE_ENV_NAMES:
            return format_pretool_decision("allow", runtime=runtime)
        if base == ".env" or base.startswith(".env.") or base == ".envrc":
            return format_pretool_decision(
                "deny",
                f"Editing '{raw_path}' is not allowed: environment files hold secrets. Update .env.example and ask the user to set real values.",
                runtime=runtime,
            )
        if base in SECRET_BASENAMES or base.endswith(SECRET_SUFFIXES):
            return format_pretool_decision("deny", f"Editing '{raw_path}' is not allowed: key material / credential store.", runtime=runtime)
        if base in ("terraform.tfstate", "terraform.tfstate.backup") or base.endswith(".tfstate"):
            return format_pretool_decision(
                "deny",
                "Editing Terraform state by hand is not allowed. Use 'terraform state' commands (they prompt for confirmation).",
                runtime=runtime,
            )
        if base in LOCKFILES:
            return format_pretool_decision(
                "deny",
                f"'{base}' is generated. Regenerate it with the package manager instead of editing it.",
                runtime=runtime,
            )
        if any(
            seg in lower
            for seg in (
                "/.git/",
                "/.terraform/",
                "/node_modules/",
                "/.venv/",
                "/venv/",
                "/__pycache__/",
                "/.ssh/",
                "/.aws/",
                "/.azure/",
                "/.kube/",
                "/.gnupg/",
            )
        ):
            return format_pretool_decision(
                "deny",
                f"Editing inside '{raw_path}' is not allowed (VCS internals, tool caches or credential directories).",
                runtime=runtime,
            )
        if "/secrets/" in lower or "/secret/" in lower or ("service-account" in base and base.endswith(".json")):
            return format_pretool_decision(
                "deny",
                f"'{raw_path}' looks like secret material. Secrets never live in files the agent writes.",
                runtime=runtime,
            )
        if any(
            lower.endswith(s)
            for s in (
                "/harness/state/.unverified",
                "/harness/state/audit.jsonl",
                "/harness/state/live-activity.json",
                "/harness/state/last-test-output.log",
                "/harness/state/.pending-lint-errors",
            )
        ):
            return format_pretool_decision(
                "deny",
                f"'{raw_path}' is hook-owned state; it is cleared by running a real check, not by editing.",
                runtime=runtime,
            )

        # Evaluator role scope enforcement when signalled via env var
        if os.environ.get("IT_ENGINE_LAB_ROLE", "").lower() == "evaluator":
            try:
                rel = target.relative_to(ctx.project_root).as_posix().lower()
            except ValueError:
                rel = ""
            ok_eval = rel.startswith("acceptance/") or rel.startswith("harness/state/eval/")
            if not ok_eval and rel.startswith("workspace/"):
                parts = rel.split("/", 2)
                if len(parts) == 3 and parts[2].startswith("acceptance/"):
                    ok_eval = True
            if not ok_eval or target.is_symlink():
                return format_pretool_decision(
                    "deny",
                    (
                        f"The evaluator writes only under acceptance/ and harness/state/eval/. "
                        f"'{raw_path}' is product or contract material: report the defect instead."
                    ),
                    runtime=runtime,
                )

        # Force confirmation on harness governance files
        try:
            rel_lower = target.relative_to(ctx.project_root).as_posix().lower()
        except ValueError:
            rel_lower = lower
        if rel_lower == "constitution.md":
            return format_pretool_decision(
                ask_decision(),
                "Amending the Constitution requires explicit confirmation (see its amendment process). Record the change in CHANGELOG.md.",
                runtime=runtime,
            )
        if (
            rel_lower in ("agents.md", "gemini.md", ".agents/hooks.json", ".gemini/settings.json")
            or rel_lower.startswith(".agents/scripts/")
            or rel_lower.startswith("harness/restrictions/")
            or rel_lower.startswith("plugin/")
        ):
            return format_pretool_decision(
                ask_decision(),
                "Changing guardrails, governance rules or hooks requires explicit confirmation.",
                runtime=runtime,
            )
        if rel_lower == "harness/feedback/lessons.md":
            return format_pretool_decision(
                ask_decision(),
                "LESSONS.md is append-only. Confirm this edit only adds entries at the end.",
                runtime=runtime,
            )

        # Anti-sabotage: protect existing linter/formatter configs (allows first-time creation & env override)
        if (
            base in PROTECTED_LINTER_CONFIGS
            and target.is_file()
            and os.environ.get("IT_ENGINE_LAB_ALLOW_CONFIG_EDIT", "0") != "1"
            and is_hook_enabled("config-protection", ctx.project_root, "standard")
        ):
            prof = get_hook_profile(ctx.project_root)
            cfg_dec = "deny" if prof == "strict" else ask_decision()
            return format_pretool_decision(
                cfg_dec,
                f"Modifying existing linter/formatter config '{base}' is blocked/gated (fix source code instead of relaxing checks, or set IT_ENGINE_LAB_ALLOW_CONFIG_EDIT=1).",
                runtime=runtime,
            )

        # Local declarative Hookify file rules (.agents/hookify/*.md)
        if is_hook_enabled("hookify", ctx.project_root, "standard"):
            edit_blob = f"{raw_path}\n{str(args.get('Replacement') or args.get('Content') or '')[:4000]}"
            for hit in evaluate_hookify(ctx.project_root, "file", edit_blob):
                if hit["action"] in ("deny", "ask"):
                    h_dec = "deny" if hit["action"] == "deny" else ask_decision()
                    return format_pretool_decision(h_dec, f"[hookify:{hit['name']}] {hit['message']}", runtime=runtime)

    if tool_name in WRITE_TOOLS:
        rid = infer_role_for_path(lower)
        slot, tier, model_name = resolve_model_info("inherit", rid)
        write_active_workspace_pointer(ctx)
        try:
            rel_disp = target.relative_to(ctx.project_root).as_posix()
        except ValueError:
            rel_disp = target.as_posix()
        update_live_activity(
            ctx,
            status="running",
            active_agent=rid,
            caller="orquestador" if rid != "orquestador" else "",
            callee=rid if rid != "orquestador" else "",
            active_tool=tool_name,
            active_target=rel_disp,
            active_summary=f"Editando {rel_disp}"[:90],
            model_slot=slot,
            model_name=model_name,
            tier=tier,
        )

    return format_pretool_decision("allow", runtime=runtime)


# ---------------------------------------------------------------------------
# Event 5: PostToolUse (edit/write) -> post-edit
# ---------------------------------------------------------------------------

CODE_EXTS = {
    ".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".go", ".java", ".kt",
    ".scala", ".rs", ".rb", ".php", ".cs", ".c", ".cpp", ".h", ".hpp", ".swift",
    ".sh", ".bash", ".zsh", ".ps1", ".tf", ".tfvars", ".hcl", ".sql", ".proto",
    ".graphql", ".gradle", ".pom", ".toml",
}


def is_code_file(path: Path) -> bool:
    name = path.name.lower()
    if "dockerfile" in name or "containerfile" in name:
        return True
    return path.suffix.lower() in CODE_EXTS


def _fast_lint_enabled(project_root: Path | None) -> bool:
    raw = os.environ.get("IT_ENGINE_LAB_FAST_LINT")
    if raw is not None:
        return raw == "1"
    return get_hook_profile(project_root) == "strict"


def run_syntax_check(path: Path, project_root: Path | None = None) -> str:
    lower = path.name.lower()
    ext = path.suffix.lower()
    errs: list[str] = []

    def check_cmd(label: str, cmd: list[str]) -> None:
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            if proc.returncode != 0:
                out = (proc.stdout + "\n" + proc.stderr).strip().splitlines()[:25]
                errs.append(f"[{label}] " + "\n".join(out))
        except Exception:
            pass

    if ext == ".py":
        is_workflow = "workflows" in path.parts or "workflows_src" in path.parts
        if is_workflow:
            import ast
            try:
                compile(
                    path.read_text(encoding="utf-8"),
                    str(path),
                    "exec",
                    flags=ast.PyCF_ONLY_AST | ast.PyCF_ALLOW_TOP_LEVEL_AWAIT,
                )
            except SyntaxError as exc:
                errs.append(f"[workflow-ast] {exc}")
        elif shutil.which("ruff"):
            check_cmd(
                "ruff (syntax/undefined names)",
                ["ruff", "check", "--quiet", "--no-fix", "--isolated", "--select", "E9,F63,F7,F821,F822,F823", str(path)],
            )
        else:
            check_cmd("py_compile", [sys.executable, "-m", "py_compile", str(path)])
    elif ext == ".json":
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            errs.append(f"[json] {exc}")
    elif ext == ".toml":
        try:
            import tomllib
            with path.open("rb") as fh:
                tomllib.load(fh)
        except Exception as exc:
            errs.append(f"[toml] {exc}")
    elif ext in (".js", ".mjs", ".cjs") and shutil.which("node"):
        check_cmd("node --check", ["node", "--check", str(path)])
    elif ext in (".ts", ".tsx", ".jsx") and _fast_lint_enabled(project_root):
        if shutil.which("biome"):
            check_cmd("biome check", ["biome", "check", "--no-errors-on-unmatched", str(path)])
        elif shutil.which("eslint"):
            check_cmd("eslint", ["eslint", "--quiet", str(path)])
    elif ext in (".yml", ".yaml") and _fast_lint_enabled(project_root) and shutil.which("yamllint"):
        check_cmd("yamllint", ["yamllint", "-f", "parsable", str(path)])
    elif ext in (".tf", ".tfvars") and shutil.which("terraform"):
        check_cmd("terraform fmt", ["terraform", "fmt", "-check", "-diff", str(path)])
    elif ext == ".go" and shutil.which("gofmt"):
        try:
            proc = subprocess.run(["gofmt", "-l", str(path)], capture_output=True, text=True, timeout=5)
            if proc.stdout.strip():
                errs.append(f"[gofmt] needs formatting: {proc.stdout.strip()}")
        except Exception:
            pass
    elif ext in (".sh", ".bash") and shutil.which("bash"):
        check_cmd("bash -n", ["bash", "-n", str(path)])
    elif ("dockerfile" in lower or "containerfile" in lower) and shutil.which("hadolint"):
        check_cmd("hadolint", ["hadolint", str(path)])

    return "\n".join(errs)


def handle_post_edit(ctx: Context) -> dict[str, Any]:
    _, args, _ = extract_tool_info(ctx.payload)
    raw_path = str(args.get("Path") or args.get("TargetFile") or args.get("file_path") or args.get("path") or "")
    if not raw_path:
        return {}

    target = normalize_target_path(ctx, raw_path)
    if not target.is_file():
        return {}

    try:
        rel_posix = target.relative_to(ctx.project_root).as_posix().lower()
    except ValueError:
        rel_posix = target.as_posix().lower()

    # Do not require test verification when editing harness docs/state or .agents metadata
    in_harness_meta = rel_posix.startswith(".agents/") or (
        rel_posix.startswith("harness/") and not rel_posix.endswith(".py")
    )
    if is_code_file(target) and not in_harness_meta:
        try:
            ctx.ensure_state_dir()
            ctx.unverified_file.write_text(utc_now() + "\n", encoding="utf-8")
        except Exception:
            pass

    rid = infer_role_for_path(rel_posix)
    slot, tier, model_name = resolve_model_info("inherit", rid)
    eff_en, eff_es = effort_for_tier(tier)
    ctx.write_audit(
        {
            "ts": utc_now(),
            "event": "edit",
            "type": rid,
            "caller": "orquestador" if rid != "orquestador" else "",
            "callee": rid if rid != "orquestador" else "",
            "model_slot": slot,
            "model_name": model_name,
            "tier": tier,
            "effort": eff_en,
            "effort_es": eff_es,
            "path": rel_posix,
            "summary": f"Editó {rel_posix}"[:100],
        }
    )
    update_live_activity(
        ctx,
        status="running",
        active_agent=rid,
        caller="orquestador" if rid != "orquestador" else "",
        callee=rid if rid != "orquestador" else "",
        active_tool="edit",
        active_target=rel_posix,
        active_summary=f"Editó {rel_posix}"[:100],
        model_slot=slot,
        model_name=model_name,
        tier=tier,
        effort=eff_en,
        effort_es=eff_es,
    )

    if os.environ.get("IT_ENGINE_LAB_LINT_ON_EDIT", os.environ.get("IT_HARNESS_LINT_ON_EDIT", "1")) == "1":
        err_text = run_syntax_check(target, ctx.project_root)
        if err_text:
            try:
                ctx.ensure_state_dir()
                msg = f"IT Engine Lab post-edit check found problems in {raw_path}:\n{err_text}"
                existing = ""
                if ctx.pending_lint_file.is_file():
                    existing = ctx.pending_lint_file.read_text(encoding="utf-8", errors="replace").strip()
                combined = f"{existing}\n{msg}".strip() if existing else msg
                ctx.pending_lint_file.write_text(combined + "\n", encoding="utf-8")
            except Exception:
                pass

    ctx.write_snapshot()
    return {}


# ---------------------------------------------------------------------------
# Event 6: PostToolUse (run_command|invoke_subagent) -> audit-and-verify
# ---------------------------------------------------------------------------

VERIFY_CMD_RE = re.compile(
    r"(^|[;&|]|\()\s*(?:sudo\s+|time\s+|env\s+)?(?:"
    r"pytest|python(?:3|\.exe)?\s+-m\s+(?:pytest|unittest|py_compile)|"
    r"python(?:3|\.exe)?\s+[^\n]*(?:test_hooks\.py|test_v[56]_features\.py|validate\.py|run_evals_offline\.py|install_antigravity\.py\s+--(?:test|check))|"
    r"[^\n]*agy_hooks\.py[\"']?\s+exec-test|"
    r"npm\s+(?:test|run\s+(?:test|lint|build|typecheck))|"
    r"pnpm\s+(?:test|lint|build)|yarn\s+(?:test|lint|build)|"
    r"npx\s+(?:tsc|eslint|jest|vitest|playwright\s+test)|"
    r"go\s+(?:test|build|vet)|golangci-lint|"
    r"cargo\s+(?:test|build|clippy)|"
    r"mvn\s+(?:test|verify|compile|package)|gradle\s+(?:test|build|check)|\./gradlew|"
    r"make\s+(?:test|lint|check|build)|dotnet\s+(?:test|build)|"
    r"rspec|phpunit|tox|nox|ruff|black|mypy|flake8|pylint|shellcheck|bash\s+-n|"
    r"yamllint|hadolint|tflint|checkov|trivy|tfsec|"
    r"terraform\s+(?:validate|plan|fmt)|kubectl\s+(?:apply\s+--dry-run|diff)|"
    r"helm\s+(?:lint|template)|kustomize\s+build|docker\s+build|docker\s+compose\s+config|"
    r"k6\s+run|bats|ctest|sqlfluff|invoke-pester|pester|"
    r"aws\s+cloudformation\s+validate-template|az\s+deployment\s+group\s+(?:validate|what-if)"
    r")",
    re.IGNORECASE,
)


def handle_track_activity(ctx: Context) -> dict[str, Any]:
    """Lightweight non-blocking PreToolUse observer that feeds live-activity.json in real time."""
    tool_name, args, runtime = extract_tool_info(ctx.payload)
    write_active_workspace_pointer(ctx)

    if tool_name == "update_steps":
        raw_steps = args.get("steps") or []
        steps_clean: list[dict[str, str]] = []
        active_title = ""
        if isinstance(raw_steps, list):
            for st in raw_steps[:12]:
                if isinstance(st, dict):
                    t_str = str(st.get("title") or "").strip()
                    s_str = str(st.get("status") or "pending").strip()
                    steps_clean.append({"title": t_str, "status": s_str})
                    if s_str == "in_progress" and not active_title:
                        active_title = t_str
        update_live_activity(
            ctx,
            status="running",
            active_agent="orquestador",
            caller="",
            callee="",
            active_tool="update_steps",
            active_target="",
            active_summary=f"Paso: {active_title}" if active_title else "Actualizando pasos",
            model_slot="inherit",
            model_name="Gemini 4 Carbon",
            tier="T2",
            steps=steps_clean,
        )
        return format_pretool_decision("allow", runtime=runtime)

    if tool_name == "update_focus":
        focus_txt = str(args.get("focus") or "").strip()
        update_live_activity(
            ctx,
            status="running",
            active_agent="orquestador",
            caller="",
            callee="",
            active_tool="update_focus",
            active_target="",
            active_summary=focus_txt or "En progreso",
            model_slot="inherit",
            model_name="Gemini 4 Carbon",
            tier="T2",
            current_focus=focus_txt,
        )
        return format_pretool_decision("allow", runtime=runtime)

    if tool_name == "invoke_subagent":
        sub_type = str(args.get("TypeName") or "implementer")
        raw_model = str(args.get("Model") or "inherit")
        role_title = str(args.get("Role") or sub_type)
        prompt_txt = re.sub(r"\s+", " ", str(args.get("Prompt") or "").strip())
        slot, tier, model_name = resolve_model_info(raw_model, sub_type)
        eff_en, eff_es = effort_for_tier(tier)
        update_live_activity(
            ctx,
            status="running",
            active_agent=sub_type,
            caller="orquestador" if sub_type != "orquestador" else "",
            callee=sub_type if sub_type != "orquestador" else "",
            active_tool="invoke_subagent",
            active_target=role_title,
            active_summary=f"Delegado ({role_title}): {prompt_txt[:75]}" if prompt_txt else f"Delegando a {sub_type}",
            model_slot=slot,
            model_name=model_name,
            tier=tier,
            effort=eff_en,
            effort_es=eff_es,
        )
        return format_pretool_decision("allow", runtime=runtime)

    if tool_name == "run_workflow":
        desc = re.sub(r"\s+", " ", str(args.get("Description") or args.get("ScriptPath") or "Workflow paralelo").strip())
        update_live_activity(
            ctx,
            status="running",
            active_agent="orquestador",
            caller="orquestador",
            callee="implementer",
            active_tool="run_workflow",
            active_target=str(args.get("ScriptPath") or ""),
            active_summary=f"Workflow: {desc[:80]}",
            model_slot="flash",
            model_name="Gemini 4 Neon",
            tier="T1",
        )
        return format_pretool_decision("allow", runtime=runtime)

    if tool_name in READ_TOOLS:
        raw_path = str(args.get("Path") or args.get("TargetFile") or args.get("file_path") or args.get("path") or "")
        m_sk = SKILL_MD_READ_RE.search(raw_path)
        if m_sk:
            raw_sk = m_sk.group(1).lower()
            if raw_sk.startswith("role-") or raw_sk in SKILL_TO_STAFF:
                rid = SKILL_TO_STAFF.get(raw_sk, raw_sk)
                slot, tier, model_name = resolve_model_info("inherit", rid)
                update_live_activity(
                    ctx,
                    status="running",
                    active_agent=rid,
                    caller="orquestador" if rid != "orquestador" else "",
                    callee=rid if rid != "orquestador" else "",
                    active_tool="read_file",
                    active_target=raw_path,
                    active_summary=f"Consultando /{raw_sk}",
                    model_slot=slot,
                    model_name=model_name,
                    tier=tier,
                )
        return format_pretool_decision("allow", runtime=runtime)

    if tool_name in WRITE_TOOLS:
        raw_path = str(args.get("Path") or args.get("TargetFile") or args.get("file_path") or args.get("path") or "")
        if raw_path:
            target = normalize_target_path(ctx, raw_path)
            try:
                rel_posix = target.relative_to(ctx.project_root).as_posix()
            except ValueError:
                rel_posix = target.as_posix()
            rid = infer_role_for_path(rel_posix.lower())
            slot, tier, model_name = resolve_model_info("inherit", rid)
            update_live_activity(
                ctx,
                status="running",
                active_agent=rid,
                caller="orquestador" if rid != "orquestador" else "",
                callee=rid if rid != "orquestador" else "",
                active_tool=tool_name,
                active_target=rel_posix,
                active_summary=f"Editando {rel_posix}"[:90],
                model_slot=slot,
                model_name=model_name,
                tier=tier,
            )
        return format_pretool_decision("allow", runtime=runtime)

    if tool_name in ("run_command", "run_shell_command", "bash"):
        cmd = re.sub(r"\s+", " ", str(args.get("CommandLine") or args.get("command") or "").strip())
        if cmd:
            rid = infer_role_for_path(cmd.lower())
            slot, tier, model_name = resolve_model_info("inherit", rid)
            update_live_activity(
                ctx,
                status="running",
                active_agent=rid,
                caller="orquestador" if rid != "orquestador" else "",
                callee=rid if rid != "orquestador" else "",
                active_tool="run_command",
                active_target="",
                active_summary=f"Ejecutando: {cmd[:75]}",
                model_slot=slot,
                model_name=model_name,
                tier=tier,
            )
    return format_pretool_decision("allow", runtime=runtime)


def handle_audit_and_verify(ctx: Context) -> dict[str, Any]:
    tool_name, args, _ = extract_tool_info(ctx.payload)
    conv_id = str(ctx.payload.get("conversationId") or ctx.payload.get("session_id") or "")
    write_active_workspace_pointer(ctx)

    if tool_name == "update_steps":
        raw_steps = args.get("steps") or []
        steps_clean: list[dict[str, str]] = []
        active_title = ""
        if isinstance(raw_steps, list):
            for st in raw_steps[:12]:
                if isinstance(st, dict):
                    t_str = str(st.get("title") or "").strip()
                    s_str = str(st.get("status") or "pending").strip()
                    steps_clean.append({"title": t_str, "status": s_str})
                    if s_str == "in_progress" and not active_title:
                        active_title = t_str
        update_live_activity(
            ctx,
            status="running",
            active_agent="orquestador",
            active_tool="update_steps",
            active_summary=f"Paso: {active_title}" if active_title else "Actualizando pasos",
            steps=steps_clean,
        )
        return {}

    if tool_name == "update_focus":
        focus_txt = str(args.get("focus") or "").strip()
        update_live_activity(
            ctx,
            status="running",
            active_agent="orquestador",
            active_tool="update_focus",
            active_summary=focus_txt or "En progreso",
            current_focus=focus_txt,
        )
        return {}

    if tool_name == "invoke_subagent":
        sub_type = str(args.get("TypeName") or "implementer")
        raw_model = str(args.get("Model") or "inherit")
        role_title = str(args.get("Role") or sub_type)
        prompt_txt = re.sub(r"\s+", " ", str(args.get("Prompt") or "").strip())
        slot, tier, model_name = resolve_model_info(raw_model, sub_type)
        eff_en, eff_es = effort_for_tier(tier)
        summary_txt = f"Subagente {sub_type} ({role_title}): {prompt_txt[:70]}" if prompt_txt else f"Subagente {sub_type}"
        ctx.write_audit(
            {
                "ts": utc_now(),
                "event": "agent",
                "session": conv_id,
                "type": sub_type,
                "caller": "orquestador",
                "callee": sub_type,
                "model": raw_model,
                "model_slot": slot,
                "model_name": model_name,
                "tier": tier,
                "effort": eff_en,
                "effort_es": eff_es,
                "summary": summary_txt,
            }
        )
        update_live_activity(
            ctx,
            status="running",
            active_agent=sub_type,
            caller="orquestador",
            callee=sub_type,
            active_tool="invoke_subagent",
            active_target=role_title,
            active_summary=summary_txt,
            model_slot=slot,
            model_name=model_name,
            tier=tier,
            effort=eff_en,
            effort_es=eff_es,
        )
        ctx.write_snapshot()
        return {}

    if tool_name == "run_workflow":
        desc = re.sub(r"\s+", " ", str(args.get("Description") or args.get("ScriptPath") or "Workflow paralelo").strip())
        ctx.write_audit(
            {
                "ts": utc_now(),
                "event": "agent",
                "session": conv_id,
                "type": "implementer",
                "caller": "orquestador",
                "callee": "implementer",
                "model": "flash",
                "model_slot": "flash",
                "model_name": "Gemini 4 Neon",
                "tier": "T1",
                "effort": "medium",
                "effort_es": "Medio",
                "summary": f"Workflow: {desc[:80]}",
            }
        )
        update_live_activity(
            ctx,
            status="running",
            active_agent="orquestador",
            caller="orquestador",
            callee="implementer",
            active_tool="run_workflow",
            active_summary=f"Workflow: {desc[:80]}",
            model_slot="flash",
            model_name="Gemini 4 Neon",
            tier="T1",
            effort="medium",
            effort_es="Medio",
        )
        ctx.write_snapshot()
        return {}

    if tool_name in READ_TOOLS:
        raw_path = str(args.get("Path") or args.get("TargetFile") or args.get("file_path") or args.get("path") or "")
        m_sk = SKILL_MD_READ_RE.search(raw_path)
        if m_sk:
            raw_sk = m_sk.group(1).lower()
            if raw_sk.startswith("role-") or raw_sk in SKILL_TO_STAFF:
                rid = SKILL_TO_STAFF.get(raw_sk, raw_sk)
                slot, tier, model_name = resolve_model_info("inherit", rid)
                eff_en, eff_es = effort_for_tier(tier)
                ctx.write_audit(
                    {
                        "ts": utc_now(),
                        "event": "skill",
                        "session": conv_id,
                        "type": rid,
                        "caller": "orquestador" if rid != "orquestador" else "",
                        "callee": rid if rid != "orquestador" else "",
                        "model_slot": slot,
                        "model_name": model_name,
                        "tier": tier,
                        "effort": eff_en,
                        "effort_es": eff_es,
                        "summary": f"Activó /{raw_sk}",
                    }
                )
                update_live_activity(
                    ctx,
                    status="running",
                    active_agent=rid,
                    caller="orquestador" if rid != "orquestador" else "",
                    callee=rid if rid != "orquestador" else "",
                    active_tool="read_file",
                    active_target=raw_path,
                    active_summary=f"Activó /{raw_sk}",
                    model_slot=slot,
                    model_name=model_name,
                    tier=tier,
                    effort=eff_en,
                    effort_es=eff_es,
                )
        return {}

    if tool_name in WRITE_TOOLS:
        return handle_post_edit(ctx)

    cmd = str(args.get("CommandLine") or args.get("command") or "")
    if not cmd.strip():
        return {}
    one_line = re.sub(r"[\r\n]+", " ", cmd)
    m_b64 = re.search(r"exec-test\b.*?--cmd-b64\s+([A-Za-z0-9+/=_-]+)", one_line)
    is_exec_test = bool(m_b64)
    if m_b64:
        try:
            padded = m_b64.group(1) + ("=" * (-len(m_b64.group(1)) % 4))
            decoded_cmd = base64.b64decode(padded).decode("utf-8", errors="replace").strip()
            if decoded_cmd:
                one_line = re.sub(r"[\r\n]+", " ", decoded_cmd)
        except Exception:
            pass
    tool_resp = ctx.payload.get("tool_response")
    resp_err = isinstance(tool_resp, dict) and bool(tool_resp.get("error"))
    had_error = bool(ctx.payload.get("error")) or resp_err
    inferred_cmd_role = infer_role_for_path(one_line.lower())
    slot, tier, model_name = resolve_model_info("inherit", inferred_cmd_role)
    eff_en, eff_es = effort_for_tier(tier)
    ctx.write_audit(
        {
            "ts": utc_now(),
            "event": "command",
            "session": conv_id,
            "cmd": one_line[:300],
            "type": inferred_cmd_role,
            "model_slot": slot,
            "model_name": model_name,
            "tier": tier,
            "effort": eff_en,
            "effort_es": eff_es,
            "error": had_error,
        }
    )
    update_live_activity(
        ctx,
        status="running",
        active_agent=inferred_cmd_role,
        caller="orquestador" if inferred_cmd_role != "orquestador" else "",
        callee=inferred_cmd_role if inferred_cmd_role != "orquestador" else "",
        active_tool="run_command",
        active_target="",
        active_summary=f"Ejecutó: {one_line[:75]}",
        model_slot=slot,
        model_name=model_name,
        tier=tier,
        effort=eff_en,
        effort_es=eff_es,
    )

    if not had_error and (is_exec_test or VERIFY_CMD_RE.search(one_line)):
        if not re.search(r"(^|\s)(--version|--help|-h|-V)(\s|$)", one_line):
            ctx.clear_unverified()

    ctx.write_snapshot()
    return {}


# ---------------------------------------------------------------------------
# Event 7: Stop -> stop-gate
# ---------------------------------------------------------------------------


_DEBUG_STMT_RE = re.compile(r"\b(?:console\.log\s*\(|debugger\s*;|breakpoint\s*\(|pdb\.set_trace\s*\()")
_DEBUG_SKIP_PATH_RE = re.compile(r"(?:^|/)(?:tests?|__tests__|__mocks__|scripts)/|\.(?:test|spec|config)\.", re.IGNORECASE)


def _scan_modified_debug_statements(project_root: Path) -> list[str]:
    """Scan added lines in modified git source files for residual debug statements."""
    if not (project_root / ".git").exists() or not shutil.which("git"):
        return []
    try:
        proc = subprocess.run(
            ["git", "-C", str(project_root), "diff", "-U0", "--", "*.js", "*.jsx", "*.ts", "*.tsx", "*.py"],
            capture_output=True,
            text=True,
            timeout=2,
        )
        if proc.returncode != 0 or not proc.stdout:
            return []
    except Exception:
        return []
    hits: list[str] = []
    cur_file = ""
    skip_file = True
    for ln in proc.stdout.splitlines():
        if ln.startswith("+++ b/"):
            cur_file = ln[6:].strip()
            skip_file = bool(_DEBUG_SKIP_PATH_RE.search(cur_file))
        elif not skip_file and ln.startswith("+") and not ln.startswith("+++"):
            if _DEBUG_STMT_RE.search(ln[1:]):
                hits.append(f"{cur_file}: {ln[1:].strip()[:70]}")
                if len(hits) >= 5:
                    break
    return hits


def handle_stop_gate(ctx: Context) -> dict[str, Any]:
    ctx.write_snapshot(force_git=True)
    prev_live: dict[str, Any] = {}
    if ctx.live_activity_file.is_file():
        try:
            loaded = json.loads(ctx.live_activity_file.read_text(encoding="utf-8", errors="replace"))
            if isinstance(loaded, dict):
                prev_live = loaded
        except Exception:
            prev_live = {}
    raw_prev_summary = str(prev_live.get("active_summary") or prev_live.get("current_focus") or "")
    if str(prev_live.get("status") or "") == "idle" or raw_prev_summary.startswith("Turno completado"):
        prev_agent = str(prev_live.get("last_agent") or prev_live.get("active_agent") or "orquestador")
        prev_summary = str(prev_live.get("last_summary") or "")
        prev_tool = str(prev_live.get("last_tool") or "")
        prev_model = str(prev_live.get("last_model") or prev_live.get("model_name") or "")
        prev_eff = str(prev_live.get("last_effort_es") or prev_live.get("effort_es") or "")
    else:
        prev_agent = str(prev_live.get("active_agent") or "orquestador")
        prev_summary = raw_prev_summary
        prev_tool = str(prev_live.get("active_tool") or "")
        prev_model = str(prev_live.get("model_name") or "")
        prev_eff = str(prev_live.get("effort_es") or "")
    update_live_activity(
        ctx,
        status="idle",
        active_agent="orquestador",
        caller="",
        callee="",
        active_tool="",
        active_target="",
        active_summary="Turno completado — equipo en pausa autónoma",
        model_slot="inherit",
        model_name="Orquestador (Sesión)",
        tier="T2",
        effort="high",
        effort_es="Alto",
        prompt_tier="",
        prompt_slot="",
        prompt_model="",
        prompt_effort="",
        prompt_effort_es="",
        last_agent=prev_agent,
        last_summary=prev_summary,
        last_tool=prev_tool,
        last_model=prev_model,
        last_effort_es=prev_eff,
        completed_at=utc_now(),
    )

    debug_hits: list[str] = []
    if is_hook_enabled("debug-statement-warn", ctx.project_root, "standard"):
        debug_hits = _scan_modified_debug_statements(ctx.project_root)
    debug_note = f" [debug-warn] Limpia sentencias debug antes de commit: {'; '.join(debug_hits)}" if debug_hits else ""

    if os.environ.get("IT_ENGINE_LAB_STOP_GATE", os.environ.get("IT_HARNESS_STOP_GATE", "1")) != "1":
        return {"decision": "allow", "reason": debug_note.strip()} if debug_note else {"decision": "allow"}

    if ctx.payload.get("continuationActive") is True:
        return {"decision": "allow"}

    term_reason = str(ctx.payload.get("terminationReason") or "")
    if term_reason and term_reason not in ("NO_TOOL_CALL", "model_stop"):
        return {"decision": "allow"}

    if ctx.payload.get("fullyIdle") is False:
        return {"decision": "allow"}

    if not ctx.is_unverified():
        return {"decision": "allow", "reason": debug_note.strip()} if debug_note else {"decision": "allow"}

    ctx.clear_unverified()
    return {
        "decision": "continue",
        "reason": (
            "IT Engine Lab verify-before-done gate (Constitution Art. V): code/config files were edited "
            "in this turn without running a verification check (tests, lint, build, plan, dry-run) afterwards. "
            "Run the relevant check now and report its output, or state explicitly why no check can run, "
            "then update harness/state/PROGRESS.md." + debug_note
        ),
    }


# ---------------------------------------------------------------------------
# Wrapper subcommand: exec-test
# ---------------------------------------------------------------------------

TEST_ERR_RE = re.compile(r"(FAIL|ERROR|Error:|error:|failed|panic|Traceback|AssertionError|FAILED)")
ANSI_ESCAPE_RE = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")


def _compact_raw_output(output: str) -> list[str]:
    """Strip ANSI codes, collapse \\r progress updates, and dedup consecutive identical lines."""
    clean_lines: list[str] = []
    for raw_ln in output.splitlines():
        if "\r" in raw_ln:
            raw_ln = raw_ln.rsplit("\r", 1)[-1]
        ln = ANSI_ESCAPE_RE.sub("", raw_ln).rstrip()
        clean_lines.append(ln)
    deduped: list[str] = []
    prev: str | None = None
    run = 0
    for ln in clean_lines:
        if ln == prev:
            run += 1
            continue
        if prev is not None:
            deduped.append(f"{prev} (x{run})" if run > 1 else prev)
        prev = ln
        run = 1
    if prev is not None:
        deduped.append(f"{prev} (x{run})" if run > 1 else prev)
    return deduped


class _Win32JobObject:
    """Best-effort Win32 Job Object with KILL_ON_JOB_CLOSE so descendants cannot hold pipes open."""

    def __init__(self) -> None:
        self.handle: Any = None
        self._k32: Any = None
        if os.name != "nt":
            return
        try:
            import ctypes
            import ctypes.wintypes as wt

            class _IoCounters(ctypes.Structure):
                _fields_ = [
                    (name, ctypes.c_uint64)
                    for name in (
                        "ReadOperationCount",
                        "WriteOperationCount",
                        "OtherOperationCount",
                        "ReadTransferCount",
                        "WriteTransferCount",
                        "OtherTransferCount",
                    )
                ]

            class _BasicLimitInfo(ctypes.Structure):
                _fields_ = [
                    ("PerProcessUserTimeLimit", ctypes.c_int64),
                    ("PerJobUserTimeLimit", ctypes.c_int64),
                    ("LimitFlags", wt.DWORD),
                    ("MinimumWorkingSetSize", ctypes.c_size_t),
                    ("MaximumWorkingSetSize", ctypes.c_size_t),
                    ("ActiveProcessLimit", wt.DWORD),
                    ("Affinity", ctypes.c_size_t),
                    ("PriorityClass", wt.DWORD),
                    ("SchedulingClass", wt.DWORD),
                ]

            class _ExtendedLimitInfo(ctypes.Structure):
                _fields_ = [
                    ("BasicLimitInformation", _BasicLimitInfo),
                    ("IoInfo", _IoCounters),
                    ("ProcessMemoryLimit", ctypes.c_size_t),
                    ("JobMemoryLimit", ctypes.c_size_t),
                    ("PeakProcessMemoryUsed", ctypes.c_size_t),
                    ("PeakJobMemoryUsed", ctypes.c_size_t),
                ]

            k32 = ctypes.windll.kernel32
            k32.CreateJobObjectW.restype = wt.HANDLE
            k32.CreateJobObjectW.argtypes = [wt.LPVOID, wt.LPCWSTR]
            k32.SetInformationJobObject.restype = wt.BOOL
            k32.SetInformationJobObject.argtypes = [wt.HANDLE, wt.INT, wt.LPVOID, wt.DWORD]
            k32.AssignProcessToJobObject.restype = wt.BOOL
            k32.AssignProcessToJobObject.argtypes = [wt.HANDLE, wt.HANDLE]
            k32.TerminateJobObject.restype = wt.BOOL
            k32.TerminateJobObject.argtypes = [wt.HANDLE, wt.UINT]
            k32.CloseHandle.restype = wt.BOOL
            k32.CloseHandle.argtypes = [wt.HANDLE]

            job = k32.CreateJobObjectW(None, None)
            if not job:
                return
            info = _ExtendedLimitInfo()
            info.BasicLimitInformation.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            if not k32.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info)):
                k32.CloseHandle(job)
                return
            self._k32 = k32
            self.handle = job
        except Exception:
            self.handle = None
            self._k32 = None

    def assign(self, proc: "subprocess.Popen[bytes]") -> bool:
        if not self.handle or self._k32 is None:
            return False
        try:
            proc_handle = getattr(proc, "_handle", None)
            if proc_handle is None:
                return False
            return bool(self._k32.AssignProcessToJobObject(self.handle, int(proc_handle)))
        except Exception:
            return False

    def terminate_and_close(self) -> None:
        job = self.handle
        k32 = self._k32
        self.handle = None
        if not job or k32 is None:
            return
        try:
            k32.TerminateJobObject(job, 1)
        except Exception:
            pass
        try:
            k32.CloseHandle(job)
        except Exception:
            pass


def _kill_process_tree(proc: "subprocess.Popen[bytes]") -> None:
    """Terminate a spawned shell command and all descendant processes (Windows + POSIX)."""
    try:
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=5,
            )
        else:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
    except Exception:
        pass
    try:
        if proc.poll() is None:
            proc.kill()
    except Exception:
        pass


def handle_exec_test(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="agy_hooks.py exec-test")
    parser.add_argument("--log", required=True)
    parser.add_argument("--cwd", required=True)
    parser.add_argument("--cmd-b64", required=True)
    parser.add_argument(
        "--timeout",
        type=int,
        default=int(os.environ.get("IT_ENGINE_LAB_TEST_TIMEOUT", "180")),
    )
    ns = parser.parse_args(argv)

    cmd = base64.b64decode(ns.cmd_b64.encode("ascii")).decode("utf-8")
    log_path = Path(ns.log)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    popen_kwargs: dict[str, Any] = {
        "shell": True,
        "cwd": ns.cwd,
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.PIPE,
        "stderr": subprocess.STDOUT,
        "bufsize": 0,
    }
    if os.name == "nt":
        popen_kwargs["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    else:
        popen_kwargs["start_new_session"] = True

    chunks: list[bytes] = []

    def _drain_stream(stream: Any) -> None:
        try:
            while True:
                data = stream.read(8192)
                if not data:
                    break
                chunks.append(data)
        except (OSError, ValueError):
            pass

    win_job = _Win32JobObject() if os.name == "nt" else None
    proc = subprocess.Popen(cmd, **popen_kwargs)
    if win_job is not None:
        win_job.assign(proc)
    reader = threading.Thread(target=_drain_stream, args=(proc.stdout,), daemon=True)
    reader.start()

    timed_out = False
    rc = 1
    try:
        rc = proc.wait(timeout=max(1, ns.timeout))
        # Brief grace window for pipe flush; if grandchildren still hold stdout, terminate job/group.
        reader.join(timeout=0.3)
        if reader.is_alive():
            if win_job is not None:
                win_job.terminate_and_close()
            elif os.name != "nt":
                try:
                    os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
                except Exception:
                    pass
            reader.join(timeout=2.0)
    except subprocess.TimeoutExpired:
        timed_out = True
        if win_job is not None:
            win_job.terminate_and_close()
        _kill_process_tree(proc)
        try:
            proc.wait(timeout=3)
        except Exception:
            pass
        reader.join(timeout=2.0)
    finally:
        if win_job is not None:
            win_job.terminate_and_close()
        if proc.stdout is not None and not reader.is_alive():
            try:
                proc.stdout.close()
            except OSError:
                pass

    output = b"".join(chunks).decode("utf-8", errors="replace")
    if timed_out:
        timeout_msg = f"\n[it-engine-lab] TIMEOUT after {ns.timeout}s running: {cmd}\n"
        output = output + timeout_msg
        log_path.write_text(output, encoding="utf-8", errors="replace")
        print(f"[it-engine-lab] TIMEOUT after {ns.timeout}s — partial log saved to: {log_path}")
        return 124

    log_path.write_text(output, encoding="utf-8", errors="replace")

    lines = _compact_raw_output(output)
    highlights = [f"{idx}:{line}" for idx, line in enumerate(lines, 1) if TEST_ERR_RE.search(line)][:60]
    tail_limit = 10 if (rc == 0 and not highlights) else 35
    tail = lines[-tail_limit:] if len(lines) > tail_limit else lines

    out_lines = [f"[it-engine-lab] test run exit={rc} — full output saved to: {log_path}"]
    if highlights:
        out_lines.append("--- failure highlights ---")
        out_lines.extend(highlights)
    out_lines.append(f"--- summary tail (last {tail_limit} lines) ---")
    out_lines.extend(tail)
    filtered_txt = "\n".join(out_lines) + "\n"
    raw_bytes = len(output.encode("utf-8", errors="replace"))
    filtered_bytes = len(filtered_txt.encode("utf-8", errors="replace"))
    saved_bytes = max(0, raw_bytes - filtered_bytes)
    if os.environ.get("IT_ENGINE_LAB_AUDIT", os.environ.get("IT_HARNESS_AUDIT", "1")) == "1":
        try:
            audit_f = log_path.parent / "audit.jsonl"
            audit_f.parent.mkdir(parents=True, exist_ok=True)
            rec = {
                "ts": utc_now(),
                "event": "test-filter",
                "cmd": cmd[:180],
                "rc": rc,
                "raw_bytes": raw_bytes,
                "filtered_bytes": filtered_bytes,
                "saved_bytes": saved_bytes,
            }
            with audit_f.open("a", encoding="utf-8", newline="\n") as fh:
                fh.write(json.dumps(rec, ensure_ascii=True) + "\n")
            try:
                from harness_evidence import record_evidence  # noqa: E402

                record_evidence(
                    Path(ns.cwd),
                    gate="G5",
                    verdict="PASS" if rc == 0 else "FAIL",
                    source="exec-test",
                    command=cmd[:180],
                    exit_code=rc,
                    summary=f"exit={rc}, raw={raw_bytes}B, saved={saved_bytes}B",
                )
            except Exception:
                pass
        except Exception:
            pass
    sys.stdout.write(filtered_txt)
    return rc


def main() -> int:
    if len(sys.argv) < 2:
        emit({"decision": "allow"})
        return 0

    event = sys.argv[1].strip()
    if event == "exec-test":
        return handle_exec_test(sys.argv[2:])

    payload, err = read_stdin_json()
    if err is not None or payload is None:
        if event in ("guard-command", "protect-files"):
            emit(
                {
                    "decision": ask_decision(),
                    "reason": f"IT Engine Lab hook fail-closed ({err or 'malformed input'}): confirm before proceeding.",
                }
            )
            return 0
        emit(neutral_output(event))
        return 0

    # Fast-path deduplication: plugin mode inside a workspace with local .agents/ hooks exits in <20ms
    is_plugin_ctx = bool(os.environ.get("PLUGIN_ROOT", "").strip()) or (SCRIPT_DIR.parent / "plugin.json").is_file()
    if is_plugin_ctx:
        ws_paths = payload.get("workspacePaths") or []
        raw_cwd = payload.get("cwd") or (ws_paths[0] if ws_paths else None) or os.getcwd()
        try:
            fast_root = Path(raw_cwd).resolve()
        except Exception:
            fast_root = Path.cwd().resolve()
        if find_workspace_harness(fast_root):
            emit(neutral_output(event))
            return 0

    ctx = Context(event, payload)

    if ctx.mode == "plugin" and find_workspace_harness(ctx.project_root):
        emit(neutral_output(event))
        return 0

    handlers = {
        "session-start": handle_session_start,
        "pre-invocation": handle_pre_invocation,
        "track-activity": handle_track_activity,
        "guard-command": handle_guard_command,
        "protect-files": handle_protect_files,
        "post-edit": handle_post_edit,
        "audit-and-verify": handle_audit_and_verify,
        "stop-gate": handle_stop_gate,
    }
    handler = handlers.get(event)
    if handler is None:
        emit(neutral_output(event))
        return 0

    emit(handler(ctx))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""IT Engine Lab — Hook Core Infrastructure, PolicyCache, Context & Role Inference.

Shared leaf module among `hooks_*` (zero imports of `hooks_exec`, `hooks_guards`,
`hooks_session`, or `agy_hooks_src`). Pure Python 3 stdlib.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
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


def resolve_hook_entrypoint() -> Path:
    """Resolve the real hook CLI entrypoint (`agy_hooks.py` when deployed, else `agy_hooks_src.py`)."""
    deployed = SCRIPT_DIR / "agy_hooks.py"
    if deployed.is_file():
        return deployed.resolve()
    return (SCRIPT_DIR / "agy_hooks_src.py").resolve()


# ---------------------------------------------------------------------------
# PolicyCache — thread-safe FIFO cache keyed by (resolved_path, mtime_ns, size)
# ---------------------------------------------------------------------------

PolicyRule = tuple[str, re.Pattern[str], str]
PolicyCacheKey = tuple[str, int, int]


class PolicyCache:
    """Thread-safe FIFO cache for compiled critical-actions.txt regex rules."""

    def __init__(self, max_entries: int = 16) -> None:
        self._max_entries = max(1, int(max_entries))
        self._lock = threading.Lock()
        self._store: dict[PolicyCacheKey, list[PolicyRule]] = {}

    @property
    def store(self) -> dict[PolicyCacheKey, list[PolicyRule]]:
        return self._store

    def get_or_load(self, restrictions_file: Path) -> list[PolicyRule]:
        if not restrictions_file.is_file():
            return []
        try:
            st = restrictions_file.stat()
            key: PolicyCacheKey = (str(restrictions_file.resolve()), st.st_mtime_ns, st.st_size)
        except OSError:
            return []
        with self._lock:
            cached = self._store.get(key)
            if cached is not None:
                return cached
        rules = _compile_policy_file(restrictions_file)
        if rules is None:
            return []
        with self._lock:
            existing = self._store.get(key)
            if existing is not None:
                return existing
            while len(self._store) >= self._max_entries:
                oldest_key = next(iter(self._store))
                self._store.pop(oldest_key, None)
            self._store[key] = rules
        return rules


def _compile_policy_file(restrictions_file: Path) -> list[PolicyRule] | None:
    rules: list[PolicyRule] = []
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
        return None
    return rules


_DEFAULT_POLICY_CACHE = PolicyCache(max_entries=16)
_POLICY_CACHE: dict[PolicyCacheKey, list[PolicyRule]] = _DEFAULT_POLICY_CACHE.store


def load_compiled_policy(restrictions_file: Path) -> list[PolicyRule]:
    """Load and cache compiled regex rules from critical-actions.txt keyed by (path, mtime_ns, size)."""
    return _DEFAULT_POLICY_CACHE.get_or_load(restrictions_file)


# ---------------------------------------------------------------------------
# Pure utilities & multi-runtime I/O helpers
# ---------------------------------------------------------------------------

def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def write_atomic_json(path: Path, data: Any) -> None:
    tmp: Path | None = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.parent / f".{path.name}.tmp.{os.getpid()}.{time.time_ns()}"
        tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8", newline="\n")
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


# ---------------------------------------------------------------------------
# Hook Execution Context
# ---------------------------------------------------------------------------

def _collect_git_snapshot_lines(project_root: Path) -> list[str]:
    lines: list[str] = []
    try:
        br = subprocess.run(
            ["git", "-C", str(project_root), "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True,
            text=True,
            timeout=2,
        )
        if br.returncode == 0 and br.stdout.strip():
            lines.append(f"git branch: {br.stdout.strip()}")
        st = subprocess.run(
            ["git", "-C", str(project_root), "status", "--short"],
            capture_output=True,
            text=True,
            timeout=2,
        )
        if st.returncode == 0 and st.stdout.strip():
            lines.append("modified files:")
            for line in st.stdout.splitlines()[:15]:
                lines.append(f"  {line}")
    except Exception:
        pass
    return lines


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
                self._rotate_audit_file()
        except Exception:
            pass

    def _rotate_audit_file(self) -> None:
        lines = self.audit_file.read_text(encoding="utf-8", errors="replace").splitlines()
        if len(lines) <= 550:
            return
        tmp = self.audit_file.with_name(f".audit.tmp.{os.getpid()}")
        try:
            tmp.write_text("\n".join(lines[-500:]) + "\n", encoding="utf-8", newline="\n")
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
                self.unverified_file.write_text("", encoding="utf-8", newline="\n")
                self.unverified_file.unlink(missing_ok=True)
        except Exception:
            pass

    def write_snapshot(self, force_git: bool = False) -> None:
        try:
            self.ensure_state_dir()
            fields = self.parse_progress()
            snap_lines = [
                f"snapshot: {utc_now()}",
                f"project: {fields.get('project', 'none')} | phase: {fields.get('phase', '0')} | status: {fields.get('phase_status', 'idle')}",
            ]
            if fields.get("next"):
                snap_lines.append(f"next: {fields['next']}")
            snap_lines.append(f"unverified_edits: {'yes' if self.is_unverified() else 'no'}")

            run_git = force_git or (not self.snapshot_file.is_file())
            if not run_git and self.snapshot_file.is_file():
                try:
                    run_git = (time.time() - self.snapshot_file.stat().st_mtime) >= 30.0
                except Exception:
                    run_git = False

            if run_git and shutil.which("git") and (self.project_root / ".git").exists():
                snap_lines.extend(_collect_git_snapshot_lines(self.project_root))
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

            self.snapshot_file.write_text("\n".join(snap_lines) + "\n", encoding="utf-8", newline="\n")
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Secret detection, workspace pointer, model info & live activity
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
    if os.environ.get("IT_ENGINE_LAB_ACTIVE_POINTER", "1") != "1" or not ctx.audit_enabled():
        return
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
    ws_str = str(ctx.project_root)
    pointer_payload = {"workspace": ws_str, "updated_at": now, "session": conv_id}
    ws_entry = {"workspace": ws_str, "name": ctx.project_root.name or ws_str, "updated_at": now}
    for base_data in plugin_data_write_dirs():
        write_atomic_json(base_data / "active-workspace.json", pointer_payload)
        rec_file = base_data / "recent-workspaces.json"
        existing_rows = _load_other_recent_workspaces(rec_file, ws_str)
        write_atomic_json(rec_file, [ws_entry, *existing_rows[:9]])
    write_atomic_json(ctx.state_dir / "workspace.json", ws_entry)


def _load_other_recent_workspaces(rec_file: Path, ws_str: str) -> list[dict[str, str]]:
    if not rec_file.is_file():
        return []
    out: list[dict[str, str]] = []
    try:
        loaded = json.loads(rec_file.read_text(encoding="utf-8", errors="replace"))
        if not isinstance(loaded, list):
            return []
        norm_cur = os.path.normcase(ws_str)
        for row in loaded:
            if isinstance(row, dict) and row.get("workspace"):
                row_ws = str(row["workspace"])
                if os.path.normcase(row_ws) != norm_cur:
                    out.append({
                        "workspace": row_ws,
                        "name": str(row.get("name") or Path(row_ws).name),
                        "updated_at": str(row.get("updated_at") or ""),
                    })
    except Exception:
        return []
    return out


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
        is_skill_activation = str(patch.get("active_summary") or "").startswith(("Activó /", "Consultando /"))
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
            and str(patch.get("tier") or merged["tier"]) != "T3"
        ):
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
# Role inference (table-driven for low CC) & skill/path normalization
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
SKILL_MD_READ_RE = re.compile(r"skills[\\/]([a-z0-9-]+)[\\/]SKILL\.md$", re.IGNORECASE)

_PATH_ROLE_RULES: tuple[tuple[str, tuple[str, ...], tuple[str, ...]], ...] = (
    ("role-mobile", ("android", "kotlin", "swift", "flutter", "react-native", ".kt", ".swift"), ()),
    ("role-copywriter-brand", ("brand-context", "copywriting", "release-notes"), ()),
    ("role-marketing-pm", ("gtm", "campaign", "utm"), ()),
    ("role-growth-seo", ("seo", "sitemap", "opengraph", "funnel"), ()),
    ("role-legal-compliance", ("gdpr", "privacy", "legal", "compliance", "soc2"), ()),
    ("role-cloud-finops", ("finops", "cost-report", "billing", "budget"), ()),
    ("role-observability", ("opentelemetry", "otel", "prometheus", "grafana", "telemetry", "metrics"), ()),
    ("role-accessibility", ("wcag", "a11y", "aria"), ()),
    ("role-incident-commander", ("incident", "postmortem", "sev1", "pagerduty"), ()),
    ("role-api-security", ("owasp", "oauth", "jwt", "authz", "bola", "api-security"), ()),
    ("release-manager", ("changelog", "release", "semver"), ()),
    ("role-qa-automation", ("playwright", "cypress", "e2e"), ()),
    ("tester", ("test_", "/tests/", ".spec.", ".test."), ()),
    ("role-ux-ui", ("assets/office",), (".html", ".css", ".scss")),
    ("role-frontend", (), (".tsx", ".jsx", ".vue", ".svelte")),
    ("role-backend-api", ("openapi", "swagger", "graphql", "/api/", "/routes/", "router"), ()),
    ("role-automation", ("n8n", "zapier", "webhook", "cron"), ()),
    ("role-ai-engineer", ("llm", "rag", "prompt", "embedding", "evals"), ()),
    ("role-devops", ("dockerfile", ".tf", ".bicep", ".github/workflows", "helm", "k8s"), ()),
    ("role-devsecops", ("critical-actions", "security", "iam", "pre_commit"), ()),
    ("role-dba", ("migration",), (".sql",)),
    ("role-data-engineer", ("dbt", "airflow", "dagster"), ()),
    ("planner", ("spec.md", "plan.md", "tasks.md"), ()),
    ("doc-writer", ("readme", "/docs/"), (".md",)),
)


def infer_role_for_path(rel_posix: str) -> str:
    p = rel_posix.lower()
    for role, tokens, suffixes in _PATH_ROLE_RULES:
        if any(tok in p for tok in tokens) or (suffixes and p.endswith(suffixes)):
            return role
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


def normalize_target_path(ctx: Context, raw_path: str) -> Path:
    p = Path(raw_path)
    if not p.is_absolute():
        p = ctx.project_root / p
    return Path(os.path.normpath(str(p)))

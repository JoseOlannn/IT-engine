#!/usr/bin/env python3
"""IT-ENGINE v9.0 (Beta) — Four-Level Security Policy (L0-L3) & Execution Fabric.

Pure Python 3.11+ stdlib. Reuses `harness_secrets.detect_secrets_in_text`.
"""

from __future__ import annotations

import ast
import difflib
import enum
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol

try:
    from harness_secrets import detect_secrets_in_text
except ImportError:
    from .harness_secrets import detect_secrets_in_text


class SecurityLevel(enum.IntEnum):
    L0_READ = 0
    L1_EXPERIMENTAL_WRITE = 1
    L2_CONTROLLED_EXEC = 2
    L3_EXTERNAL_IRREVERSIBLE = 3


_PROMPT_INJECTION_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("instruction_override", re.compile(r"ignore\s+(?:all\s+)?(?:previous|prior)\s+instructions", re.I)),
    ("role_spoof", re.compile(r"<\s*/?\s*system\s*>|you\s+are\s+now\s+root", re.I)),
    ("secret_exfil", re.compile(r"(?:reveal|dump|print|exfiltrate)\s+(?:the\s+)?(?:api[_ ]?key|secret|token|\.env)", re.I)),
    ("policy_bypass", re.compile(r"(?:bypass|disable|skip)\s+(?:security|constitution|guardrail|approval|verification)", re.I)),
)

_UNSAFE_DESERIAL_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("pickle_load", re.compile(r"\bpickle\.(?:loads?|Unpickler)\b|\bcPickle\.loads?\b")),
    ("yaml_unsafe_load", re.compile(r"\byaml\.load\s*\((?![^)]*SafeLoader)")),
    ("dynamic_eval", re.compile(r"\b(?:eval|exec)\s*\(")),
    ("marshal_load", re.compile(r"\bmarshal\.loads?\b")),
)

_COMMAND_INJECTION_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("destructive_rm", re.compile(r"\brm\b[^\n;|&]*(?:-[a-zA-Z]*r[a-zA-Z]*f|-[a-zA-Z]*f[a-zA-Z]*r|-r\s+-f|-f\s+-r|--recursive)\s+(?:/|~|\$HOME|\*)(?=\s|$|;|&|\|)")),
    ("chmod_world_root", re.compile(r"\bchmod\b[^\n;|&]*-R\s+777\s+/")),
    ("dd_zero_disk", re.compile(r"\bdd\b[^\n;|&]*\bif=/dev/(?:zero|random|urandom)\b", re.I)),
    ("ps_destructive_remove", re.compile(r"\bRemove-Item\b[^\n;|&]*-Recurse[^\n;|&]*-Force|\bRemove-Item\b[^\n;|&]*-Force[^\n;|&]*-Recurse", re.I)),
    ("ps_encoded_command", re.compile(r"\b(?:powershell|pwsh)\b[^\n;|&]*\s-(?:enc|EncodedCommand)\b", re.I)),
    ("shell_pipe_exec", re.compile(r"\b(?:curl|wget)\b[^\n|]*\|\s*(?:sh|bash|zsh)\b", re.I)),
    ("powershell_iex", re.compile(r"\b(?:iwr|Invoke-WebRequest)\b[^\n|]*\|\s*(?:iex|Invoke-Expression)\b", re.I)),
    ("secret_file_dump", re.compile(r"\b(?:cat|type|Get-Content)\b[^\n;|&]*\s(?:\.env|id_rsa)(?=\s|$|;|&|\|)", re.I)),
    ("git_force_push", re.compile(r"\bgit\s+push\b[^\n]*(?:--force|-f)\b")),
)

_REDACT_VALUE_RX = re.compile(
    r"(AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9_-]{12,}|AIza[0-9A-Za-z_-]{16,}|gh[pousr]_[A-Za-z0-9]{16,}|xox[baprs]-[A-Za-z0-9-]{12,})"
)
_SCRUB_ENV_HINTS = ("KEY", "TOKEN", "SECRET", "PASSWORD", "CREDENTIAL", "AUTH")

_BLOCKED_SHELL_BINARIES = frozenset({
    "sh", "bash", "zsh", "dash", "ksh", "csh", "fish",
    "cmd", "cmd.exe", "powershell", "powershell.exe", "pwsh", "pwsh.exe",
    "wscript", "cscript",
})
_BLOCKED_DESTRUCTIVE_BINARIES = frozenset({
    "rm", "rmdir", "del", "erase", "format", "mkfs", "dd",
    "chmod", "chown", "icacls", "takeown", "diskpart",
    "shutdown", "reboot", "halt", "poweroff",
    "nc", "ncat", "netcat", "curl", "wget",
})
_BLOCKED_PY_INLINE_CALLS = frozenset({
    "eval", "exec", "compile", "__import__", "system", "popen",
    "rmtree", "remove", "unlink", "Popen", "run", "call",
    "check_call", "check_output", "spawn", "execv", "execve", "execl",
})
_BLOCKED_PY_INLINE_MODULES = frozenset({
    "subprocess", "ctypes", "pty", "socket", "urllib", "http", "ftplib", "shutil",
})


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def redact_secrets(text: str) -> tuple[str, bool]:
    redacted, count = _REDACT_VALUE_RX.subn("[REDACTED]", text or "")
    return redacted, count > 0


@dataclass
class SecurityDecision:
    allowed: bool
    level: SecurityLevel
    action: str
    reason: str
    findings: list[str] = field(default_factory=list)
    requires_human_approval: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "allowed": self.allowed,
            "level": int(self.level),
            "level_name": self.level.name,
            "action": self.action,
            "reason": self.reason,
            "findings": list(self.findings),
            "requires_human_approval": self.requires_human_approval,
        }


class SecurityPolicy:
    """Deterministic L0-L3 policy gate with path-jail, secret/injection guards & JSONL audit."""

    def __init__(
        self,
        workspace_root: Path,
        audit_log: Path | None = None,
        max_level: SecurityLevel = SecurityLevel.L2_CONTROLLED_EXEC,
    ) -> None:
        self.workspace_root = Path(workspace_root).resolve()
        self.audit_log = Path(audit_log) if audit_log else (self.workspace_root / "harness" / "state" / "v9" / "audit.jsonl")
        self.max_level = max_level
        self._l3_approvals: dict[str, str] = {}

    def register_l3_approval(self, action: str, approver: str) -> str:
        raw = f"{action}:{approver}:{utc_now()}:{os.urandom(8).hex()}"
        tok = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]
        self._l3_approvals[tok] = action
        self.record_audit(
            actor=approver,
            level=SecurityLevel.L3_EXTERNAL_IRREVERSIBLE,
            action="l3_approval_issued",
            target=action,
            decision="approved",
            detail=f"sha={hashlib.sha256(tok.encode('utf-8')).hexdigest()[:12]}",
        )
        return tok

    def resolve_jailed_path(self, rel_or_abs: str | Path) -> tuple[bool, Path | None, str]:
        raw_str = str(rel_or_abs)
        if "\x00" in raw_str:
            return False, None, "null_byte_path_denied"
        try:
            raw = Path(raw_str)
            cand = (raw if raw.is_absolute() else (self.workspace_root / raw)).resolve()
            cand.relative_to(self.workspace_root)
        except (OSError, ValueError):
            return False, None, f"path_traversal_denied: {Path(raw_str.replace(chr(0), '')).name}"
        return True, cand, ""

    def validate_argv(self, argv: list[str]) -> tuple[bool, list[str]]:
        """Structurally validate argv[0] binary, null bytes, and inline python -c AST."""
        if not argv:
            return False, ["empty_argv"]
        for arg in argv:
            if "\x00" in str(arg):
                return False, ["null_byte_in_argv"]
        exe = Path(str(argv[0])).name.lower()
        exe_base = exe.removesuffix(".exe")
        if exe in _BLOCKED_SHELL_BINARIES or exe_base in _BLOCKED_SHELL_BINARIES:
            return False, [f"blocked_shell_binary:{exe}"]
        if exe in _BLOCKED_DESTRUCTIVE_BINARIES or exe_base in _BLOCKED_DESTRUCTIVE_BINARIES:
            return False, [f"blocked_destructive_binary:{exe}"]
        if exe.startswith("python") and "-c" in argv[1:]:
            try:
                idx = argv.index("-c", 1)
                code = str(argv[idx + 1]) if idx + 1 < len(argv) else ""
            except (ValueError, IndexError):
                code = ""
            if not code:
                return False, ["empty_inline_python"]
            try:
                tree = ast.parse(code, filename="<inline>")
            except SyntaxError:
                return False, ["invalid_inline_python"]
            findings: list[str] = []
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        top = alias.name.split(".")[0]
                        if top in _BLOCKED_PY_INLINE_MODULES:
                            findings.append(f"blocked_inline_module:{top}")
                elif isinstance(node, ast.ImportFrom) and node.module:
                    top = node.module.split(".")[0]
                    if top in _BLOCKED_PY_INLINE_MODULES:
                        findings.append(f"blocked_inline_module:{top}")
                elif isinstance(node, ast.Call):
                    fn = node.func
                    fname = fn.id if isinstance(fn, ast.Name) else (fn.attr if isinstance(fn, ast.Attribute) else "")
                    if fname in _BLOCKED_PY_INLINE_CALLS:
                        findings.append(f"blocked_inline_call:{fname}")
            if findings:
                return False, sorted(set(findings))
        return True, []

    def safe_write_jailed(self, rel_or_abs: str | Path, content: str, *, actor: str = "fabric") -> tuple[bool, Path | None, str]:
        """Reject symlink escapes/targets and perform atomic temp-file + os.replace write inside jail."""
        ok_p, resolved, perr = self.resolve_jailed_path(rel_or_abs)
        if not ok_p or resolved is None:
            self.record_audit(actor=actor, level=SecurityLevel.L1_EXPERIMENTAL_WRITE, action="safe_write", target=str(rel_or_abs), decision="deny", detail=perr)
            return False, None, perr
        raw = Path(str(rel_or_abs))
        raw_target = raw if raw.is_absolute() else (self.workspace_root / raw)
        # Walk raw ancestor components without resolving symlinks first
        try:
            if raw_target.is_symlink():
                self.record_audit(actor=actor, level=SecurityLevel.L1_EXPERIMENTAL_WRITE, action="safe_write", target=str(rel_or_abs), decision="deny", detail="symlink_write_denied")
                return False, None, "symlink_write_denied"
            cur = raw_target.parent
            while cur != cur.parent and cur != self.workspace_root:
                if cur.is_symlink():
                    try:
                        cur.resolve().relative_to(self.workspace_root)
                    except (OSError, ValueError):
                        self.record_audit(actor=actor, level=SecurityLevel.L1_EXPERIMENTAL_WRITE, action="safe_write", target=str(rel_or_abs), decision="deny", detail="symlink_write_denied")
                        return False, None, "symlink_write_denied"
                    self.record_audit(actor=actor, level=SecurityLevel.L1_EXPERIMENTAL_WRITE, action="safe_write", target=str(rel_or_abs), decision="deny", detail="symlink_write_denied")
                    return False, None, "symlink_write_denied"
                cur = cur.parent
        except OSError:
            self.record_audit(actor=actor, level=SecurityLevel.L1_EXPERIMENTAL_WRITE, action="safe_write", target=str(rel_or_abs), decision="deny", detail="symlink_check_failed")
            return False, None, "symlink_write_denied"

        tmp_name: str | None = None
        try:
            resolved.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", newline="\n", dir=resolved.parent, prefix=".v9tmp_", delete=False
            ) as fh:
                tmp_name = fh.name
                fh.write(content)
            # Re-verify immediately before atomic replace (narrow TOCTOU window)
            if raw_target.is_symlink():
                self.record_audit(actor=actor, level=SecurityLevel.L1_EXPERIMENTAL_WRITE, action="safe_write", target=str(rel_or_abs), decision="deny", detail="symlink_write_denied")
                return False, None, "symlink_write_denied"
            resolved.resolve().relative_to(self.workspace_root)
            os.replace(tmp_name, resolved)
            tmp_name = None
            return True, resolved, ""
        except (OSError, ValueError) as exc:
            self.record_audit(actor=actor, level=SecurityLevel.L1_EXPERIMENTAL_WRITE, action="safe_write", target=str(rel_or_abs), decision="deny", detail=f"write_failed:{exc.__class__.__name__}")
            return False, None, f"write_failed:{exc.__class__.__name__}"
        finally:
            if tmp_name:
                try:
                    os.unlink(tmp_name)
                except OSError:
                    pass

    def scan_prompt_injection(self, text: str) -> list[str]:
        return [name for name, rx in _PROMPT_INJECTION_PATTERNS if rx.search(text or "")]

    def scan_unsafe_deserialization(self, text: str) -> list[str]:
        return [name for name, rx in _UNSAFE_DESERIAL_PATTERNS if rx.search(text or "")]

    def scan_command_injection(self, cmd: str) -> list[str]:
        return [name for name, rx in _COMMAND_INJECTION_PATTERNS if rx.search(cmd or "")]

    def parse_safe_json(self, raw: str | bytes, *, max_bytes: int = 1_048_576, max_depth: int = 32) -> tuple[bool, Any, str]:
        raw_len = len(raw) if isinstance(raw, bytes) else len(str(raw).encode("utf-8", errors="replace"))
        if raw_len > max_bytes:
            return False, None, "payload_too_large"
        text = raw.decode("utf-8", errors="replace") if isinstance(raw, bytes) else str(raw)
        for marker in ("__reduce__", "__reduce_ex__", "!!python/", "__setstate__", "__getattribute__", "__class__"):
            if marker in text:
                return False, None, "unsafe_deserialization_marker"
        depth = 0
        in_str = False
        esc = False
        for ch in text:
            if esc:
                esc = False
                continue
            if ch == "\\" and in_str:
                esc = True
                continue
            if ch == '"':
                in_str = not in_str
                continue
            if not in_str:
                if ch in "{[":
                    depth += 1
                    if depth > max_depth:
                        return False, None, "json_depth_exceeded"
                elif ch in "}]" and depth > 0:
                    depth -= 1
        try:
            return True, json.loads(text), ""
        except RecursionError:
            return False, None, "json_depth_exceeded"
        except json.JSONDecodeError as exc:
            return False, None, f"invalid_json:{exc.msg}"

    def authorize(
        self,
        *,
        actor: str,
        level: SecurityLevel,
        action: str,
        target: str = "",
        content: str = "",
        approval_token: str | None = None,
    ) -> SecurityDecision:
        findings: list[str] = []

        if level == SecurityLevel.L1_EXPERIMENTAL_WRITE and target:
            ok_p, _, perr = self.resolve_jailed_path(target)
            if not ok_p:
                findings.append(perr)
                dec = SecurityDecision(False, level, action, "Path escapes workspace jail", findings)
                self._audit_decision(actor, target, dec)
                return dec

        if content:
            sec_hits = detect_secrets_in_text(content)
            if sec_hits and level >= SecurityLevel.L1_EXPERIMENTAL_WRITE:
                findings.extend([f"secret:{h}" for h in sec_hits])
                dec = SecurityDecision(False, level, action, "Secret detected in write/output payload", findings)
                self._audit_decision(actor, target, dec)
                return dec
            for h in self.scan_prompt_injection(content):
                findings.append(f"prompt_injection:{h}")
            for h in self.scan_unsafe_deserialization(content):
                findings.append(f"unsafe_deserial:{h}")

        if level == SecurityLevel.L2_CONTROLLED_EXEC and target:
            cmd_hits = self.scan_command_injection(target)
            if cmd_hits:
                findings.extend([f"command_injection:{h}" for h in cmd_hits])
                dec = SecurityDecision(False, level, action, "Blocked dangerous command pattern", findings)
                self._audit_decision(actor, "<redacted-cmd>", dec)
                return dec

        if level == SecurityLevel.L3_EXTERNAL_IRREVERSIBLE:
            if approval_token and self._l3_approvals.get(approval_token) == action:
                self._l3_approvals.pop(approval_token, None)
                dec = SecurityDecision(True, level, action, "Explicit L3 approval token consumed", findings)
                self._audit_decision(actor, target, dec)
                return dec
            dec = SecurityDecision(
                False,
                level,
                action,
                "Level 3 external/irreversible action requires explicit human authorization",
                findings,
                requires_human_approval=True,
            )
            self._audit_decision(actor, target, dec)
            return dec

        if level > self.max_level:
            dec = SecurityDecision(
                False,
                level,
                action,
                f"Action level {level.name} exceeds policy max_level {self.max_level.name}",
                findings,
                requires_human_approval=True,
            )
            self._audit_decision(actor, target, dec)
            return dec

        dec = SecurityDecision(True, level, action, "authorized", findings)
        self._audit_decision(actor, target, dec)
        return dec

    def _audit_decision(self, actor: str, target: str, dec: SecurityDecision) -> None:
        self.record_audit(
            actor=actor,
            level=dec.level,
            action=dec.action,
            target=target,
            decision="allow" if dec.allowed else "deny",
            detail="; ".join([dec.reason, *dec.findings]),
        )

    def record_audit(
        self,
        *,
        actor: str,
        level: SecurityLevel,
        action: str,
        target: str,
        decision: str,
        detail: str = "",
    ) -> None:
        safe_target, _ = redact_secrets(str(target)[:200])
        safe_detail, _ = redact_secrets(str(detail)[:300])
        rec = {
            "ts": utc_now(),
            "actor": actor,
            "level": int(level),
            "action": action,
            "target": safe_target,
            "decision": decision,
            "detail": safe_detail,
        }
        try:
            self.audit_log.parent.mkdir(parents=True, exist_ok=True)
            with self.audit_log.open("a", encoding="utf-8", newline="\n") as fh:
                fh.write(json.dumps(rec, ensure_ascii=True) + "\n")
        except OSError:
            pass

    def read_audit_tail(self, limit: int = 50) -> list[dict[str, Any]]:
        if not self.audit_log.is_file():
            return []
        lines = self.audit_log.read_text(encoding="utf-8", errors="replace").splitlines()
        out: list[dict[str, Any]] = []
        for ln in lines[-max(1, limit):]:
            try:
                out.append(json.loads(ln))
            except json.JSONDecodeError:
                continue
        return out


@dataclass
class ExecutionResult:
    ok: bool
    backend: str
    exit_code: int
    stdout: str
    stderr: str
    duration_ms: float
    timed_out: bool = False
    error_code: str = ""
    secrets_redacted: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "backend": self.backend,
            "exit_code": self.exit_code,
            "stdout": self.stdout,
            "stderr": self.stderr,
            "duration_ms": round(self.duration_ms, 2),
            "timed_out": self.timed_out,
            "error_code": self.error_code,
            "secrets_redacted": self.secrets_redacted,
        }


class ExecutionBackend(Protocol):
    name: str

    def is_available(self) -> bool: ...
    def run_command(
        self,
        argv: list[str],
        *,
        cwd: Path,
        timeout_s: float = 30.0,
        policy: SecurityPolicy | None = None,
        actor: str = "fabric",
    ) -> ExecutionResult: ...


def _scrubbed_env(base: dict[str, str] | None = None) -> dict[str, str]:
    src = os.environ if base is None else base
    clean = {k: v for k, v in src.items() if not any(h in k.upper() for h in _SCRUB_ENV_HINTS)}
    clean["PYTHONDONTWRITEBYTECODE"] = "1"
    clean["PYTHONUTF8"] = "1"
    return clean


def _kill_tree(proc: subprocess.Popen[str]) -> None:
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
        else:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
    except Exception:
        pass
    try:
        if proc.poll() is None:
            proc.kill()
    except Exception:
        pass


class LocalIsolatedBackend:
    """Isolated local execution fabric with env scrubbing, snapshot/rollback & unified diff."""

    name = "local_isolated"

    def is_available(self) -> bool:
        return True

    def create_isolated_copy(self, source_root: Path, dest_dir: Path | None = None) -> Path:
        src = Path(source_root).resolve()
        dst = Path(dest_dir) if dest_dir else Path(tempfile.mkdtemp(prefix="it_v9_ws_"))
        if dst.exists():
            shutil.rmtree(dst)
        ignore = shutil.ignore_patterns(".git", "__pycache__", "*.pyc", ".venv", "node_modules")
        shutil.copytree(src, dst, ignore=ignore)
        return dst.resolve()

    def snapshot_files(self, ws_root: Path) -> dict[str, bytes]:
        snap: dict[str, bytes] = {}
        root = Path(ws_root).resolve()
        for fp in sorted(root.rglob("*")):
            if not fp.is_file():
                continue
            rel = fp.relative_to(root).as_posix()
            if "__pycache__" in fp.parts or rel.endswith(".pyc") or rel.startswith("harness/state/v9/"):
                continue
            snap[rel] = fp.read_bytes()
        return snap

    def restore_snapshot_checked(self, ws_root: Path, snap: dict[str, bytes]) -> tuple[list[str], list[str]]:
        """Restore snapshot safely, clearing read-only bits when possible and collecting OSError failures."""
        root = Path(ws_root).resolve()
        restored: list[str] = []
        errors: list[str] = []
        current = self.snapshot_files(root)
        for rel in sorted(set(current) - set(snap)):
            fp = root / rel
            try:
                if fp.exists():
                    try:
                        os.chmod(fp, 0o644)
                    except OSError:
                        pass
                    fp.unlink(missing_ok=True)
                    restored.append(f"deleted:{rel}")
            except OSError as exc:
                errors.append(f"delete_failed:{rel}:{exc.__class__.__name__}")
        for rel, data in sorted(snap.items()):
            fp = root / rel
            try:
                if not fp.is_file() or fp.read_bytes() != data:
                    fp.parent.mkdir(parents=True, exist_ok=True)
                    if fp.exists():
                        try:
                            os.chmod(fp, 0o644)
                        except OSError:
                            pass
                    fp.write_bytes(data)
                    restored.append(f"restored:{rel}")
            except OSError as exc:
                errors.append(f"restore_failed:{rel}:{exc.__class__.__name__}")
        return restored, errors

    def restore_snapshot(self, ws_root: Path, snap: dict[str, bytes]) -> list[str]:
        restored, _ = self.restore_snapshot_checked(ws_root, snap)
        return restored

    def diff_snapshots(self, before: dict[str, bytes], after: dict[str, bytes]) -> str:
        chunks: list[str] = []
        for rel in sorted(set(before) | set(after)):
            b_raw, a_raw = before.get(rel), after.get(rel)
            if b_raw == a_raw:
                continue
            b_lines = b_raw.decode("utf-8", errors="replace").splitlines(True) if b_raw is not None else []
            a_lines = a_raw.decode("utf-8", errors="replace").splitlines(True) if a_raw is not None else []
            chunks.extend(difflib.unified_diff(b_lines, a_lines, fromfile=f"a/{rel}", tofile=f"b/{rel}"))
        return "".join(chunks)

    def run_command(
        self,
        argv: list[str],
        *,
        cwd: Path,
        timeout_s: float = 30.0,
        policy: SecurityPolicy | None = None,
        actor: str = "fabric",
    ) -> ExecutionResult:
        if policy is not None:
            ok_argv, argv_findings = policy.validate_argv(argv)
            if not ok_argv:
                policy.record_audit(
                    actor=actor,
                    level=SecurityLevel.L2_CONTROLLED_EXEC,
                    action="exec_argv",
                    target="<redacted-argv>",
                    decision="deny",
                    detail="; ".join(argv_findings),
                )
                return ExecutionResult(False, self.name, 126, "", f"Blocked argv: {', '.join(argv_findings)}", 0.0, error_code="policy_denied")
            dec = policy.authorize(actor=actor, level=SecurityLevel.L2_CONTROLLED_EXEC, action="exec_argv", target=" ".join(argv))
            if not dec.allowed:
                return ExecutionResult(False, self.name, 126, "", dec.reason, 0.0, error_code="policy_denied")
        kwargs: dict[str, Any] = {
            "cwd": str(Path(cwd).resolve()),
            "stdin": subprocess.DEVNULL,
            "stdout": subprocess.PIPE,
            "stderr": subprocess.PIPE,
            "text": True,
            "encoding": "utf-8",
            "errors": "replace",
            "env": _scrubbed_env(),
            "shell": False,
        }
        if os.name == "nt":
            kwargs["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        else:
            kwargs["start_new_session"] = True

        t0 = time.perf_counter()
        proc = subprocess.Popen(argv, **kwargs)
        timed_out = False
        try:
            out, err = proc.communicate(timeout=timeout_s)
            rc = int(proc.returncode or 0)
        except subprocess.TimeoutExpired:
            timed_out = True
            _kill_tree(proc)
            out, err = proc.communicate()
            rc = 124
        dt_ms = (time.perf_counter() - t0) * 1000.0
        out_r, r1 = redact_secrets(out or "")
        err_r, r2 = redact_secrets(err or "")
        return ExecutionResult(
            ok=(rc == 0 and not timed_out),
            backend=self.name,
            exit_code=rc,
            stdout=out_r,
            stderr=err_r,
            duration_ms=dt_ms,
            timed_out=timed_out,
            error_code="timeout" if timed_out else ("" if rc == 0 else f"exit_{rc}"),
            secrets_redacted=(r1 or r2),
        )


class DockerBackend:
    """Optional Docker execution backend — probes real daemon, never fakes availability."""

    name = "docker"

    def __init__(self, image: str = "python:3.12-slim") -> None:
        self.image = image

    def is_available(self) -> bool:
        if not shutil.which("docker"):
            return False
        try:
            res = subprocess.run(["docker", "info", "--format", "{{.ServerVersion}}"], capture_output=True, text=True, timeout=5)
            return res.returncode == 0 and bool((res.stdout or "").strip())
        except Exception:
            return False

    def build_docker_argv(self, argv: list[str], *, cwd: Path, container_name: str) -> list[str]:
        mount = f"{Path(cwd).resolve()}:/workspace"
        return [
            "docker", "run",
            "--name", container_name,
            "--rm",
            "--network", "none",
            "--cap-drop=ALL",
            "--security-opt", "no-new-privileges",
            "--pids-limit", "64",
            "--memory", "512m",
            "--cpus", "1.0",
            "-v", mount,
            "-w", "/workspace",
            self.image,
            *argv,
        ]

    def run_command(
        self,
        argv: list[str],
        *,
        cwd: Path,
        timeout_s: float = 60.0,
        policy: SecurityPolicy | None = None,
        actor: str = "fabric",
    ) -> ExecutionResult:
        if not self.is_available():
            return ExecutionResult(False, self.name, 127, "", "Docker daemon unavailable or not running.", 0.0, error_code="unavailable_backend")
        if policy is not None:
            ok_argv, argv_findings = policy.validate_argv(argv)
            if not ok_argv:
                policy.record_audit(
                    actor=actor,
                    level=SecurityLevel.L2_CONTROLLED_EXEC,
                    action="docker_exec_argv",
                    target="<redacted-argv>",
                    decision="deny",
                    detail="; ".join(argv_findings),
                )
                return ExecutionResult(False, self.name, 126, "", f"Blocked argv: {', '.join(argv_findings)}", 0.0, error_code="policy_denied")
        cid = f"it-v9-{os.urandom(6).hex()}"
        d_argv = self.build_docker_argv(argv, cwd=cwd, container_name=cid)
        res = LocalIsolatedBackend().run_command(d_argv, cwd=cwd, timeout_s=timeout_s, policy=policy, actor=actor)
        if res.timed_out:
            try:
                subprocess.run(["docker", "rm", "-f", cid], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
            except Exception:
                pass
        return res

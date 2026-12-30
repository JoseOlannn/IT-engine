"""Four-level security policy (L0-L3), secret/injection guards, safe deserialization & audit."""

from __future__ import annotations

import enum
import hashlib
import json
import os
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Reuse v8.3.0 secret scanner cleanly without duplicating regex logic.
_REPO_SCRIPTS = Path(__file__).resolve().parents[4] / "scripts"
if _REPO_SCRIPTS.is_dir() and str(_REPO_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_REPO_SCRIPTS))

try:
    from harness_secrets import detect_secrets_in_text
except Exception:  # pragma: no cover - standalone fallback
    def detect_secrets_in_text(text: str, *, include_contextual: bool = True) -> list[str]:
        hits: list[str] = []
        if re.search(r"AKIA[0-9A-Z]{16}", text):
            hits.append("AWS access key")
        if re.search(r"sk-[A-Za-z0-9_-]{20,}", text):
            hits.append("API key")
        return hits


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
    ("destructive_rm", re.compile(r"\brm\s+-rf\s+(?:/|~|\$HOME|\*)(?=\s|$|;|&|\|)")),
    ("shell_pipe_exec", re.compile(r"\b(?:curl|wget)\b[^\n|]*\|\s*(?:sh|bash|zsh)\b", re.I)),
    ("powershell_iex", re.compile(r"\b(?:iwr|Invoke-WebRequest)\b[^\n|]*\|\s*(?:iex|Invoke-Expression)\b", re.I)),
    ("git_force_push", re.compile(r"\bgit\s+push\b[^\n]*(?:--force|-f)\b")),
)

_REDACT_VALUE_RX = re.compile(
    r"(AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9_-]{12,}|AIza[0-9A-Za-z_-]{16,}|gh[pousr]_[A-Za-z0-9]{16,}|xox[baprs]-[A-Za-z0-9-]{12,})"
)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def redact_secrets(text: str) -> tuple[str, bool]:
    """Redact known credential shapes without echoing raw tokens."""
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
        self.audit_log = Path(audit_log) if audit_log else (self.workspace_root / ".v9_audit.jsonl")
        self.max_level = max_level
        self._l3_approvals: dict[str, str] = {}

    def register_l3_approval(self, action: str, approver: str) -> str:
        """Issue a scoped SHA-256 approval token for one L3 external/irreversible action."""
        raw = f"{action}:{approver}:{utc_now()}:{os.urandom(8).hex()}"
        token = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]
        self._l3_approvals[token] = action
        self.record_audit(
            actor=approver,
            level=SecurityLevel.L3_EXTERNAL_IRREVERSIBLE,
            action="l3_approval_issued",
            target=action,
            decision="approved",
            detail=f"token_sha={hashlib.sha256(token.encode('utf-8')).hexdigest()[:12]}",
        )
        return token

    def resolve_jailed_path(self, rel_or_abs: str | Path) -> tuple[bool, Path | None, str]:
        """Resolve a path strictly inside `workspace_root`; reject traversal & symlink escapes."""
        raw = Path(rel_or_abs)
        cand = (raw if raw.is_absolute() else (self.workspace_root / raw)).resolve()
        try:
            cand.relative_to(self.workspace_root)
        except ValueError:
            return False, None, f"path_traversal_denied: {cand.name}"
        return True, cand, ""

    def scan_prompt_injection(self, text: str) -> list[str]:
        return [name for name, rx in _PROMPT_INJECTION_PATTERNS if rx.search(text or "")]

    def scan_unsafe_deserialization(self, text: str) -> list[str]:
        return [name for name, rx in _UNSAFE_DESERIAL_PATTERNS if rx.search(text or "")]

    def scan_command_injection(self, cmd: str) -> list[str]:
        return [name for name, rx in _COMMAND_INJECTION_PATTERNS if rx.search(cmd or "")]

    def parse_safe_json(self, raw: str | bytes) -> tuple[bool, Any, str]:
        """Strict JSON-only deserialization rejecting unsafe Python payload hints."""
        text = raw.decode("utf-8", errors="replace") if isinstance(raw, bytes) else str(raw)
        if "__reduce__" in text or "!!python/" in text:
            return False, None, "unsafe_deserialization_marker"
        try:
            return True, json.loads(text), ""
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
            inj_hits = self.scan_prompt_injection(content)
            if inj_hits:
                findings.extend([f"prompt_injection:{h}" for h in inj_hits])
            des_hits = self.scan_unsafe_deserialization(content)
            if des_hits:
                findings.extend([f"unsafe_deserial:{h}" for h in des_hits])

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

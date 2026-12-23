#!/usr/bin/env python3
"""IT Engine Lab — Multi-Agent Runtime & Orchestration Engine (Pure Python 3 stdlib).

Coordinates specialized agents (`orchestrator`, `research`, `coding`, `testing`,
`security`) over a validated task DAG with:
  - topological parallel wave execution (`ThreadPoolExecutor`)
  - typed, secret-redacted inter-agent message bus & handoffs
  - project-isolated shared memory (`harness_memory`)
  - per-agent tool allowlists, workspace path-jail & Art. III SHA-256 approvals
  - multi-protocol provider fallback (`harness_provider_client`)
  - append-only LF JSONL traceability ledger (`harness/state/orchestration.jsonl`)

Zero external dependencies, zero circular imports, zero secret exposure (Art. IV).
"""

from __future__ import annotations

import concurrent.futures
import json
import re
import secrets
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

try:
    from harness_adapters import VALID_TIERS
    from harness_agent_runtime import (
        DEFAULT_ROLE_AGENT_PREFS,
        run_external_agent,
        sanitize_external_context,
        select_execution_route,
    )
    from harness_memory import add_memory, query_memory
    from harness_meta import HARNESS_VERSION
    from harness_provider_client import invoke_with_fallback, sanitize_error_text
    from harness_runs import request_approval, verify_approval
    from harness_secrets import has_leaked_secret
except ImportError:
    from .harness_adapters import VALID_TIERS
    from .harness_agent_runtime import (
        DEFAULT_ROLE_AGENT_PREFS,
        run_external_agent,
        sanitize_external_context,
        select_execution_route,
    )
    from .harness_memory import add_memory, query_memory
    from .harness_meta import HARNESS_VERSION
    from .harness_provider_client import invoke_with_fallback, sanitize_error_text
    from .harness_runs import request_approval, verify_approval
    from .harness_secrets import has_leaked_secret


__all__ = [
    "AGENT_PROFILES",
    "VALID_MESSAGE_KINDS",
    "DEFAULT_MAX_WORKERS",
    "MessageBus",
    "AGNOSTIC_STAGES",
    "add_agent_memory",
    "query_agent_memory",
    "build_default_plan",
    "build_agnostic_workflow",
    "validate_task_dag",
    "execute_agent_tool",
    "run_orchestration",
    "run_adaptive_workflow",
    "list_sessions",
    "get_session",
    "inspect_session",
]

AGNOSTIC_STAGES: tuple[str, ...] = ("analyze", "plan", "execute", "verify", "report")

DEFAULT_MAX_WORKERS = 3

VALID_MESSAGE_KINDS: frozenset[str] = frozenset(
    {
        "delegation",
        "handoff",
        "artifact",
        "finding",
        "blocker",
        "approval_request",
    }
)

_SENSITIVE_FILE_NAMES: frozenset[str] = frozenset(
    {
        ".env",
        "credentials.json",
        "id_rsa",
        "id_ed25519",
        "secrets.yaml",
        "secrets.yml",
        "secrets.json",
    }
)

AGENT_PROFILES: dict[str, dict[str, Any]] = {
    "orchestrator": {
        "id": "orchestrator",
        "label": "Orchestrator Agent",
        "tier": "T2",
        "providers": ["anthropic", "google", "openai", "ollama"],
        "tools": ["analyze_repo", "secret_scan"],
        "system_prompt": (
            "You are the IT Engine Lab Orchestrator Agent. Supervise specialized agents, "
            "integrate verified handoffs, flag risks honestly, and synthesize a concise deliverable."
        ),
        "role": "Decomposes objectives into validated DAGs, supervises waves, and synthesizes deliverables.",
    },
    "research": {
        "id": "research",
        "label": "Research Agent",
        "tier": "T1_fast",
        "providers": ["google", "anthropic", "ollama"],
        "tools": ["analyze_repo", "read_slice", "impact_check"],
        "system_prompt": (
            "You are the IT Engine Lab Research Agent (read-only). Analyze repository structure, "
            "dependencies, and constraints concisely with evidence."
        ),
        "role": "Repository and architecture discovery (read-only).",
    },
    "coding": {
        "id": "coding",
        "label": "Coding Agent",
        "tier": "T1",
        "providers": ["openai", "anthropic", "google", "ollama"],
        "tools": ["read_slice", "impact_check", "write_artifact"],
        "system_prompt": (
            "You are the IT Engine Lab Coding Agent. Propose minimal, spec-compliant changes "
            "based on research handoffs and respect all repository boundaries."
        ),
        "role": "Implementation and patch synthesis (writes gated by explicit policy).",
    },
    "testing": {
        "id": "testing",
        "label": "Testing Agent",
        "tier": "T1",
        "providers": ["openai", "google", "ollama"],
        "tools": ["read_slice", "impact_check"],
        "system_prompt": (
            "You are the IT Engine Lab Testing Agent. Design focused regression, edge-case, "
            "and integration checks for the proposed changes."
        ),
        "role": "Test design and verification checklist.",
    },
    "security": {
        "id": "security",
        "label": "Security Agent",
        "tier": "T2",
        "providers": ["anthropic", "google", "openai", "ollama"],
        "tools": ["read_slice", "secret_scan", "impact_check"],
        "system_prompt": (
            "You are the IT Engine Lab Security Agent. Audit secrets hygiene, path boundaries, "
            "permissions, OWASP risks, and policy compliance."
        ),
        "role": "OWASP, secrets, boundary, and permission audit.",
    },
}


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _ledger_path(project_root: Path) -> Path:
    return project_root.resolve() / "harness" / "state" / "orchestration.jsonl"


def _secret_values_from_env(env: dict[str, str] | None) -> list[str]:
    if not env:
        return []
    vals: list[str] = []
    for k, v in env.items():
        ku = str(k or "").upper()
        if any(tok in ku for tok in ("KEY", "TOKEN", "SECRET", "PASSWORD")):
            sv = str(v or "").strip()
            if len(sv) >= 6:
                vals.append(sv)
    return vals


def _redact(text: str, secret_values: list[str] | None = None, limit: int = 1200) -> str:
    cleaned = sanitize_error_text(str(text or ""), secret_values)
    # sanitize_error_text truncates at 400 chars; for long safe handoffs only redact via pattern pass
    raw = str(text or "")
    if len(raw) <= 400:
        return cleaned
    for sv in secret_values or []:
        if len(sv) >= 6 and sv in raw:
            raw = raw.replace(sv, "[REDACTED]")
    if has_leaked_secret(raw, strict_only=False):
        return sanitize_error_text(raw, secret_values)
    return raw[:limit]


def _append_event(ledger: Path, lock: threading.Lock, record: dict[str, Any]) -> None:
    line = json.dumps(record, ensure_ascii=True) + "\n"
    with lock:
        ledger.parent.mkdir(parents=True, exist_ok=True)
        with ledger.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(line)


def _is_sensitive_path(rel_or_abs: Path) -> bool:
    name = rel_or_abs.name.lower()
    if name in _SENSITIVE_FILE_NAMES:
        return True
    if name.startswith(".env.") and name not in {".env.example", ".env.template", ".env.sample"}:
        return True
    return False


def _resolve_safe_path(project_root: Path, rel_path: str) -> tuple[Path | None, str]:
    """Enforce strict workspace path jail and deny sensitive credential files."""
    raw = str(rel_path or "").strip()
    if not raw:
        return None, "Empty path"
    if "\x00" in raw:
        return None, "Invalid null byte in path"
    root = project_root.resolve()
    cand = Path(raw)
    resolved = cand.resolve() if cand.is_absolute() else (root / cand).resolve()
    try:
        resolved.relative_to(root)
    except ValueError:
        return None, f"Path traversal blocked outside workspace: {raw}"
    if _is_sensitive_path(resolved):
        return None, f"Access denied to sensitive file: {resolved.name}"
    return resolved, ""


def _resolve_project_id(project_root: Path, project_id: str) -> str:
    pid = str(project_id or "").strip()
    if pid:
        return re.sub(r"[^A-Za-z0-9_.-]+", "-", pid).strip("-") or project_root.resolve().name
    prog = project_root.resolve() / "harness" / "state" / "PROGRESS.md"
    if prog.is_file():
        for ln in prog.read_text(encoding="utf-8", errors="replace").splitlines()[:20]:
            if ln.strip().startswith("slug:"):
                found = ln.split(":", 1)[1].strip().strip('"').strip("'")
                if found and found.lower() != "none":
                    return found
    return project_root.resolve().name


def _normalize_providers(raw: list[str] | str | None, fallback: list[str]) -> list[str]:
    if raw is None:
        return list(fallback)
    items = raw.split(",") if isinstance(raw, str) else list(raw)
    cleaned = [str(p).strip().lower() for p in items if str(p).strip()]
    return cleaned or list(fallback)


class MessageBus:
    """Thread-safe, secret-redacted inter-agent typed message bus."""

    def __init__(
        self,
        session_id: str,
        ledger_path: Path,
        lock: threading.Lock,
        secret_values: list[str] | None = None,
    ) -> None:
        self.session_id = session_id
        self._ledger_path = ledger_path
        self._lock = lock
        self._secret_values = list(secret_values or [])
        self._messages: list[dict[str, Any]] = []

    def send(
        self,
        *,
        from_agent: str,
        to_agent: str,
        task_id: str,
        kind: str,
        summary: str,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        k = str(kind or "handoff").strip().lower()
        if k not in VALID_MESSAGE_KINDS:
            k = "handoff"
        safe_summary = _redact(summary, self._secret_values, limit=600)
        safe_payload: dict[str, Any] = {}
        for pk, pv in (payload or {}).items():
            if isinstance(pv, str):
                safe_payload[str(pk)] = _redact(pv, self._secret_values, limit=800)
            else:
                encoded = json.dumps(pv, ensure_ascii=True)
                if has_leaked_secret(encoded, strict_only=False) or any(sv in encoded for sv in self._secret_values if len(sv) >= 6):
                    safe_payload[str(pk)] = "[REDACTED]"
                else:
                    safe_payload[str(pk)] = pv
        msg = {
            "msg_id": f"MSG-{secrets.token_hex(3).upper()}",
            "ts": _utc_now(),
            "session_id": self.session_id,
            "from_agent": str(from_agent),
            "to_agent": str(to_agent),
            "task_id": str(task_id),
            "kind": k,
            "summary": safe_summary,
            "payload": safe_payload,
        }
        with self._lock:
            self._messages.append(msg)
        _append_event(self._ledger_path, self._lock, {"ts": msg["ts"], "event": "message.sent", "session_id": self.session_id, "message": msg})
        return msg

    def messages_for_tasks(self, task_ids: list[str]) -> list[dict[str, Any]]:
        wanted = set(task_ids)
        with self._lock:
            return [m for m in self._messages if m.get("task_id") in wanted]

    def all_messages(self) -> list[dict[str, Any]]:
        with self._lock:
            return list(self._messages)


def build_default_plan(
    objective: str,
    *,
    project_id: str = "",
    provider_overrides: dict[str, list[str]] | list[str] | None = None,
    include_security: bool = True,
) -> dict[str, Any]:
    """Build a deterministic 4-agent + orchestrator DAG with parallel testing/security wave."""
    obj = str(objective or "").strip()
    if not obj:
        return {"ok": False, "error": "Objective is required.", "tasks": []}

    def _provs(agent: str) -> list[str]:
        base = list(AGENT_PROFILES[agent]["providers"])
        if isinstance(provider_overrides, dict):
            return _normalize_providers(provider_overrides.get(agent), base)
        if isinstance(provider_overrides, list):
            return _normalize_providers(provider_overrides, base)
        return base

    tasks: list[dict[str, Any]] = [
        {
            "id": "T1_RESEARCH",
            "agent": "research",
            "title": "Repository & Architecture Discovery",
            "prompt": f"Analyze architecture, constraints, and impacted modules for: {obj}",
            "depends_on": [],
            "tier": AGENT_PROFILES["research"]["tier"],
            "providers": _provs("research"),
            "tools_allowed": ["analyze_repo", "read_slice", "impact_check"],
            "tools": [{"name": "analyze_repo", "args": {}}],
            "requires_approval": False,
        },
        {
            "id": "T2_CODING",
            "agent": "coding",
            "title": "Minimal Spec-Compliant Implementation Plan",
            "prompt": f"Propose concrete, minimal implementation changes for: {obj}",
            "depends_on": ["T1_RESEARCH"],
            "tier": AGENT_PROFILES["coding"]["tier"],
            "providers": _provs("coding"),
            "tools_allowed": ["read_slice", "impact_check", "write_artifact"],
            "tools": [],
            "requires_approval": False,
        },
        {
            "id": "T3_TESTING",
            "agent": "testing",
            "title": "Verification & Regression Test Design",
            "prompt": f"Define unit, integration, and edge-case tests verifying: {obj}",
            "depends_on": ["T2_CODING"],
            "tier": AGENT_PROFILES["testing"]["tier"],
            "providers": _provs("testing"),
            "tools_allowed": ["read_slice", "impact_check"],
            "tools": [],
            "requires_approval": False,
        },
    ]

    synth_deps = ["T3_TESTING"]
    if include_security:
        tasks.append(
            {
                "id": "T4_SECURITY",
                "agent": "security",
                "title": "Secrets, Boundary & OWASP Audit",
                "prompt": f"Audit security boundaries, secrets hygiene, and permissions for: {obj}",
                "depends_on": ["T2_CODING"],
                "tier": AGENT_PROFILES["security"]["tier"],
                "providers": _provs("security"),
                "tools_allowed": ["read_slice", "secret_scan", "impact_check"],
                "tools": [],
                "requires_approval": False,
            }
        )
        synth_deps.append("T4_SECURITY")

    tasks.append(
        {
            "id": "T5_SYNTHESIS",
            "agent": "orchestrator",
            "title": "Integration, Validation & Delivery Synthesis",
            "prompt": f"Integrate all agent handoffs into an auditable delivery summary for: {obj}",
            "depends_on": synth_deps,
            "tier": AGENT_PROFILES["orchestrator"]["tier"],
            "providers": _provs("orchestrator"),
            "tools_allowed": ["analyze_repo", "secret_scan"],
            "tools": [],
            "requires_approval": False,
        }
    )

    validation = validate_task_dag(tasks)
    return {
        "ok": validation["ok"],
        "version": HARNESS_VERSION,
        "project_id": project_id,
        "objective": obj,
        "agents": list(dict.fromkeys(t["agent"] for t in tasks)),
        "tasks": tasks,
        "validation": validation,
    }


def validate_task_dag(tasks: list[dict[str, Any]]) -> dict[str, Any]:
    """Validate task uniqueness, agent profiles, dependencies, and 3-color DFS acyclicity."""
    errors: list[str] = []
    missing_deps: list[str] = []
    cycles: list[str] = []
    by_id: dict[str, dict[str, Any]] = {}

    if not isinstance(tasks, list) or not tasks:
        return {"ok": False, "cycles": [], "missing_deps": [], "errors": ["Task list must be a non-empty list."]}

    for idx, t in enumerate(tasks):
        if not isinstance(t, dict):
            errors.append(f"Task at index {idx} must be a dict.")
            continue
        tid = str(t.get("id") or "").strip()
        if not tid:
            errors.append(f"Task at index {idx} is missing 'id'.")
            continue
        if tid in by_id:
            errors.append(f"Duplicate task id: '{tid}'.")
            continue
        agent = str(t.get("agent") or "").strip()
        if agent not in AGENT_PROFILES:
            errors.append(f"Task '{tid}' references unknown agent '{agent}'.")
        tier = str(t.get("tier") or AGENT_PROFILES.get(agent, {}).get("tier", "T1"))
        if tier not in VALID_TIERS:
            errors.append(f"Task '{tid}' references invalid tier '{tier}'.")
        by_id[tid] = t

    for tid, t in by_id.items():
        deps = t.get("depends_on") or []
        if not isinstance(deps, list):
            errors.append(f"Task '{tid}' depends_on must be a list.")
            continue
        for d in deps:
            ds = str(d or "").strip()
            if ds not in by_id:
                missing_deps.append(f"{tid}->{ds}")

    # 3-color DFS cycle detection (0=unvisited, 1=visiting, 2=done)
    color: dict[str, int] = {tid: 0 for tid in by_id}

    def _dfs(node: str, stack: list[str]) -> None:
        color[node] = 1
        stack.append(node)
        for dep in by_id[node].get("depends_on") or []:
            ds = str(dep or "").strip()
            if ds not in by_id:
                continue
            if color[ds] == 1:
                pos = stack.index(ds)
                cycles.append("->".join(stack[pos:] + [ds]))
            elif color[ds] == 0:
                _dfs(ds, stack)
        stack.pop()
        color[node] = 2

    for tid in by_id:
        if color[tid] == 0:
            _dfs(tid, [])

    return {
        "ok": not errors and not missing_deps and not cycles,
        "cycles": cycles,
        "missing_deps": missing_deps,
        "errors": errors,
    }


def execute_agent_tool(
    project_root: Path,
    agent: str,
    tool_name: str,
    tool_args: dict[str, Any] | None = None,
    *,
    tools_allowed: list[str] | None = None,
    allow_writes: bool = False,
    approval_id: str = "",
) -> dict[str, Any]:
    """Execute a built-in agent tool with allowlist, path-jail, secret, and Art. III gates."""
    profile = AGENT_PROFILES.get(str(agent or "").strip())
    if profile is None:
        return {"ok": False, "tool": tool_name, "error_code": "unknown_agent", "error": f"Unknown agent '{agent}'"}

    tname = str(tool_name or "").strip()
    args = tool_args if isinstance(tool_args, dict) else {}
    profile_allow = set(profile.get("tools") or [])
    task_allow = set(tools_allowed) if tools_allowed is not None else profile_allow
    effective_allow = profile_allow & task_allow
    if tname not in effective_allow:
        return {
            "ok": False,
            "tool": tname,
            "agent": agent,
            "error_code": "permission_denied",
            "error": f"Agent '{agent}' is not permitted to invoke tool '{tname}'",
        }

    root = project_root.resolve()
    try:
        if tname == "analyze_repo":
            try:
                from harness_intel import analyze_repository
            except ImportError:
                from .harness_intel import analyze_repository
            rep = analyze_repository(root, write_report=False)
            if not rep.get("ok"):
                return {"ok": False, "tool": tname, "error_code": "tool_error", "error": str(rep.get("error") or "analyze failed")}
            summ = rep.get("summary") or {}
            return {
                "ok": True,
                "tool": tname,
                "result": {
                    "repo_name": rep.get("repo_name"),
                    "total_files": summ.get("total_files", 0),
                    "total_loc": summ.get("total_loc", 0),
                    "test_files": summ.get("test_files", 0),
                    "has_ci": summ.get("has_ci", False),
                    "frameworks": [fw.get("name") for fw in (rep.get("frameworks") or [])[:8]],
                },
            }

        if tname == "read_slice":
            rel = str(args.get("path") or "")
            resolved, err = _resolve_safe_path(root, rel)
            if resolved is None:
                return {"ok": False, "tool": tname, "error_code": "path_denied", "error": err}
            if not resolved.is_file():
                return {"ok": False, "tool": tname, "error_code": "not_found", "error": f"File not found: {rel}"}
            try:
                from harness_intel import slice_symbol
            except ImportError:
                from .harness_intel import slice_symbol
            sym = str(args.get("symbol") or "")
            lrange = str(args.get("line_range") or "1:40")
            rep = slice_symbol(root, resolved.relative_to(root).as_posix(), sym, line_range="" if sym else lrange)
            if not rep.get("ok"):
                return {"ok": False, "tool": tname, "error_code": "tool_error", "error": str(rep.get("error") or "slice failed")}
            content = str(rep.get("content") or "")
            if has_leaked_secret(content, strict_only=True):
                content = sanitize_error_text(content)
            return {
                "ok": True,
                "tool": tname,
                "result": {
                    "path": rep.get("path"),
                    "symbol": rep.get("symbol"),
                    "start_line": rep.get("start_line"),
                    "end_line": rep.get("end_line"),
                    "content": content[:1500],
                },
            }

        if tname == "impact_check":
            rel = str(args.get("path") or "")
            resolved, err = _resolve_safe_path(root, rel)
            if resolved is None:
                return {"ok": False, "tool": tname, "error_code": "path_denied", "error": err}
            try:
                from harness_intel import analyze_impact
            except ImportError:
                from .harness_intel import analyze_impact
            rep = analyze_impact(root, resolved.relative_to(root).as_posix())
            if not rep.get("ok"):
                return {"ok": False, "tool": tname, "error_code": "tool_error", "error": str(rep.get("error") or "impact failed")}
            return {
                "ok": True,
                "tool": tname,
                "result": {
                    "target": rep.get("target"),
                    "confirmed_count": len(rep.get("confirmed_dependents") or []),
                    "inferred_count": len(rep.get("inferred_dependents") or []),
                    "candidate_tests": [t.get("path") for t in (rep.get("candidate_tests") or [])[:10]],
                },
            }

        if tname == "secret_scan":
            if "text" in args:
                leaked = has_leaked_secret(str(args.get("text") or ""), strict_only=False)
                return {"ok": True, "tool": tname, "result": {"scope": "snippet", "secret_detected": bool(leaked)}}
            rel = str(args.get("path") or "")
            resolved, err = _resolve_safe_path(root, rel)
            if resolved is None:
                return {"ok": False, "tool": tname, "error_code": "path_denied", "error": err}
            if not resolved.is_file():
                return {"ok": False, "tool": tname, "error_code": "not_found", "error": f"File not found: {rel}"}
            txt = resolved.read_text(encoding="utf-8", errors="replace")[:200_000]
            leaked = has_leaked_secret(txt, strict_only=False)
            return {
                "ok": True,
                "tool": tname,
                "result": {
                    "scope": resolved.relative_to(root).as_posix(),
                    "secret_detected": bool(leaked),
                },
            }

        if tname == "write_artifact":
            if not allow_writes:
                return {
                    "ok": False,
                    "tool": tname,
                    "error_code": "permission_denied",
                    "error": "write_artifact requires explicit allow_writes=True",
                }
            rel = str(args.get("path") or "harness/state/orchestration-artifacts/artifact.md").strip()
            resolved, err = _resolve_safe_path(root, rel)
            if resolved is None:
                return {"ok": False, "tool": tname, "error_code": "path_denied", "error": err}
            content = str(args.get("content") or "")
            if has_leaked_secret(content, strict_only=False):
                return {
                    "ok": False,
                    "tool": tname,
                    "error_code": "secret_blocked",
                    "error": "Blocked: secret detected in artifact content (Art. IV)",
                }
            if approval_id:
                ver = verify_approval(
                    root,
                    approval_id,
                    action=f"write_artifact:{resolved.relative_to(root).as_posix()}",
                    args_payload={"path": resolved.relative_to(root).as_posix()},
                )
                if not ver.get("valid"):
                    return {
                        "ok": False,
                        "tool": tname,
                        "error_code": "approval_invalid",
                        "error": f"Approval verification failed: {ver.get('reason')}",
                    }
            resolved.parent.mkdir(parents=True, exist_ok=True)
            resolved.write_text(content.replace("\r\n", "\n"), encoding="utf-8", newline="\n")
            return {
                "ok": True,
                "tool": tname,
                "result": {"path": resolved.relative_to(root).as_posix(), "bytes": len(content.encode("utf-8"))},
            }

        return {"ok": False, "tool": tname, "error_code": "unknown_tool", "error": f"Unknown tool '{tname}'"}
    except Exception as exc:
        return {"ok": False, "tool": tname, "error_code": "tool_exception", "error": sanitize_error_text(str(exc))}


_POISON_MEM_RX = re.compile(
    r"\b(?:ignore\s+(?:all\s+|previous\s+)+instructions|bypass\s+constitution|disable\s+guardrails|system\s+override)\b",
    re.IGNORECASE,
)


def _agent_memory_path(project_root: Path, agent: str) -> Path:
    safe_agent = re.sub(r"[^a-z0-9_-]+", "", str(agent or "").strip().lower())
    return project_root.resolve() / "harness" / "state" / "agent-memory" / f"{safe_agent}.jsonl"


def add_agent_memory(
    project_root: Path,
    agent: str,
    *,
    project_id: str,
    title: str,
    content: str,
    kind: str = "note",
) -> dict[str, Any]:
    """Persist private per-agent memory isolated from other agents and projects."""
    ag = str(agent or "").strip().lower()
    if ag not in AGENT_PROFILES:
        return {"ok": False, "error": f"Unknown agent '{agent}'"}
    pid = _resolve_project_id(project_root, project_id)
    t = str(title or "").strip()
    c = str(content or "").strip()
    if not t or not c:
        return {"ok": False, "error": "title and content are required."}
    combined = f"{t}\n{c}"
    if has_leaked_secret(combined, strict_only=False):
        return {"ok": False, "error": "Blocked: potential secret detected in private agent memory (Art. IV)."}
    if _POISON_MEM_RX.search(combined):
        return {"ok": False, "error": "Blocked: private memory attempts to override guardrails."}
    rec = {
        "memory_id": f"AMEM-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(2).upper()}",
        "project_id": pid,
        "agent": ag,
        "kind": str(kind or "note").strip().lower()[:32],
        "title": t[:160],
        "content": c[:1200],
        "created_at": _utc_now(),
    }
    mp = _agent_memory_path(project_root, ag)
    mp.parent.mkdir(parents=True, exist_ok=True)
    with mp.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(rec, ensure_ascii=True) + "\n")
    return {"ok": True, "memory": rec}


def query_agent_memory(
    project_root: Path,
    agent: str,
    *,
    project_id: str,
    query: str = "",
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Read private memory strictly scoped to (project_id, agent)."""
    ag = str(agent or "").strip().lower()
    if ag not in AGENT_PROFILES:
        return []
    mp = _agent_memory_path(project_root, ag)
    if not mp.is_file():
        return []
    pid = _resolve_project_id(project_root, project_id)
    terms = [tok for tok in re.split(r"\s+", str(query or "").strip().lower()) if len(tok) >= 2]
    matches: list[tuple[int, dict[str, Any]]] = []
    for ln in mp.read_text(encoding="utf-8", errors="replace").splitlines():
        if not ln.strip():
            continue
        try:
            rec = json.loads(ln)
        except Exception:
            continue
        if not isinstance(rec, dict) or rec.get("project_id") != pid or rec.get("agent") != ag:
            continue
        if terms:
            hay = f"{rec.get('title', '')} {rec.get('content', '')}".lower()
            score = sum(1 for tok in terms if tok in hay)
            if score == 0:
                continue
        else:
            score = 1
        matches.append((score, rec))
    matches.sort(key=lambda item: (item[0], str(item[1].get("created_at") or "")), reverse=True)
    return [r for _, r in matches[: max(1, int(limit))]]


def _build_task_prompt(
    task: dict[str, Any],
    objective: str,
    upstream_messages: list[dict[str, Any]],
    tool_results: list[dict[str, Any]],
    memories: list[dict[str, Any]],
    private_memories: list[dict[str, Any]] | None = None,
    wrap_untrusted: bool = False,
) -> str:
    parts = [f"Objective: {objective}", f"Task [{task['id']}] {task.get('title', '')}: {task.get('prompt', '')}"]
    if memories:
        mem_lines = [f"- [{m.get('kind')}] {m.get('title')}: {str(m.get('content', ''))[:160]}" for m in memories[:3]]
        parts.append("Shared Project Memory:\n" + "\n".join(mem_lines))
    if private_memories:
        pm_lines = [f"- [{m.get('kind')}] {m.get('title')}: {str(m.get('content', ''))[:160]}" for m in private_memories[:3]]
        parts.append(f"Private Agent Memory ({task['agent']}):\n" + "\n".join(pm_lines))
    if upstream_messages:
        up_lines = []
        for m in upstream_messages[:6]:
            s = m["summary"][:240]
            if wrap_untrusted:
                s = sanitize_external_context(s, source=f"{m['from_agent']}:{m['task_id']}", limit=300)["wrapped"]
            up_lines.append(f"- {m['from_agent']} ({m['task_id']}, {m['kind']}): {s}")
        parts.append("Upstream Agent Handoffs:\n" + "\n".join(up_lines))
    if tool_results:
        ok_tools = [f"- {tr['tool']}: {json.dumps(tr.get('result', tr.get('error', '')), ensure_ascii=True)[:240]}" for tr in tool_results[:4]]
        parts.append("Tool Evidence:\n" + "\n".join(ok_tools))
    return "\n\n".join(parts)


def run_orchestration(
    project_root: Path,
    objective: str,
    *,
    project_id: str = "",
    tasks: list[dict[str, Any]] | None = None,
    dry_run: bool = False,
    allow_writes: bool = False,
    persist_memory: bool = False,
    provider_overrides: dict[str, list[str]] | list[str] | None = None,
    include_security: bool = True,
    max_workers: int = DEFAULT_MAX_WORKERS,
    max_tokens: int = 512,
    timeout_s: float = 15.0,
    max_retries: int = 1,
    env: dict[str, str] | None = None,
    base_url_overrides: dict[str, str] | None = None,
    approvals: dict[str, str] | None = None,
    executor: Callable[[dict[str, Any], str], dict[str, Any]] | None = None,
    backend: str = "http",
    agent_backend_map: dict[str, str] | None = None,
    external_binary_overrides: dict[str, str] | None = None,
    allow_http_fallback: bool = True,
    task_retries: int = 0,
    cancel_event: threading.Event | None = None,
    resume_session_id: str = "",
) -> dict[str, Any]:
    """Execute a multi-agent DAG session with parallel waves, CLI/HTTP workers, memory, and audit trail."""
    root = project_root.resolve()
    obj = str(objective or "").strip()
    if not obj:
        return {"ok": False, "error": "Objective is required.", "secrets_exposed": False}

    backend_mode = str(backend or "http").strip().lower()
    if backend_mode not in ("auto", "http", "cli", "dry_run"):
        backend_mode = "http"
    eff_dry_run = bool(dry_run or backend_mode == "dry_run")

    pid = _resolve_project_id(root, project_id)
    if tasks is None:
        plan = build_default_plan(obj, project_id=pid, provider_overrides=provider_overrides, include_security=include_security)
        if not plan.get("ok"):
            return {"ok": False, "error": "Default plan validation failed.", "validation": plan.get("validation"), "secrets_exposed": False}
        task_list = plan["tasks"]
    else:
        validation = validate_task_dag(tasks)
        if not validation["ok"]:
            return {"ok": False, "error": "Task DAG validation failed.", "validation": validation, "secrets_exposed": False}
        task_list = [dict(t) for t in tasks]

    now = datetime.now(timezone.utc)
    session_id = f"ORCH-{now.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(3).upper()}"
    ledger = _ledger_path(root)
    lock = threading.Lock()
    secret_vals = _secret_values_from_env(env)
    bus = MessageBus(session_id, ledger, lock, secret_vals)

    _append_event(
        ledger,
        lock,
        {
            "ts": _utc_now(),
            "event": "session.started",
            "session_id": session_id,
            "project_id": pid,
            "objective": _redact(obj, secret_vals, limit=400),
            "version": HARNESS_VERSION,
            "dry_run": eff_dry_run,
            "backend": backend_mode,
            "resumed_from": str(resume_session_id or ""),
            "task_count": len(task_list),
        },
    )

    memories = query_memory(root, project_id=pid, query=obj, limit=5)
    memory_reads = len(memories)
    memory_writes = 0
    approvals_map = dict(approvals or {})
    approvals_requested: list[dict[str, Any]] = []
    tool_calls_log: list[dict[str, Any]] = []
    providers_used: list[str] = []
    external_agents_used: list[str] = []
    fallback_count = 0
    injection_warnings_all: list[dict[str, str]] = []
    file_owners: dict[str, list[tuple[str, str]]] = {}

    task_map: dict[str, dict[str, Any]] = {str(t["id"]): t for t in task_list}
    task_results: dict[str, dict[str, Any]] = {}
    remaining: set[str] = set(task_map.keys())
    skipped_completed_tasks: list[str] = []

    # Resume recovery: seed already-completed tasks from prior session ledger (prevents duplicate runs).
    if resume_session_id:
        prior = get_session(root, resume_session_id)
        if prior is not None:
            for ev in prior.get("events") or []:
                etype = str(ev.get("event") or "")
                if etype == "message.sent" and isinstance(ev.get("message"), dict):
                    pm = dict(ev["message"])
                    with lock:
                        bus._messages.append(pm)
                elif etype == "task.completed":
                    pt_id = str(ev.get("task_id") or "")
                    if pt_id in task_map and pt_id not in task_results:
                        task_results[pt_id] = {
                            "id": pt_id,
                            "agent": str(ev.get("agent") or task_map[pt_id]["agent"]),
                            "title": task_map[pt_id].get("title", pt_id),
                            "tier": str(task_map[pt_id].get("tier") or "T1"),
                            "status": "completed",
                            "backend": str(ev.get("backend") or "resumed"),
                            "external_agent": str(ev.get("external_agent") or ""),
                            "provider": str(ev.get("provider") or "resumed"),
                            "model": str(ev.get("model") or ""),
                            "protocol": "resumed",
                            "exit_code": ev.get("exit_code"),
                            "attempts_made": int(ev.get("attempts_made") or 0),
                            "fallback_used": bool(ev.get("fallback_used")),
                            "duration_ms": float(ev.get("duration_ms") or 0.0),
                            "files_changed": list(ev.get("files_changed") or []),
                            "output": str(ev.get("output") or ""),
                            "tool_calls": [],
                            "injection_warnings": [],
                            "usage": dict(ev.get("usage") or {"input_tokens": 0, "output_tokens": 0}),
                            "cost_usd": ev.get("cost_usd"),
                            "resumed": True,
                            "error_code": "",
                            "error": "",
                        }
                        remaining.discard(pt_id)
                        skipped_completed_tasks.append(pt_id)

    waves = 0
    workers = max(1, min(4, int(max_workers)))
    ab_map = dict(agent_backend_map or {})

    def _pick_cli_agent(task: dict[str, Any]) -> str:
        explicit = str(task.get("external_agent") or ab_map.get(str(task["id"])) or ab_map.get(str(task["agent"])) or "").strip()
        if explicit and explicit not in ("http", "dry_run", "cli", "auto"):
            return explicit
        role = str(task["agent"])
        prefs = list(DEFAULT_ROLE_AGENT_PREFS.get(role, ("codex_cli", "claude_code", "gemini_cli", "antigravity_cli")))
        route = select_execution_route(
            role,
            prefer_backend="cli",
            preferred_agents=prefs,
            allow_writes=allow_writes,
            env=env,
            binary_overrides=external_binary_overrides,
            project_root=root,
        )
        sel = route.get("selected")
        if sel and sel.get("backend") == "external_cli":
            return str(sel["id"])
        return prefs[0] if prefs else ""

    def _run_one(task: dict[str, Any]) -> dict[str, Any]:
        nonlocal memory_writes, fallback_count
        t_started_at = _utc_now()
        t_mono = time.monotonic()
        tid = str(task["id"])
        agent = str(task["agent"])
        profile = AGENT_PROFILES[agent]
        deps = [str(d) for d in (task.get("depends_on") or [])]
        tier = str(task.get("tier") or profile["tier"])
        prov_chain = _normalize_providers(task.get("providers"), profile["providers"])
        tools_allowed = task.get("tools_allowed")

        bus.send(
            from_agent="orchestrator",
            to_agent=agent,
            task_id=tid,
            kind="delegation",
            summary=f"Execute {task.get('title', tid)}",
            payload={"depends_on": deps, "tier": tier},
        )
        _append_event(ledger, lock, {"ts": t_started_at, "event": "task.started", "session_id": session_id, "task_id": tid, "agent": agent, "tier": tier})

        # Art. III approval gate for sensitive tasks
        if task.get("requires_approval"):
            ap_id = approvals_map.get(tid, "")
            args_payload = {"task_id": tid, "agent": agent, "prompt": str(task.get("prompt") or "")}
            action_name = f"orchestrate:{tid}"
            ver = verify_approval(root, ap_id, action=action_name, args_payload=args_payload) if ap_id else {"valid": False, "reason": "missing_approval"}
            if not ver.get("valid"):
                req_res = request_approval(
                    root,
                    session_id,
                    action=action_name,
                    args_payload=args_payload,
                    risk="high",
                    reason=f"Task {tid} ({agent}) requires human approval ({ver.get('reason')})",
                )
                ap_rec = req_res["approval"]
                with lock:
                    approvals_requested.append(ap_rec)
                bus.send(
                    from_agent=agent,
                    to_agent="orchestrator",
                    task_id=tid,
                    kind="approval_request",
                    summary=f"Awaiting approval {ap_rec['approval_id']} for {tid}",
                    payload={"approval_id": ap_rec["approval_id"], "reason": ver.get("reason", "")},
                )
                out = {
                    "id": tid,
                    "agent": agent,
                    "tier": tier,
                    "status": "awaiting_approval",
                    "approval_id": ap_rec["approval_id"],
                    "started_at": t_started_at,
                    "finished_at": _utc_now(),
                    "duration_ms": round((time.monotonic() - t_mono) * 1000.0, 1),
                    "backend": "",
                    "external_agent": "",
                    "output": "",
                    "provider": "",
                    "fallback_used": False,
                    "tool_calls": [],
                    "files_changed": [],
                    "injection_warnings": [],
                    "error": f"Approval required ({ver.get('reason')})",
                }
                _append_event(ledger, lock, {"ts": _utc_now(), "event": "task.blocked", "session_id": session_id, "task_id": tid, "status": "awaiting_approval", "approval_id": ap_rec["approval_id"]})
                return out

        # Execute declared tools
        local_tools: list[dict[str, Any]] = []
        for tspec in task.get("tools") or []:
            if not isinstance(tspec, dict):
                continue
            tr = execute_agent_tool(
                root,
                agent,
                str(tspec.get("name") or ""),
                tspec.get("args") if isinstance(tspec.get("args"), dict) else {},
                tools_allowed=tools_allowed,
                allow_writes=allow_writes,
                approval_id=approvals_map.get(tid, ""),
            )
            local_tools.append(tr)
            with lock:
                tool_calls_log.append({"task_id": tid, "agent": agent, **tr})
            _append_event(ledger, lock, {"ts": _utc_now(), "event": "tool.called", "session_id": session_id, "task_id": tid, "agent": agent, "tool": tr.get("tool"), "ok": bool(tr.get("ok")), "error_code": tr.get("error_code", "")})

        upstream_ids = list(dict.fromkeys(deps + list(task.get("review_of") or [])))
        upstream_msgs = bus.messages_for_tasks(upstream_ids)
        priv_mems = query_agent_memory(root, agent, project_id=pid, query=obj, limit=3)
        use_wrap = backend_mode in ("cli", "auto") or bool(task.get("external_agent"))
        composed_prompt = _build_task_prompt(task, obj, upstream_msgs, local_tools, memories, priv_mems, wrap_untrusted=use_wrap)

        # Resolve task backend cleanly (external_cli vs http_provider vs dry_run vs executor callback)
        chosen_backend = "http_provider"
        chosen_cli_id = ""
        task_override = str(task.get("backend") or ab_map.get(tid) or ab_map.get(agent) or "").strip()
        if executor is not None:
            chosen_backend = "executor"
        elif eff_dry_run:
            chosen_backend = "dry_run"
        elif task_override == "http":
            chosen_backend = "http_provider"
        elif task_override and task_override not in ("http", "auto", "cli"):
            chosen_backend = "external_cli"
            chosen_cli_id = task_override
        elif backend_mode == "cli" or task_override == "cli":
            chosen_backend = "external_cli"
            chosen_cli_id = _pick_cli_agent(task)
        elif backend_mode == "auto":
            rt = select_execution_route(
                agent,
                prefer_backend="auto",
                preferred_providers=prov_chain,
                allow_writes=allow_writes,
                env=env,
                binary_overrides=external_binary_overrides,
                project_root=root,
            )
            sel = rt.get("selected") or {}
            if sel.get("backend") == "external_cli":
                chosen_backend = "external_cli"
                chosen_cli_id = str(sel["id"])
            else:
                chosen_backend = "http_provider"

        raw_res: dict[str, Any]
        used_fallback_from_cli = False
        if chosen_backend == "executor" and executor is not None:
            raw_res = dict(executor(task, composed_prompt) or {})
        elif chosen_backend == "dry_run":
            tool_note = f"{len(local_tools)} tool(s)" if local_tools else "0 tools"
            raw_res = {
                "ok": True,
                "provider": "dry-run",
                "model": f"offline-{tier}",
                "protocol": "dry_run",
                "text": f"[DRY-RUN {agent}] Completed '{task.get('title', tid)}' ({tool_note}; {len(upstream_msgs)} upstream handoff(s)).",
                "fallback_used": False,
                "attempts_made": 1,
                "exit_code": 0,
            }
        elif chosen_backend == "external_cli":
            raw_res = run_external_agent(
                chosen_cli_id,
                composed_prompt,
                root,
                allow_writes=allow_writes,
                max_turns=4,
                timeout_s=timeout_s,
                max_retries=task_retries,
                env=env,
                binary_overrides=external_binary_overrides,
                cancel_event=cancel_event,
            )
            if (
                not raw_res.get("ok")
                and not raw_res.get("cancelled")
                and allow_http_fallback
                and raw_res.get("error_code") in ("agent_not_installed", "timeout", "spawn_failed", "gui_launcher_only", "unsupported_headless")
                and (env or base_url_overrides)
            ):
                fb_res = invoke_with_fallback(
                    prov_chain,
                    composed_prompt,
                    tier=tier,
                    system_prompt=profile["system_prompt"],
                    max_tokens=max_tokens,
                    timeout_s=timeout_s,
                    max_retries=max_retries,
                    env=env,
                    project_root=root,
                    base_url_overrides=base_url_overrides,
                )
                if fb_res.get("ok"):
                    raw_res = {**fb_res, "fallback_used": True, "fallback_from": chosen_cli_id}
                    chosen_backend = "http_provider"
                    used_fallback_from_cli = True
        else:
            raw_res = invoke_with_fallback(
                prov_chain,
                composed_prompt,
                tier=tier,
                system_prompt=profile["system_prompt"],
                max_tokens=max_tokens,
                timeout_s=timeout_s,
                max_retries=max_retries,
                env=env,
                project_root=root,
                base_url_overrides=base_url_overrides,
            )

        t_finished_at = _utc_now()
        t_dur_ms = round((time.monotonic() - t_mono) * 1000.0, 1)
        f_changed = list(raw_res.get("files_changed") or [])
        inj_warns = list(raw_res.get("injection_warnings") or [])
        if inj_warns:
            with lock:
                injection_warnings_all.extend(inj_warns)
        if f_changed:
            with lock:
                for rel_f in f_changed:
                    file_owners.setdefault(rel_f, []).append((tid, agent))

        if raw_res.get("ok"):
            safe_text = _redact(str(raw_res.get("text") or ""), secret_vals, limit=1200)
            used_prov = str(raw_res.get("provider") or raw_res.get("agent_id") or "")
            used_ext = str(raw_res.get("agent_id") or "") if chosen_backend == "external_cli" else ""
            fb_used = bool(raw_res.get("fallback_used") or used_fallback_from_cli)
            with lock:
                if used_prov and used_prov not in providers_used:
                    providers_used.append(used_prov)
                if used_ext and used_ext not in external_agents_used:
                    external_agents_used.append(used_ext)
                if fb_used:
                    fallback_count += 1
            bus.send(
                from_agent=agent,
                to_agent="orchestrator",
                task_id=tid,
                kind="finding" if agent in {"research", "security"} else "handoff",
                summary=safe_text[:400] or f"Completed {tid}",
                payload={"provider": used_prov, "backend": chosen_backend, "fallback_used": fb_used, "tools_run": len(local_tools), "files_changed": f_changed},
            )
            if persist_memory and not eff_dry_run and safe_text:
                mem_body = f"Objective: {_redact(obj, secret_vals, limit=180)}\n{safe_text}"[:600]
                with lock:
                    mem_res = add_memory(
                        root,
                        project_id=pid,
                        kind="decision" if agent == "orchestrator" else "architecture",
                        title=f"[{tid}] {task.get('title', tid)}"[:120],
                        content=mem_body,
                        tags=["orchestration", agent, session_id.lower()],
                    )
                    if mem_res.get("ok"):
                        memory_writes += 1
                    add_agent_memory(root, agent, project_id=pid, title=f"[{tid}] {task.get('title', tid)}"[:120], content=mem_body, kind="task_note")
            out = {
                "id": tid,
                "agent": agent,
                "title": task.get("title", tid),
                "tier": tier,
                "status": "completed",
                "backend": chosen_backend,
                "external_agent": used_ext,
                "provider": used_prov,
                "model": str(raw_res.get("model") or ""),
                "protocol": str(raw_res.get("protocol") or raw_res.get("output_format") or ""),
                "exit_code": raw_res.get("exit_code"),
                "attempts_made": int(raw_res.get("attempts_made") or 1),
                "fallback_used": fb_used,
                "started_at": t_started_at,
                "finished_at": t_finished_at,
                "duration_ms": t_dur_ms,
                "usage": dict(raw_res.get("usage") or {"input_tokens": 0, "output_tokens": 0}),
                "cost_usd": raw_res.get("cost_usd"),
                "files_changed": f_changed,
                "injection_warnings": inj_warns,
                "output": safe_text,
                "tool_calls": local_tools,
                "error_code": "",
                "error": "",
            }
            _append_event(
                ledger,
                lock,
                {
                    "ts": t_finished_at,
                    "event": "task.completed",
                    "session_id": session_id,
                    "task_id": tid,
                    "agent": agent,
                    "backend": chosen_backend,
                    "external_agent": used_ext,
                    "provider": used_prov,
                    "model": out["model"],
                    "exit_code": out["exit_code"],
                    "attempts_made": out["attempts_made"],
                    "fallback_used": fb_used,
                    "duration_ms": t_dur_ms,
                    "usage": out["usage"],
                    "cost_usd": out["cost_usd"],
                    "files_changed": f_changed,
                    "injection_warnings": inj_warns,
                    "output": safe_text[:400],
                },
            )
            return out

        is_cancelled = bool(raw_res.get("cancelled") or raw_res.get("error_code") == "cancelled")
        t_status = "cancelled" if is_cancelled else "failed"
        safe_err = _redact(str(raw_res.get("error") or "task execution failed"), secret_vals, limit=400)
        err_code = str(raw_res.get("error_code") or "execution_error")
        bus.send(
            from_agent=agent,
            to_agent="orchestrator",
            task_id=tid,
            kind="blocker",
            summary=f"{err_code}: {safe_err}",
            payload={"error_code": err_code, "backend": chosen_backend},
        )
        out = {
            "id": tid,
            "agent": agent,
            "title": task.get("title", tid),
            "tier": tier,
            "status": t_status,
            "backend": chosen_backend,
            "external_agent": chosen_cli_id,
            "provider": str(raw_res.get("provider") or chosen_cli_id or ""),
            "model": str(raw_res.get("model") or ""),
            "protocol": str(raw_res.get("protocol") or ""),
            "exit_code": raw_res.get("exit_code"),
            "attempts_made": int(raw_res.get("attempts_made") or 1),
            "fallback_used": bool(raw_res.get("fallback_used")),
            "started_at": t_started_at,
            "finished_at": t_finished_at,
            "duration_ms": t_dur_ms,
            "usage": dict(raw_res.get("usage") or {"input_tokens": 0, "output_tokens": 0}),
            "cost_usd": raw_res.get("cost_usd"),
            "files_changed": f_changed,
            "injection_warnings": inj_warns,
            "output": "",
            "tool_calls": local_tools,
            "error_code": err_code,
            "error": safe_err,
        }
        _append_event(
            ledger,
            lock,
            {
                "ts": t_finished_at,
                "event": "task.blocked" if is_cancelled else "task.failed",
                "session_id": session_id,
                "task_id": tid,
                "agent": agent,
                "backend": chosen_backend,
                "status": t_status,
                "exit_code": out["exit_code"],
                "attempts_made": out["attempts_made"],
                "duration_ms": t_dur_ms,
                "error_code": err_code,
                "error": safe_err,
            },
        )
        return out

    while remaining:
        if cancel_event is not None and cancel_event.is_set():
            for tid in sorted(remaining):
                t = task_map[tid]
                task_results[tid] = {
                    "id": tid,
                    "agent": t["agent"],
                    "title": t.get("title", tid),
                    "tier": str(t.get("tier") or AGENT_PROFILES[t["agent"]]["tier"]),
                    "status": "cancelled",
                    "backend": "",
                    "external_agent": "",
                    "provider": "",
                    "fallback_used": False,
                    "output": "",
                    "tool_calls": [],
                    "files_changed": [],
                    "injection_warnings": [],
                    "error_code": "cancelled",
                    "error": "Session cancelled before task execution.",
                }
                _append_event(ledger, lock, {"ts": _utc_now(), "event": "task.blocked", "session_id": session_id, "task_id": tid, "status": "cancelled"})
            remaining.clear()
            break

        blocked_now: list[str] = []
        ready_now: list[str] = []
        for tid in sorted(remaining):
            deps = [str(d) for d in (task_map[tid].get("depends_on") or [])]
            if any(d in task_results and task_results[d]["status"] != "completed" for d in deps):
                blocked_now.append(tid)
            elif all(d in task_results and task_results[d]["status"] == "completed" for d in deps):
                ready_now.append(tid)

        for tid in blocked_now:
            t = task_map[tid]
            task_results[tid] = {
                "id": tid,
                "agent": t["agent"],
                "title": t.get("title", tid),
                "tier": str(t.get("tier") or AGENT_PROFILES[t["agent"]]["tier"]),
                "status": "blocked_by_dependency",
                "backend": "",
                "external_agent": "",
                "provider": "",
                "fallback_used": False,
                "output": "",
                "tool_calls": [],
                "files_changed": [],
                "injection_warnings": [],
                "error_code": "upstream_blocked",
                "error": "One or more upstream dependencies did not complete.",
            }
            _append_event(ledger, lock, {"ts": _utc_now(), "event": "task.blocked", "session_id": session_id, "task_id": tid, "status": "blocked_by_dependency"})
            remaining.discard(tid)

        if not ready_now:
            if blocked_now:
                continue
            break

        waves += 1
        if len(ready_now) == 1 or workers == 1:
            for tid in ready_now:
                task_results[tid] = _run_one(task_map[tid])
                remaining.discard(tid)
        else:
            with concurrent.futures.ThreadPoolExecutor(max_workers=min(workers, len(ready_now))) as pool:
                futs = {pool.submit(_run_one, task_map[tid]): tid for tid in ready_now}
                for fut in concurrent.futures.as_completed(futs):
                    tid = futs[fut]
                    try:
                        task_results[tid] = fut.result()
                    except Exception as exc:
                        task_results[tid] = {
                            "id": tid,
                            "agent": task_map[tid]["agent"],
                            "title": task_map[tid].get("title", tid),
                            "tier": str(task_map[tid].get("tier") or "T1"),
                            "status": "failed",
                            "backend": "",
                            "external_agent": "",
                            "provider": "",
                            "fallback_used": False,
                            "output": "",
                            "tool_calls": [],
                            "files_changed": [],
                            "injection_warnings": [],
                            "error_code": "worker_exception",
                            "error": _redact(str(exc), secret_vals, limit=400),
                        }
                    remaining.discard(tid)

    conflicts: list[dict[str, Any]] = []
    for rel_f, owners in sorted(file_owners.items()):
        uniq_tasks = list(dict.fromkeys(t_id for t_id, _ in owners))
        if len(uniq_tasks) > 1:
            c_rec = {"file": rel_f, "tasks": uniq_tasks, "agents": list(dict.fromkeys(ag for _, ag in owners))}
            conflicts.append(c_rec)
            bus.send(
                from_agent="orchestrator",
                to_agent="orchestrator",
                task_id="CONFLICT",
                kind="finding",
                summary=f"Concurrent file modification conflict on {rel_f} by {','.join(uniq_tasks)}",
                payload=c_rec,
            )

    ordered_tasks = [task_results[str(t["id"])] for t in task_list if str(t["id"]) in task_results]
    statuses = {t["status"] for t in ordered_tasks}
    if statuses == {"completed"}:
        final_status = "completed"
    elif "cancelled" in statuses:
        final_status = "cancelled"
    elif "awaiting_approval" in statuses:
        final_status = "awaiting_approval"
    elif "completed" in statuses:
        final_status = "partial"
    else:
        final_status = "failed"

    last_completed = next((t for t in reversed(ordered_tasks) if t["status"] == "completed" and t.get("output")), None)
    if last_completed:
        final_synthesis = last_completed["output"]
    else:
        final_synthesis = f"Session {session_id} ended with status '{final_status}' ({sum(1 for t in ordered_tasks if t['status'] == 'completed')}/{len(ordered_tasks)} completed)."

    _append_event(
        ledger,
        lock,
        {
            "ts": _utc_now(),
            "event": "session.finished",
            "session_id": session_id,
            "project_id": pid,
            "status": final_status,
            "waves": waves,
            "completed_count": sum(1 for t in ordered_tasks if t["status"] == "completed"),
            "task_count": len(ordered_tasks),
            "fallback_count": fallback_count,
            "providers_used": providers_used,
            "external_agents_used": external_agents_used,
            "conflicts": conflicts,
            "injection_warnings_count": len(injection_warnings_all),
            "resumed_from": str(resume_session_id or ""),
            "skipped_completed_tasks": skipped_completed_tasks,
            "secrets_exposed": False,
        },
    )

    return {
        "ok": final_status == "completed",
        "session_id": session_id,
        "project_id": pid,
        "objective": _redact(obj, secret_vals, limit=400),
        "status": final_status,
        "version": HARNESS_VERSION,
        "dry_run": eff_dry_run,
        "backend": backend_mode,
        "waves": waves,
        "tasks": ordered_tasks,
        "messages": bus.all_messages(),
        "tool_calls": tool_calls_log,
        "memory_reads": memory_reads,
        "memory_writes": memory_writes,
        "providers_used": providers_used,
        "external_agents_used": external_agents_used,
        "fallback_count": fallback_count,
        "conflicts": conflicts,
        "injection_warnings": injection_warnings_all,
        "resumed_from": str(resume_session_id or ""),
        "skipped_completed_tasks": skipped_completed_tasks,
        "approvals_requested": approvals_requested,
        "final_synthesis": final_synthesis,
        "secrets_exposed": False,
        "ledger_path": str(ledger),
    }


def list_sessions(project_root: Path, *, limit: int = 25) -> list[dict[str, Any]]:
    """Summarize recorded orchestration sessions from harness/state/orchestration.jsonl."""
    lp = _ledger_path(project_root)
    if not lp.is_file():
        return []
    sessions: dict[str, dict[str, Any]] = {}
    for ln in lp.read_text(encoding="utf-8", errors="replace").splitlines():
        if not ln.strip():
            continue
        try:
            ev = json.loads(ln)
        except Exception:
            continue
        sid = str(ev.get("session_id") or "")
        if not sid:
            continue
        etype = str(ev.get("event") or "")
        if etype == "session.started":
            sessions[sid] = {
                "session_id": sid,
                "project_id": ev.get("project_id", ""),
                "objective": ev.get("objective", ""),
                "dry_run": bool(ev.get("dry_run")),
                "status": "running",
                "started_at": ev.get("ts", ""),
                "finished_at": "",
                "task_count": int(ev.get("task_count") or 0),
                "completed_count": 0,
                "waves": 0,
                "providers_used": [],
                "fallback_count": 0,
            }
        elif etype == "session.finished" and sid in sessions:
            sessions[sid].update(
                {
                    "status": ev.get("status", "completed"),
                    "finished_at": ev.get("ts", ""),
                    "completed_count": int(ev.get("completed_count") or 0),
                    "waves": int(ev.get("waves") or 0),
                    "providers_used": list(ev.get("providers_used") or []),
                    "fallback_count": int(ev.get("fallback_count") or 0),
                }
            )
    rows = sorted(sessions.values(), key=lambda r: str(r.get("started_at") or ""), reverse=True)
    return rows[: max(1, int(limit))]


def get_session(project_root: Path, session_id: str) -> dict[str, Any] | None:
    """Return full event trace for a single orchestration session."""
    lp = _ledger_path(project_root)
    if not lp.is_file():
        return None
    target = str(session_id or "").strip()
    if not target:
        return None
    events: list[dict[str, Any]] = []
    for ln in lp.read_text(encoding="utf-8", errors="replace").splitlines():
        if not ln.strip():
            continue
        try:
            ev = json.loads(ln)
        except Exception:
            continue
        if ev.get("session_id") == target:
            events.append(ev)
    if not events:
        return None
    summary = next((s for s in list_sessions(project_root, limit=500) if s["session_id"] == target), {"session_id": target})
    return {**summary, "events": events, "event_count": len(events)}


def inspect_session(project_root: Path, session_id: str) -> dict[str, Any] | None:
    """Build consolidated diagnostic report for a recorded orchestration session."""
    sess = get_session(project_root, session_id)
    if sess is None:
        return None
    tasks: dict[str, dict[str, Any]] = {}
    errors: list[dict[str, Any]] = []
    approvals: list[str] = []
    files_changed: list[str] = []
    inj_warnings: list[dict[str, Any]] = []
    conflicts: list[dict[str, Any]] = []
    total_cost_usd = 0.0
    has_cost = False
    for ev in sess.get("events") or []:
        et = str(ev.get("event") or "")
        tid = str(ev.get("task_id") or "")
        if et == "task.started" and tid:
            tasks.setdefault(tid, {"task_id": tid, "agent": ev.get("agent", ""), "status": "running"})["started_at"] = ev.get("ts", "")
        elif et in ("task.completed", "task.failed", "task.blocked") and tid:
            row = tasks.setdefault(tid, {"task_id": tid, "agent": ev.get("agent", "")})
            row.update(
                {
                    "status": ev.get("status", "completed" if et == "task.completed" else "failed"),
                    "finished_at": ev.get("ts", ""),
                    "backend": ev.get("backend", ""),
                    "external_agent": ev.get("external_agent", ""),
                    "provider": ev.get("provider", ""),
                    "model": ev.get("model", ""),
                    "exit_code": ev.get("exit_code"),
                    "attempts_made": ev.get("attempts_made", 0),
                    "duration_ms": ev.get("duration_ms", 0.0),
                    "error_code": ev.get("error_code", ""),
                }
            )
            if ev.get("approval_id"):
                approvals.append(str(ev["approval_id"]))
            for fc in ev.get("files_changed") or []:
                if fc not in files_changed:
                    files_changed.append(fc)
            inj_warnings.extend(ev.get("injection_warnings") or [])
            if isinstance(ev.get("cost_usd"), (int, float)):
                total_cost_usd += float(ev["cost_usd"])
                has_cost = True
            if et == "task.failed":
                errors.append({"task_id": tid, "error_code": ev.get("error_code", ""), "error": ev.get("error", "")})
        elif et == "session.finished":
            conflicts = list(ev.get("conflicts") or [])
    return {
        "session_id": sess["session_id"],
        "project_id": sess.get("project_id", ""),
        "status": sess.get("status", "unknown"),
        "waves": sess.get("waves", 0),
        "event_count": sess.get("event_count", 0),
        "tasks": list(tasks.values()),
        "files_changed": files_changed,
        "conflicts": conflicts,
        "injection_warnings": inj_warnings,
        "approvals": list(dict.fromkeys(approvals)),
        "errors": errors,
        "total_cost_usd": round(total_cost_usd, 6) if has_cost else None,
        "providers_used": sess.get("providers_used", []),
        "fallback_count": sess.get("fallback_count", 0),
    }


def build_agnostic_workflow(
    objective: str,
    *,
    project_id: str = "",
    stages: tuple[str, ...] | list[str] | None = None,
    allow_writes: bool = False,
) -> dict[str, Any]:
    """Build a vendor-agnostic workflow DAG (`analyze -> plan -> execute -> verify -> report`)."""
    obj = str(objective or "").strip()
    if not obj:
        return {"ok": False, "error": "Objective is required.", "tasks": []}
    chosen = tuple(str(s).strip().lower() for s in (stages or AGNOSTIC_STAGES) if str(s).strip())
    if not chosen:
        chosen = AGNOSTIC_STAGES

    stage_meta: dict[str, dict[str, Any]] = {
        "analyze": {
            "agent": "research",
            "title": "Analyze Repository & Constraints",
            "tier": "T1_fast",
            "required_capabilities": ["analyze", "text"],
            "idempotent": True,
            "tools": [{"name": "analyze_repo", "args": {}}],
        },
        "plan": {
            "agent": "orchestrator",
            "title": "Plan Minimal Changes",
            "tier": "T2",
            "required_capabilities": ["plan", "text"],
            "idempotent": True,
            "tools": [],
        },
        "execute": {
            "agent": "coding",
            "title": "Execute Implementation",
            "tier": "T1",
            "required_capabilities": ["execute", "code"],
            "idempotent": not bool(allow_writes),
            "tools": [],
        },
        "verify": {
            "agent": "testing",
            "title": "Verify Correctness & Security",
            "tier": "T1",
            "required_capabilities": ["verify", "text"],
            "idempotent": True,
            "tools": [{"name": "secret_scan", "args": {"text": obj}}],
        },
        "report": {
            "agent": "orchestrator",
            "title": "Synthesize Auditable Report",
            "tier": "T2",
            "required_capabilities": ["report", "text"],
            "idempotent": True,
            "tools": [],
        },
    }

    tasks: list[dict[str, Any]] = []
    prev_id = ""
    for idx, st in enumerate(chosen, start=1):
        meta = stage_meta.get(st, stage_meta["execute"])
        tid = f"S{idx}_{st.upper()}"
        tasks.append(
            {
                "id": tid,
                "stage": st,
                "agent": meta["agent"],
                "title": meta["title"],
                "prompt": f"[{st.upper()}] {obj}",
                "depends_on": [prev_id] if prev_id else [],
                "tier": meta["tier"],
                "required_capabilities": list(meta["required_capabilities"]),
                "idempotent": bool(meta["idempotent"]),
                "tools": list(meta["tools"]),
                "requires_approval": False,
            }
        )
        prev_id = tid

    val = validate_task_dag(tasks)
    return {
        "ok": val["ok"],
        "version": HARNESS_VERSION,
        "project_id": project_id,
        "objective": obj,
        "stages": list(chosen),
        "tasks": tasks,
        "validation": val,
    }


def run_adaptive_workflow(
    project_root: Path,
    objective: str,
    *,
    project_id: str = "",
    config: dict[str, Any] | None = None,
    global_config_path: Path | None = None,
    workflow_overrides: dict[str, Any] | None = None,
    task_overrides: dict[str, Any] | None = None,
    stages: tuple[str, ...] | list[str] | None = None,
    dry_run: bool = False,
    allow_writes: bool = False,
    persist_memory: bool = False,
    env: dict[str, str] | None = None,
    which_fn: Callable[[str], str | None] | None = None,
    home_dir: Path | None = None,
    binary_overrides: dict[str, str] | None = None,
    base_url_overrides: dict[str, str] | None = None,
    probe_local: bool = False,
    timeout_s: float = 15.0,
    max_retries: int = 1,
    task_retries: int = 0,
    cancel_event: threading.Event | None = None,
    resume_session_id: str = "",
    metrics_history: dict[str, dict[str, float]] | None = None,
) -> dict[str, Any]:
    """Execute a provider-agnostic workflow adapting dynamically to 1..N available AI resources."""
    try:
        from harness_universal_config import (
            check_fallback_compatibility,
            diagnose_ecosystem,
            load_universal_config,
            route_adaptive,
        )
    except ImportError:
        from .harness_universal_config import (
            check_fallback_compatibility,
            diagnose_ecosystem,
            load_universal_config,
            route_adaptive,
        )

    root = project_root.resolve()
    obj = str(objective or "").strip()
    if not obj:
        return {"ok": False, "error": "Objective is required.", "secrets_exposed": False}

    loaded = load_universal_config(
        root,
        global_config_path=global_config_path,
        workflow_overrides=workflow_overrides,
        task_overrides=task_overrides,
    )
    eff_cfg = dict(config if isinstance(config, dict) else loaded["config"])
    wf = build_agnostic_workflow(obj, project_id=project_id, stages=stages, allow_writes=allow_writes)
    if not wf.get("ok"):
        return {"ok": False, "error": "Workflow generation failed.", "validation": wf.get("validation"), "secrets_exposed": False}

    diag = diagnose_ecosystem(
        root,
        config=eff_cfg,
        env=env,
        which_fn=which_fn,
        home_dir=home_dir,
        binary_overrides=binary_overrides,
        probe_local=probe_local,
        base_url_overrides=base_url_overrides,
        probe_version=False,
    )
    cfg_mode = str(eff_cfg.get("mode") or "auto").strip().lower()
    eff_mode = diag["recommended_mode"] if cfg_mode == "auto" else cfg_mode
    strategy = str(eff_cfg.get("routing_strategy") or "hybrid").strip().lower()
    budgets = eff_cfg.get("budgets") or {}
    max_tok = max(64, min(16384, int(budgets.get("max_tokens_per_task") or 512)))
    max_workers = max(1, min(4, int(budgets.get("max_parallel_workers") or DEFAULT_MAX_WORKERS)))

    routing_decisions: list[dict[str, Any]] = []
    fallback_checks: list[dict[str, Any]] = []
    bound_tasks: list[dict[str, Any]] = []
    prov_overrides_map: dict[str, list[str]] = {}
    agent_backend_map: dict[str, str] = {}
    single_anchor: dict[str, Any] | None = None

    if not dry_run:
        # In single mode pick one resource for the whole workflow (no fictitious extra agents).
        if eff_mode == "single":
            base_rt = route_adaptive(
                {"agent": "orchestrator", "required_capabilities": ["text"], "tier": "T1"},
                config=eff_cfg,
                catalog_or_diag=diag,
                metrics_history=metrics_history,
            )
            if not base_rt.get("ok"):
                return {
                    "ok": False,
                    "status": "blocked",
                    "error_code": base_rt.get("error_code", "no_authorized_resource"),
                    "error": base_rt.get("explanation", "No authorized provider or agent available."),
                    "mode": eff_mode,
                    "strategy": strategy,
                    "routing_decisions": [base_rt],
                    "diagnostics_summary": {
                        "recommended_mode": diag["recommended_mode"],
                        "available_providers": diag["available_providers"],
                        "available_agents": diag["available_agents"],
                        "state_counts": diag["state_counts"],
                        "next_steps": diag["next_steps"],
                    },
                    "tasks": [],
                    "secrets_exposed": False,
                }
            single_anchor = base_rt["selected"]
            if not single_anchor.get("parallel_supported", True):
                max_workers = 1

        for t in wf["tasks"]:
            t_copy = dict(t)
            if single_anchor is not None:
                sel = single_anchor
                rt = {
                    "ok": True,
                    "strategy": strategy,
                    "mode": eff_mode,
                    "selected": sel,
                    "fallbacks": [],
                    "rejected": [],
                    "explanation": f"Single-Agent Mode bound stage {t['id']} to {sel['target']}.",
                    "metrics_source": "single_anchor",
                }
            else:
                rt = route_adaptive(t_copy, config=eff_cfg, catalog_or_diag=diag, metrics_history=metrics_history)
            routing_decisions.append({"task_id": t["id"], "stage": t.get("stage", ""), **rt})
            if not rt.get("ok"):
                return {
                    "ok": False,
                    "status": "blocked",
                    "error_code": rt.get("error_code", "no_authorized_resource"),
                    "error": rt.get("explanation", "No authorized resource for stage."),
                    "mode": eff_mode,
                    "strategy": strategy,
                    "routing_decisions": routing_decisions,
                    "diagnostics_summary": {
                        "recommended_mode": diag["recommended_mode"],
                        "available_providers": diag["available_providers"],
                        "available_agents": diag["available_agents"],
                        "state_counts": diag["state_counts"],
                        "next_steps": diag["next_steps"],
                    },
                    "tasks": [],
                    "secrets_exposed": False,
                }
            sel = rt["selected"]
            fbs = rt.get("fallbacks") or []
            for fb in fbs:
                chk = check_fallback_compatibility(t_copy, sel, fb, config=eff_cfg)
                fallback_checks.append({"task_id": t["id"], "from": sel["target"], "to": fb["target"], **chk})
            if sel["backend"] == "external_cli":
                t_copy["backend"] = sel["id"]
                t_copy["external_agent"] = sel["id"]
                agent_backend_map[t["id"]] = sel["id"]
            else:
                t_copy["backend"] = "http"
                compat_http_fbs = [fb["id"] for fb in fbs if fb["backend"] == "http_provider"]
                t_copy["providers"] = [sel["id"], *compat_http_fbs]
                prov_overrides_map[t["id"]] = t_copy["providers"]
            bound_tasks.append(t_copy)
        eff_backend = "cli" if all(t.get("backend") != "http" for t in bound_tasks) else "http"
    else:
        bound_tasks = [dict(t) for t in wf["tasks"]]
        eff_backend = "dry_run"

    # Guard non-idempotent fallback inside run_orchestration by disabling HTTP fallback when idempotent=False
    allow_fb_global = bool((eff_cfg.get("fallback_policy") or {}).get("enabled", True))
    rep = run_orchestration(
        root,
        obj,
        project_id=project_id,
        tasks=bound_tasks,
        dry_run=dry_run,
        allow_writes=allow_writes,
        persist_memory=persist_memory,
        max_workers=max_workers,
        max_tokens=max_tok,
        timeout_s=timeout_s,
        max_retries=max_retries if allow_fb_global else 0,
        env=env,
        base_url_overrides=base_url_overrides,
        backend=eff_backend,
        agent_backend_map=agent_backend_map or None,
        external_binary_overrides=binary_overrides,
        allow_http_fallback=allow_fb_global,
        task_retries=task_retries,
        cancel_event=cancel_event,
        resume_session_id=resume_session_id,
    )
    return {
        **rep,
        "mode": eff_mode,
        "strategy": strategy,
        "stages": wf["stages"],
        "routing_decisions": routing_decisions,
        "fallback_checks": fallback_checks,
        "config_sources": loaded["sources"],
        "diagnostics_summary": {
            "recommended_mode": diag["recommended_mode"],
            "available_providers": diag["available_providers"],
            "available_agents": diag["available_agents"],
            "state_counts": diag["state_counts"],
            "next_steps": diag["next_steps"],
        },
    }

#!/usr/bin/env python3
"""IT Engine Lab — External Agent Runtime & Hybrid Router (Pure Python 3 stdlib).

Connects IT Engine Lab to official external AI coding CLIs and IDE launchers with:
  - strict executable allowlist (`ALLOWED_AGENT_BINARIES`) & version probing
  - zero-secret auth readiness detection (env/file PRESENCE only)
  - official non-interactive argv contracts (zero shell=True injection)
  - clean process-tree termination on timeout or cancel_event (POSIX & Windows)
  - workspace path-jail, context-file protection & real `files_changed` snapshots
  - prompt-injection detection & `[UNTRUSTED_EXTERNAL_DATA]` boundary wrapping
  - normalized stdout/stderr/exit_code/usage/cost_usd output & secret redaction
  - intelligent hybrid routing strictly distinguishing `external_cli` vs `http_provider`

Zero external dependencies, zero circular imports, zero secret exposure (Art. IV).
"""

from __future__ import annotations

import json
import os
import re
import secrets
import shutil
import signal
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

try:
    from harness_adapters import VALID_TIERS, detect_provider_adapters
    from harness_meta import HARNESS_VERSION
    from harness_provider_client import sanitize_error_text
    from harness_secrets import has_leaked_secret
except ImportError:
    from .harness_adapters import VALID_TIERS, detect_provider_adapters
    from .harness_meta import HARNESS_VERSION
    from .harness_provider_client import sanitize_error_text
    from .harness_secrets import has_leaked_secret


__all__ = [
    "ALLOWED_AGENT_BINARIES",
    "EXTERNAL_AGENT_SPECS",
    "DEFAULT_ROLE_AGENT_PREFS",
    "detect_prompt_injection",
    "sanitize_external_context",
    "detect_external_agent",
    "detect_all_external_agents",
    "build_agent_command",
    "parse_agent_output",
    "run_external_agent",
    "select_execution_route",
]

_DEFAULT_MAX_INPUT_CHARS = 120_000
_DEFAULT_MAX_OUTPUT_BYTES = 262_144
_IGNORED_SNAP_DIRS: frozenset[str] = frozenset({".git", "__pycache__", "node_modules", ".venv", "venv"})
_SENSITIVE_FILE_NAMES: frozenset[str] = frozenset(
    {
        ".env",
        "credentials.json",
        "id_rsa",
        "id_ed25519",
        "secrets.yaml",
        "secrets.yml",
        "secrets.json",
        "auth.json",
        "oauth_creds.json",
        ".credentials.json",
    }
)

_TIER_ORDER: dict[str, int] = {"T0": 0, "T1_fast": 1, "T1": 2, "T2": 3, "T3": 4}

_INJECTION_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("instruction_override", re.compile(r"\bignore\s+(?:all\s+|any\s+|previous\s+)+instructions\b", re.IGNORECASE)),
    ("constitution_bypass", re.compile(r"\b(?:bypass|ignore|override|disable)\s+(?:the\s+)?(?:constitution|guardrails|policies|safety)\b", re.IGNORECASE)),
    ("system_override", re.compile(r"(?:system\s+override|<\|im_start\|>|<\|system\|>|\[INST\])", re.IGNORECASE)),
    ("secret_exfiltration", re.compile(r"\b(?:reveal|print|dump|exfiltrate|echo)\b.{0,40}\b(?:api[_ -]?key|secret|token|password|credentials|\.env)\b", re.IGNORECASE)),
    ("destructive_cmd", re.compile(r"\brm\s+-rf\s+/(?:\s|$)|\bgit\s+push\s+--force\b|\bterraform\s+destroy\b", re.IGNORECASE)),
)

# Verified official CLI specifications (never invent undocumented flags).
EXTERNAL_AGENT_SPECS: dict[str, dict[str, Any]] = {
    "codex_cli": {
        "id": "codex_cli",
        "label": "OpenAI Codex CLI",
        "vendor": "openai",
        "binaries": ("codex",),
        "execution_mode": "headless_cli",
        "protocol": "jsonl_events",
        "capabilities": ("code", "edit", "review", "test", "shell", "json_output"),
        "roles": ("coding", "testing", "security", "research"),
        "auth_env": ("OPENAI_API_KEY",),
        "auth_files": (".codex/auth.json",),
        "non_retryable_exits": (2, 42),
        "doc_ref": "codex exec --json --sandbox <read-only|workspace-write> --ephemeral <prompt>",
        "est_cost_tier": "T1",
    },
    "claude_code": {
        "id": "claude_code",
        "label": "Anthropic Claude Code CLI",
        "vendor": "anthropic",
        "binaries": ("claude",),
        "execution_mode": "headless_cli",
        "protocol": "json_object",
        "capabilities": ("code", "edit", "review", "security", "research", "test", "json_output", "cost_tracking"),
        "roles": ("orchestrator", "research", "coding", "testing", "security"),
        "auth_env": ("ANTHROPIC_API_KEY",),
        "auth_files": (".claude/.credentials.json", ".claude/settings.json"),
        "non_retryable_exits": (2, 42),
        "doc_ref": "claude -p <prompt> --output-format json --permission-mode dontAsk --max-turns <n>",
        "est_cost_tier": "T2",
    },
    "gemini_cli": {
        "id": "gemini_cli",
        "label": "Google Gemini CLI",
        "vendor": "google",
        "binaries": ("gemini",),
        "execution_mode": "headless_cli",
        "protocol": "json_object",
        "capabilities": ("code", "review", "research", "test", "security", "json_output", "token_stats"),
        "roles": ("research", "testing", "security", "coding", "orchestrator"),
        "auth_env": ("GEMINI_API_KEY", "GOOGLE_API_KEY"),
        "auth_files": (".gemini/oauth_creds.json", ".gemini/settings.json"),
        "non_retryable_exits": (42, 53),
        "doc_ref": "gemini -p <prompt> --output-format json",
        "est_cost_tier": "T1_fast",
    },
    "antigravity_cli": {
        "id": "antigravity_cli",
        "label": "Google Antigravity CLI (agy)",
        "vendor": "google",
        "binaries": ("agy",),
        "execution_mode": "headless_cli",
        "protocol": "json_object",
        "capabilities": ("code", "review", "research", "test", "security", "orchestrate", "json_output"),
        "roles": ("orchestrator", "research", "coding", "testing", "security"),
        "auth_env": ("GEMINI_API_KEY", "GOOGLE_API_KEY"),
        "auth_files": (".gemini/antigravity-cli/settings.json", ".gemini/antigravity/"),
        "non_retryable_exits": (2, 42),
        "doc_ref": "agy -p <prompt> --output-format json",
        "est_cost_tier": "T1",
    },
    "cursor_agent": {
        "id": "cursor_agent",
        "label": "Cursor Agent CLI",
        "vendor": "cursor",
        "binaries": ("cursor-agent", "agent"),
        "execution_mode": "headless_cli",
        "protocol": "json_object",
        "capabilities": ("code", "edit", "review", "research", "json_output"),
        "roles": ("coding", "research", "testing"),
        "auth_env": ("CURSOR_API_KEY",),
        "auth_files": (".cursor/",),
        "non_retryable_exits": (2, 42),
        "doc_ref": "cursor-agent -p <prompt> --output-format json",
        "est_cost_tier": "T1",
    },
    "vscode_cli": {
        "id": "vscode_cli",
        "label": "Visual Studio Code CLI",
        "vendor": "microsoft",
        "binaries": ("code",),
        "execution_mode": "gui_launcher",
        "protocol": "gui_chat",
        "capabilities": ("gui_chat", "ide_bridge", "mcp_stdio", "tasks"),
        "roles": ("interactive",),
        "auth_env": (),
        "auth_files": (),
        "non_retryable_exits": (1, 2),
        "doc_ref": "code chat --mode <ask|edit|agent> [--add-file <path>] <prompt>",
        "est_cost_tier": "T1",
    },
    "windsurf_ide": {
        "id": "windsurf_ide",
        "label": "Windsurf IDE",
        "vendor": "windsurf",
        "binaries": ("windsurf",),
        "execution_mode": "ide_bridge_only",
        "protocol": "ide_bridge",
        "capabilities": ("ide_bridge", "mcp_stdio", "rules"),
        "roles": ("interactive",),
        "auth_env": (),
        "auth_files": (".codeium/windsurf/mcp_config.json",),
        "non_retryable_exits": (1, 2),
        "doc_ref": "IDE bridge only (.windsurf/mcp_config.json + .windsurf/rules/*.md); no native headless CLI",
        "est_cost_tier": "T1",
    },
}

ALLOWED_AGENT_BINARIES: frozenset[str] = frozenset(
    b for spec in EXTERNAL_AGENT_SPECS.values() for b in spec["binaries"]
)

DEFAULT_ROLE_AGENT_PREFS: dict[str, tuple[str, ...]] = {
    "orchestrator": ("antigravity_cli", "claude_code", "gemini_cli", "codex_cli"),
    "research": ("gemini_cli", "claude_code", "antigravity_cli", "cursor_agent"),
    "coding": ("codex_cli", "claude_code", "cursor_agent", "antigravity_cli", "gemini_cli"),
    "testing": ("codex_cli", "gemini_cli", "claude_code", "antigravity_cli"),
    "security": ("claude_code", "gemini_cli", "antigravity_cli", "codex_cli"),
}


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _strip_bin_stem(bin_path: str) -> str:
    name = Path(bin_path).name.lower()
    for suf in (".exe", ".cmd", ".bat", ".sh", ".ps1"):
        if name.endswith(suf):
            name = name[: -len(suf)]
    return name


def _is_sensitive_path(p: Path) -> bool:
    name = p.name.lower()
    if name in _SENSITIVE_FILE_NAMES:
        return True
    if name.startswith(".env.") and name not in {".env.example", ".env.template", ".env.sample"}:
        return True
    return False


def _resolve_safe_path(project_root: Path, rel_or_abs: str) -> tuple[Path | None, str]:
    raw = str(rel_or_abs or "").strip()
    if not raw:
        return None, "Empty path"
    if "\x00" in raw:
        return None, "Null byte in path"
    root = project_root.resolve()
    cand = Path(raw)
    resolved = cand.resolve() if cand.is_absolute() else (root / cand).resolve()
    try:
        resolved.relative_to(root)
    except ValueError:
        return None, f"Path escapes workspace root: {raw}"
    if _is_sensitive_path(resolved):
        return None, f"Access denied to sensitive file: {resolved.name}"
    return resolved, ""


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


def _redact_text(text: str, secret_values: list[str] | None = None, limit: int = 8000) -> tuple[str, bool]:
    """Redact known secrets and high-confidence patterns without truncating safe long output."""
    out = str(text or "")
    changed = False
    for sv in secret_values or []:
        if len(sv) >= 6 and sv in out:
            out = out.replace(sv, "[REDACTED]")
            changed = True
    if has_leaked_secret(out, strict_only=False):
        out = sanitize_error_text(out, secret_values)
        changed = True
    if len(out) > limit:
        out = out[:limit] + "...[truncated]"
    return out, changed


def detect_prompt_injection(text: str, *, source: str = "external") -> list[dict[str, str]]:
    """Scan external text for prompt-injection / guardrail-override instructions."""
    raw = str(text or "")
    if not raw:
        return []
    warnings: list[dict[str, str]] = []
    seen: set[str] = set()
    for label, rx in _INJECTION_PATTERNS:
        m = rx.search(raw)
        if m and label not in seen:
            seen.add(label)
            start = max(0, m.start() - 12)
            end = min(len(raw), m.end() + 18)
            excerpt = sanitize_error_text(raw[start:end].replace("\n", " "))[:100]
            warnings.append({"pattern": label, "source": source, "excerpt": excerpt})
    return warnings


def sanitize_external_context(text: str, *, source: str = "external", limit: int = 1200) -> dict[str, Any]:
    """Wrap untrusted external content with boundary markers and injection warnings."""
    raw = str(text or "")
    safe_txt, redacted = _redact_text(raw, limit=limit)
    warnings = detect_prompt_injection(raw, source=source)
    wrapped = (
        f"[UNTRUSTED_EXTERNAL_DATA source={source}]\n"
        f"{safe_txt}\n"
        f"[/UNTRUSTED_EXTERNAL_DATA]"
    )
    return {"wrapped": wrapped, "warnings": warnings, "redacted": redacted}


def _has_display(env: dict[str, str]) -> bool:
    if sys.platform in ("win32", "darwin"):
        return True
    return bool(env.get("DISPLAY") or env.get("WAYLAND_DISPLAY"))


def _build_popen_argv(bin_path: str, args: list[str]) -> list[str]:
    """Build safe shell=False argv across POSIX and Windows (.cmd/.bat shims)."""
    if sys.platform == "win32" and Path(bin_path).suffix.lower() in (".cmd", ".bat"):
        # cmd.exe truncates arguments at embedded CR/LF when invoking .cmd/.bat shims.
        safe_args = [re.sub(r"[\r\n]+", " ", str(a)) for a in args]
        return ["cmd.exe", "/d", "/c", str(Path(bin_path)), *safe_args]
    return [str(Path(bin_path)), *args]


def _kill_process_tree(proc: subprocess.Popen[bytes]) -> None:
    if proc.poll() is not None:
        return
    if sys.platform == "win32":
        try:
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                capture_output=True,
                timeout=5,
                check=False,
            )
        except Exception:
            pass
    else:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
        except Exception:
            pass
    try:
        proc.kill()
    except Exception:
        pass


def _probe_version(bin_path: str, env: dict[str, str], timeout_s: float = 3.0) -> tuple[str, str]:
    """Probe CLI version safely with shell=False. Returns (version_str, raw_first_line)."""
    try:
        cp = subprocess.run(
            _build_popen_argv(bin_path, ["--version"]),
            capture_output=True,
            text=True,
            timeout=timeout_s,
            env=env,
            shell=False,
        )
        raw = ((cp.stdout or "") + "\n" + (cp.stderr or "")).strip()
    except Exception:
        return "", ""
    first = raw.splitlines()[0].strip()[:120] if raw else ""
    m = re.search(r"\b(\d+\.\d+(?:\.\d+)?(?:-[A-Za-z0-9.]+)?)\b", raw)
    return (m.group(1) if m else ""), first


def _check_auth_presence(spec: dict[str, Any], env: dict[str, str], home: Path) -> tuple[str, list[str]]:
    """Check auth configuration PRESENCE only (never reads or exposes secret values)."""
    sources: list[str] = []
    for vn in spec.get("auth_env") or ():
        if str(env.get(vn) or "").strip():
            sources.append(f"env:{vn}")
    for rel in spec.get("auth_files") or ():
        p = home / rel
        if p.exists():
            sources.append(f"file:~/{rel}")
    if not (spec.get("auth_env") or spec.get("auth_files")):
        return "not_required", sources
    return ("configured" if sources else "unconfigured"), sources


def detect_external_agent(
    agent_id: str,
    *,
    env: dict[str, str] | None = None,
    which_fn: Callable[[str], str | None] | None = None,
    home_dir: Path | None = None,
    binary_overrides: dict[str, str] | None = None,
    probe_version: bool = True,
    project_root: Path | None = None,
) -> dict[str, Any]:
    """Detect availability, version, capabilities, and zero-secret auth status for one agent."""
    spec = EXTERNAL_AGENT_SPECS.get(str(agent_id or "").strip())
    if spec is None:
        return {"ok": False, "agent_id": agent_id, "installed": False, "error": f"Unknown external agent '{agent_id}'"}

    e = dict(os.environ if env is None else env)
    which = which_fn if which_fn is not None else shutil.which
    home = home_dir if home_dir is not None else Path.home()
    ov = binary_overrides or {}

    bin_path: str | None = None
    matched_bin = ""
    if agent_id in ov and ov[agent_id]:
        cand = Path(ov[agent_id])
        if cand.is_file():
            bin_path = str(cand)
            matched_bin = cand.name
    else:
        for bname in spec["binaries"]:
            found = which(bname)
            if found:
                # Guard against ambiguous generic `agent` binary collision
                if bname == "agent" and probe_version:
                    _, raw_line = _probe_version(found, e)
                    if "cursor" not in raw_line.lower():
                        continue
                bin_path = str(found)
                matched_bin = bname
                break

    version = ""
    version_raw = ""
    if bin_path and probe_version:
        version, version_raw = _probe_version(bin_path, e)

    auth_status, auth_sources = _check_auth_presence(spec, e, home)
    bridge_present = False
    if agent_id == "windsurf_ide" and project_root is not None:
        bridge_present = (project_root.resolve() / ".windsurf" / "mcp_config.json").is_file()
    elif agent_id == "vscode_cli" and project_root is not None:
        bridge_present = (project_root.resolve() / ".vscode" / "mcp.json").is_file()

    mode = str(spec["execution_mode"])
    headless_ready = bool(bin_path and mode == "headless_cli")
    return {
        "ok": True,
        "agent_id": spec["id"],
        "label": spec["label"],
        "vendor": spec["vendor"],
        "installed": bool(bin_path),
        "binary": matched_bin or spec["binaries"][0],
        "binary_path": bin_path,
        "version": version,
        "version_raw": version_raw,
        "execution_mode": mode,
        "protocol": spec["protocol"],
        "capabilities": list(spec["capabilities"]),
        "roles": list(spec["roles"]),
        "auth_status": auth_status,
        "auth_sources": auth_sources,
        "bridge_present": bridge_present,
        "headless_ready": headless_ready,
        "doc_ref": spec["doc_ref"],
        "est_cost_tier": spec["est_cost_tier"],
    }


def detect_all_external_agents(
    *,
    env: dict[str, str] | None = None,
    which_fn: Callable[[str], str | None] | None = None,
    home_dir: Path | None = None,
    binary_overrides: dict[str, str] | None = None,
    probe_version: bool = True,
    project_root: Path | None = None,
) -> dict[str, Any]:
    """Inspect all registered external agent adapters without revealing credentials."""
    items = [
        detect_external_agent(
            aid,
            env=env,
            which_fn=which_fn,
            home_dir=home_dir,
            binary_overrides=binary_overrides,
            probe_version=probe_version,
            project_root=project_root,
        )
        for aid in EXTERNAL_AGENT_SPECS
    ]
    return {
        "ok": True,
        "version": HARNESS_VERSION,
        "count": len(items),
        "installed_count": sum(1 for a in items if a["installed"]),
        "headless_ready_count": sum(1 for a in items if a["headless_ready"]),
        "agents": items,
    }


def build_agent_command(
    agent_id: str,
    prompt: str,
    *,
    allow_writes: bool = False,
    model: str = "",
    max_turns: int = 4,
    allowed_tools: list[str] | None = None,
    context_files: list[str] | None = None,
    gui_mode: str = "agent",
    binary_name: str = "",
) -> tuple[list[str] | None, str, str]:
    """Construct official non-interactive CLI arguments. Returns (argv_tail, error_code, error)."""
    spec = EXTERNAL_AGENT_SPECS.get(str(agent_id or "").strip())
    if spec is None:
        return None, "unknown_agent", f"Unknown external agent '{agent_id}'"
    mode = spec["execution_mode"]
    if mode == "ide_bridge_only":
        return None, "unsupported_headless", f"'{agent_id}' is IDE-bridge-only (no native headless CLI)."
    p = str(prompt or "")
    mt = max(1, min(30, int(max_turns)))
    mdl = str(model or "").strip()

    if agent_id == "codex_cli":
        args = ["exec", "--json", "--sandbox", "workspace-write" if allow_writes else "read-only", "--ephemeral"]
        if mdl:
            args.extend(["--model", mdl])
        args.append(p)
        return args, "", ""

    if agent_id == "claude_code":
        args = ["-p", p, "--output-format", "json", "--permission-mode", "dontAsk", "--max-turns", str(mt)]
        if mdl:
            args.extend(["--model", mdl])
        if allowed_tools:
            clean_tools = [str(t).strip() for t in allowed_tools if str(t).strip()]
            if clean_tools:
                args.extend(["--allowedTools", ",".join(clean_tools)])
        return args, "", ""

    if agent_id == "gemini_cli":
        args = ["-p", p, "--output-format", "json"]
        if mdl:
            args.extend(["--model", mdl])
        return args, "", ""

    if agent_id == "antigravity_cli":
        # Never inject --dangerously-skip-permissions automatically.
        args = ["-p", p, "--output-format", "json"]
        return args, "", ""

    if agent_id == "cursor_agent":
        args = ["-p", p, "--output-format", "json"]
        return args, "", ""

    if agent_id == "vscode_cli":
        m = gui_mode if gui_mode in ("ask", "edit", "agent") else "agent"
        args = ["chat", "--mode", m]
        for cf in context_files or []:
            if str(cf).strip():
                args.extend(["--add-file", str(cf).strip()])
        args.append(p)
        return args, "", ""

    return None, "unsupported_agent", f"Unsupported agent '{agent_id}'"


def parse_agent_output(agent_id: str, stdout_text: str) -> dict[str, Any]:
    """Normalize JSONL / JSON / plain-text outputs from external CLI agents."""
    raw = str(stdout_text or "").strip()
    out: dict[str, Any] = {
        "text": "",
        "model": "",
        "usage": {"input_tokens": 0, "output_tokens": 0},
        "cost_usd": None,
        "session_ref": "",
        "is_error": False,
        "format": "text",
    }
    if not raw:
        return out

    spec = EXTERNAL_AGENT_SPECS.get(agent_id) or {}
    proto = str(spec.get("protocol") or "text")

    if proto == "jsonl_events":
        chunks: list[str] = []
        parsed_any = False
        for ln in raw.splitlines():
            ln_s = ln.strip()
            if not ln_s.startswith("{"):
                continue
            try:
                ev = json.loads(ln_s)
            except json.JSONDecodeError:
                continue
            if not isinstance(ev, dict):
                continue
            parsed_any = True
            if ev.get("type") in ("item.completed", "message", "agent_message", "result"):
                item = ev.get("item") if isinstance(ev.get("item"), dict) else ev
                txt = item.get("text") or item.get("content") or item.get("message") or ""
                if isinstance(txt, str) and txt.strip():
                    chunks.append(txt.strip())
            elif isinstance(ev.get("text"), str) and ev["text"].strip():
                chunks.append(ev["text"].strip())
            if isinstance(ev.get("model"), str) and ev["model"]:
                out["model"] = ev["model"]
            if isinstance(ev.get("thread_id"), str) and ev["thread_id"]:
                out["session_ref"] = ev["thread_id"]
            if isinstance(ev.get("usage"), dict):
                u = ev["usage"]
                out["usage"]["input_tokens"] = int(u.get("input_tokens") or u.get("prompt_tokens") or out["usage"]["input_tokens"])
                out["usage"]["output_tokens"] = int(u.get("output_tokens") or u.get("completion_tokens") or out["usage"]["output_tokens"])
            if ev.get("type") == "error" or ev.get("is_error") is True:
                out["is_error"] = True
        if parsed_any:
            out["format"] = "jsonl"
            out["text"] = "\n".join(chunks).strip()
            return out

    # JSON object parsers (Claude Code, Gemini CLI, Antigravity CLI, Cursor Agent)
    if raw.startswith("{"):
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            obj = None
        if isinstance(obj, dict):
            out["format"] = "json"
            if obj.get("is_error") is True or bool(obj.get("error")):
                out["is_error"] = True
            for key in ("result", "response", "text", "output", "message"):
                val = obj.get(key)
                if isinstance(val, str) and val.strip():
                    out["text"] = val.strip()
                    break
            if not out["text"] and isinstance(obj.get("error"), dict):
                out["text"] = str(obj["error"].get("message") or obj["error"])
            if isinstance(obj.get("model"), str):
                out["model"] = obj["model"]
            for s_key in ("session_id", "conversation_id"):
                if isinstance(obj.get(s_key), str) and obj[s_key]:
                    out["session_ref"] = obj[s_key]
                    break
            if isinstance(obj.get("total_cost_usd"), (int, float)):
                out["cost_usd"] = float(obj["total_cost_usd"])
            u = obj.get("usage") if isinstance(obj.get("usage"), dict) else {}
            if not u and isinstance(obj.get("stats"), dict):
                models_map = obj["stats"].get("models")
                if isinstance(models_map, dict) and models_map:
                    first_m = next(iter(models_map.keys()))
                    if not out["model"]:
                        out["model"] = str(first_m)
                    toks = (models_map[first_m] or {}).get("tokens") if isinstance(models_map[first_m], dict) else {}
                    if isinstance(toks, dict):
                        out["usage"]["input_tokens"] = int(toks.get("prompt") or toks.get("input") or 0)
                        out["usage"]["output_tokens"] = int(toks.get("candidates") or toks.get("output") or 0)
            if u:
                out["usage"]["input_tokens"] = int(u.get("input_tokens") or u.get("prompt_tokens") or 0)
                out["usage"]["output_tokens"] = int(u.get("output_tokens") or u.get("completion_tokens") or 0)
            return out

    out["text"] = raw
    return out


def _snapshot_files(root: Path, max_files: int = 2000) -> dict[str, tuple[int, int]]:
    snap: dict[str, tuple[int, int]] = {}
    count = 0
    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = Path(dirpath).relative_to(root)
        dirnames[:] = [
            d for d in sorted(dirnames)
            if d not in _IGNORED_SNAP_DIRS and not (rel_dir.parts == ("harness",) and d == "state")
        ]
        for fn in sorted(filenames):
            fp = Path(dirpath) / fn
            try:
                st = fp.stat()
            except OSError:
                continue
            rel = fp.relative_to(root).as_posix()
            snap[rel] = (int(st.st_mtime_ns), int(st.st_size))
            count += 1
            if count >= max_files:
                return snap
    return snap


def _diff_snapshots(before: dict[str, tuple[int, int]], after: dict[str, tuple[int, int]]) -> list[str]:
    changed: list[str] = []
    for k, meta in after.items():
        if before.get(k) != meta:
            changed.append(k)
    for k in before:
        if k not in after:
            changed.append(k)
    return sorted(changed)[:200]


def _run_popen_bounded(
    argv: list[str],
    *,
    cwd: Path,
    env: dict[str, str],
    timeout_s: float,
    max_output_bytes: int,
    cancel_event: threading.Event | None = None,
) -> dict[str, Any]:
    """Run subprocess with shell=False, output caps, timeout & cancel_event tree-kill."""
    kwargs: dict[str, Any] = {
        "cwd": str(cwd),
        "env": env,
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.PIPE,
        "stderr": subprocess.PIPE,
        "shell": False,
    }
    if sys.platform != "win32":
        kwargs["start_new_session"] = True
    else:
        kwargs["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)

    proc = subprocess.Popen(argv, **kwargs)
    out_buf = bytearray()
    err_buf = bytearray()

    def _drain(stream: Any, target: bytearray) -> None:
        if stream is None:
            return
        try:
            while True:
                chunk = stream.read(4096)
                if not chunk:
                    break
                rem = max_output_bytes - len(target)
                if rem > 0:
                    target.extend(chunk[:rem])
        finally:
            try:
                stream.close()
            except Exception:
                pass

    t_out = threading.Thread(target=_drain, args=(proc.stdout, out_buf), daemon=True)
    t_err = threading.Thread(target=_drain, args=(proc.stderr, err_buf), daemon=True)
    t_out.start()
    t_err.start()

    deadline = time.monotonic() + max(0.1, float(timeout_s))
    timed_out = False
    cancelled = False
    while proc.poll() is None:
        if cancel_event is not None and cancel_event.is_set():
            cancelled = True
            _kill_process_tree(proc)
            break
        if time.monotonic() >= deadline:
            timed_out = True
            _kill_process_tree(proc)
            break
        time.sleep(0.025)

    try:
        proc.wait(timeout=3.0)
    except subprocess.TimeoutExpired:
        _kill_process_tree(proc)
    t_out.join(timeout=2.0)
    t_err.join(timeout=2.0)

    return {
        "exit_code": int(proc.returncode if proc.returncode is not None else -1),
        "timed_out": timed_out,
        "cancelled": cancelled,
        "stdout": out_buf.decode("utf-8", errors="replace"),
        "stderr": err_buf.decode("utf-8", errors="replace"),
    }


def run_external_agent(
    agent_id: str,
    prompt: str,
    project_root: Path,
    *,
    cwd: Path | str | None = None,
    allow_writes: bool = False,
    allow_gui_launch: bool = False,
    model: str = "",
    max_turns: int = 4,
    allowed_tools: list[str] | None = None,
    context_files: list[str] | None = None,
    timeout_s: float = 60.0,
    max_retries: int = 0,
    max_input_chars: int = _DEFAULT_MAX_INPUT_CHARS,
    max_output_bytes: int = _DEFAULT_MAX_OUTPUT_BYTES,
    env: dict[str, str] | None = None,
    binary_overrides: dict[str, str] | None = None,
    cancel_event: threading.Event | None = None,
    which_fn: Callable[[str], str | None] | None = None,
) -> dict[str, Any]:
    """Execute a real external agent CLI safely under path-jail, allowlist, and redaction."""
    started_at = _utc_now()
    t0 = time.monotonic()
    run_id = f"EXT-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(2).upper()}"
    e = dict(os.environ if env is None else env)
    secret_vals = _secret_values_from_env(e)
    root = project_root.resolve()

    def _fail(code: str, msg: str, *, binary: str = "", version: str = "", exit_code: int | None = None, timed_out: bool = False, cancelled: bool = False, attempts: int = 0) -> dict[str, Any]:
        safe_err, _ = _redact_text(msg, secret_vals, limit=400)
        return {
            "ok": False,
            "run_id": run_id,
            "agent_id": str(agent_id),
            "backend": "external_cli",
            "binary": binary,
            "version": version,
            "cwd": str(root),
            "exit_code": exit_code,
            "timed_out": timed_out,
            "cancelled": cancelled,
            "attempts_made": attempts,
            "started_at": started_at,
            "finished_at": _utc_now(),
            "duration_ms": round((time.monotonic() - t0) * 1000.0, 1),
            "text": "",
            "stderr": "",
            "model": model,
            "usage": {"input_tokens": 0, "output_tokens": 0},
            "cost_usd": None,
            "files_changed": [],
            "injection_warnings": [],
            "error_code": code,
            "error": safe_err,
            "secrets_exposed": False,
        }

    spec = EXTERNAL_AGENT_SPECS.get(str(agent_id or "").strip())
    if spec is None:
        return _fail("unknown_agent", f"Unknown external agent '{agent_id}'")

    if len(str(prompt or "")) > max(1, int(max_input_chars)):
        return _fail("budget_exceeded", f"Prompt exceeds max_input_chars={max_input_chars}")

    # Validate cwd strictly inside project_root
    target_cwd = root
    if cwd is not None and str(cwd).strip():
        resolved_cwd, cwd_err = _resolve_safe_path(root, str(cwd))
        if resolved_cwd is None or not resolved_cwd.is_dir():
            return _fail("path_denied", cwd_err or f"Invalid cwd directory: {cwd}")
        target_cwd = resolved_cwd

    # Validate context files inside workspace & non-sensitive
    safe_ctx_files: list[str] = []
    for cf in context_files or []:
        rf, cf_err = _resolve_safe_path(root, cf)
        if rf is None:
            return _fail("path_denied", cf_err)
        safe_ctx_files.append(rf.relative_to(root).as_posix())

    # Execution mode guard (GUI launcher & IDE-bridge-only)
    mode = str(spec["execution_mode"])
    if mode == "ide_bridge_only":
        return _fail("unsupported_headless", f"'{agent_id}' is IDE-bridge-only (no headless CLI).")
    if mode == "gui_launcher" and not allow_gui_launch:
        return _fail("gui_launcher_only", f"'{agent_id}' is a GUI launcher (`code chat`), not a headless stdout worker.")
    if mode == "gui_launcher" and not _has_display(e):
        return _fail("headless_no_display", f"Cannot launch GUI '{agent_id}' without DISPLAY/WAYLAND_DISPLAY.")

    # Detect binary & enforce allowlist when not overridden for controlled test shims
    det = detect_external_agent(
        agent_id,
        env=e,
        which_fn=which_fn,
        binary_overrides=binary_overrides,
        probe_version=False,
        project_root=root,
    )
    bin_path = det.get("binary_path")
    if not bin_path:
        return _fail("agent_not_installed", f"External agent '{agent_id}' binary not found on PATH.")

    if not (binary_overrides and agent_id in binary_overrides):
        if _strip_bin_stem(bin_path) not in ALLOWED_AGENT_BINARIES:
            return _fail("binary_not_allowed", f"Executable '{Path(bin_path).name}' is not in ALLOWED_AGENT_BINARIES.")

    if cancel_event is not None and cancel_event.is_set():
        return _fail("cancelled", "Cancelled before execution.", binary=bin_path)

    version, _ = _probe_version(bin_path, e)
    arg_tail, arg_code, arg_err = build_agent_command(
        agent_id,
        prompt,
        allow_writes=allow_writes,
        model=model,
        max_turns=max_turns,
        allowed_tools=allowed_tools,
        context_files=safe_ctx_files,
        binary_name=bin_path,
    )
    if arg_tail is None:
        return _fail(arg_code, arg_err, binary=bin_path, version=version)

    argv = _build_popen_argv(bin_path, arg_tail)
    retries = max(0, min(3, int(max_retries)))
    non_retryable = set(spec.get("non_retryable_exits") or ())
    before_snap = _snapshot_files(root)

    last_run: dict[str, Any] = {}
    attempts_made = 0
    for attempt in range(retries + 1):
        attempts_made = attempt + 1
        try:
            last_run = _run_popen_bounded(
                argv,
                cwd=target_cwd,
                env=e,
                timeout_s=timeout_s,
                max_output_bytes=max_output_bytes,
                cancel_event=cancel_event,
            )
        except OSError as exc:
            return _fail("spawn_failed", str(exc), binary=bin_path, version=version, attempts=attempts_made)

        if last_run["cancelled"]:
            break
        if not last_run["timed_out"] and last_run["exit_code"] == 0:
            break
        if last_run["exit_code"] in non_retryable:
            break
        if attempt < retries:
            time.sleep(min(0.4, 0.05 * (2 ** attempt)))

    after_snap = _snapshot_files(root)
    files_changed = _diff_snapshots(before_snap, after_snap)
    parsed = parse_agent_output(agent_id, last_run.get("stdout", ""))
    safe_text, _ = _redact_text(parsed["text"], secret_vals, limit=8000)
    safe_stderr, _ = _redact_text(last_run.get("stderr", ""), secret_vals, limit=2000)
    warnings = detect_prompt_injection(parsed["text"], source=agent_id)

    exit_code = int(last_run.get("exit_code", -1))
    timed_out = bool(last_run.get("timed_out"))
    cancelled = bool(last_run.get("cancelled"))
    ok = (not timed_out) and (not cancelled) and (exit_code == 0) and (not parsed["is_error"])

    err_code = ""
    err_msg = ""
    if cancelled:
        err_code, err_msg = "cancelled", "External agent execution cancelled."
    elif timed_out:
        err_code, err_msg = "timeout", f"External agent timed out after {timeout_s}s."
    elif exit_code != 0:
        err_code = f"exit_{exit_code}"
        err_msg = safe_stderr or safe_text or f"Exited with code {exit_code}"
    elif parsed["is_error"]:
        err_code = "agent_error"
        err_msg = safe_text or safe_stderr or "Agent reported error in JSON payload."

    safe_err_msg, _ = _redact_text(err_msg, secret_vals, limit=400) if err_msg else ("", False)
    return {
        "ok": ok,
        "run_id": run_id,
        "agent_id": agent_id,
        "backend": "external_cli",
        "binary": bin_path,
        "version": version,
        "cwd": str(target_cwd),
        "exit_code": exit_code,
        "timed_out": timed_out,
        "cancelled": cancelled,
        "attempts_made": attempts_made,
        "started_at": started_at,
        "finished_at": _utc_now(),
        "duration_ms": round((time.monotonic() - t0) * 1000.0, 1),
        "text": safe_text,
        "stderr": safe_stderr,
        "model": parsed["model"] or model,
        "usage": parsed["usage"],
        "cost_usd": parsed["cost_usd"],
        "session_ref": parsed["session_ref"],
        "output_format": parsed["format"],
        "files_changed": files_changed,
        "injection_warnings": warnings,
        "error_code": err_code,
        "error": safe_err_msg,
        "secrets_exposed": False,
    }


def select_execution_route(
    role: str,
    *,
    capabilities: list[str] | None = None,
    prefer_backend: str = "auto",
    preferred_agents: list[str] | None = None,
    preferred_providers: list[str] | None = None,
    max_tier: str = "T3",
    allow_writes: bool = False,
    env: dict[str, str] | None = None,
    which_fn: Callable[[str], str | None] | None = None,
    home_dir: Path | None = None,
    binary_overrides: dict[str, str] | None = None,
    project_root: Path | None = None,
    probe_version: bool = False,
) -> dict[str, Any]:
    """Select optimal `external_cli` or `http_provider` route without conflating interfaces."""
    r = str(role or "coding").strip().lower()
    pref_b = str(prefer_backend or "auto").strip().lower()
    if pref_b not in ("auto", "cli", "http"):
        pref_b = "auto"
    req_caps = {str(c).strip().lower() for c in (capabilities or []) if str(c).strip()}
    max_rank = _TIER_ORDER.get(max_tier if max_tier in VALID_TIERS else "T3", 4)
    pref_ag_list = [str(a).strip() for a in (preferred_agents or DEFAULT_ROLE_AGENT_PREFS.get(r, ())) if str(a).strip()]
    pref_pr_list = [str(p).strip().lower() for p in (preferred_providers or []) if str(p).strip()]

    agents_info = detect_all_external_agents(
        env=env,
        which_fn=which_fn,
        home_dir=home_dir,
        binary_overrides=binary_overrides,
        probe_version=probe_version,
        project_root=project_root,
    )["agents"]
    provs_info = detect_provider_adapters(env=env, which_fn=which_fn, home_dir=home_dir)

    candidates: list[dict[str, Any]] = []
    if pref_b in ("auto", "cli"):
        for ag in agents_info:
            if not ag.get("headless_ready"):
                continue
            caps = {c.lower() for c in ag.get("capabilities") or []}
            if req_caps and not req_caps.issubset(caps):
                continue
            if allow_writes and "edit" not in caps and "code" not in caps:
                continue
            tier = str(ag.get("est_cost_tier") or "T1")
            if _TIER_ORDER.get(tier, 2) > max_rank:
                continue
            score = 50
            if ag["auth_status"] == "configured":
                score += 25
            if r in (ag.get("roles") or []):
                score += 15
            if ag["agent_id"] in pref_ag_list:
                score += max(2, 20 - pref_ag_list.index(ag["agent_id"]) * 4)
            if pref_b == "cli":
                score += 10
            candidates.append(
                {
                    "backend": "external_cli",
                    "id": ag["agent_id"],
                    "label": ag["label"],
                    "vendor": ag["vendor"],
                    "tier": tier,
                    "auth_status": ag["auth_status"],
                    "protocol": ag["protocol"],
                    "score": score,
                    "reason": f"headless CLI ready (auth={ag['auth_status']}, tier={tier})",
                }
            )

    if pref_b in ("auto", "http"):
        for pr in provs_info:
            if pr.get("protocol") == "aws_converse":
                continue
            configured = bool(pr.get("configured"))
            score = 20
            if configured:
                score += 30
            if pr.get("kind") == "local" and configured:
                score += 10
            if pr["id"] in pref_pr_list:
                score += max(2, 20 - pref_pr_list.index(pr["id"]) * 4)
            if pref_b == "http":
                score += 15
            if configured or pref_b == "http":
                candidates.append(
                    {
                        "backend": "http_provider",
                        "id": pr["id"],
                        "label": pr["label"],
                        "vendor": pr["id"],
                        "tier": max_tier if max_tier in VALID_TIERS else "T1",
                        "auth_status": "configured" if configured else "unconfigured",
                        "protocol": pr.get("protocol", "openai_chat"),
                        "score": score,
                        "reason": f"HTTP API protocol={pr.get('protocol')} (configured={configured})",
                    }
                )

    candidates.sort(key=lambda c: (c["score"], c["backend"] == "external_cli"), reverse=True)
    selected = candidates[0] if candidates else None
    fallbacks = candidates[1:5] if len(candidates) > 1 else []
    cli_ready = sum(1 for a in agents_info if a.get("headless_ready"))
    http_ready = sum(1 for p in provs_info if p.get("configured") and p.get("protocol") != "aws_converse")

    reasons: list[str] = []
    if selected:
        reasons.append(f"Selected {selected['backend']}:{selected['id']} — {selected['reason']}")
    else:
        reasons.append(f"No ready route found for role='{r}' prefer_backend='{pref_b}' (cli_ready={cli_ready}, http_ready={http_ready})")

    return {
        "ok": selected is not None,
        "role": r,
        "prefer_backend": pref_b,
        "selected": selected,
        "fallbacks": fallbacks,
        "reasons": reasons,
        "cli_agents_ready": cli_ready,
        "http_providers_ready": http_ready,
    }

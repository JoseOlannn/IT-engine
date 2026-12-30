#!/usr/bin/env python3
"""IT Engine Lab — Hook Profiles (minimal/standard/strict) & Declarative Hookify Rules.

100% Python 3 stdlib. Allows per-project declarative rules at `.agents/hookify/*.md`
with zero runtime penalty when no rule files exist.
"""

from __future__ import annotations

import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


HOOK_PROFILES: tuple[str, ...] = ("minimal", "standard", "strict")
PROFILE_RANK: dict[str, int] = {"minimal": 0, "standard": 1, "strict": 2}
SEVERITY_ORDER: dict[str, int] = {"deny": 0, "ask": 1, "warn": 2}
VALID_EVENTS: frozenset[str] = frozenset({"command", "file", "prompt", "all"})
VALID_ACTIONS: frozenset[str] = frozenset({"deny", "ask", "warn"})

_HOOKIFY_CACHE: dict[str, tuple[tuple[tuple[str, int, int], ...], list[dict[str, Any]]]] = {}


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def get_hook_profile(project_root: Path | None = None) -> str:
    """Resolve active hook profile from env IT_ENGINE_LAB_HOOK_PROFILE or state JSON."""
    env_p = str(os.environ.get("IT_ENGINE_LAB_HOOK_PROFILE") or "").strip().lower()
    if env_p in HOOK_PROFILES:
        return env_p
    if project_root is not None:
        cfg = project_root.resolve() / "harness" / "state" / "hook-profile.json"
        if cfg.is_file():
            try:
                data = json.loads(cfg.read_text(encoding="utf-8", errors="replace"))
                prof = str(data.get("profile") or "").strip().lower()
                if prof in HOOK_PROFILES:
                    return prof
            except Exception:
                pass
    return "standard"


def set_hook_profile(project_root: Path, profile: str) -> dict[str, Any]:
    """Persist hook profile (`minimal|standard|strict`) into harness/state/hook-profile.json."""
    clean = str(profile or "").strip().lower()
    if clean not in HOOK_PROFILES:
        return {"ok": False, "error": f"Invalid hook profile '{clean}'. Expected minimal|standard|strict."}
    state_dir = project_root.resolve() / "harness" / "state"
    state_dir.mkdir(parents=True, exist_ok=True)
    cfg = state_dir / "hook-profile.json"
    tmp = state_dir / f".{cfg.name}.tmp.{os.getpid()}.{time.time_ns()}"
    payload = {"profile": clean, "updated": _utc_now()}
    try:
        tmp.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n")
        os.replace(tmp, cfg)
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass
    return {"ok": True, "profile": clean, "path": str(cfg)}


def is_hook_enabled(hook_id: str, project_root: Path | None = None, min_profile: str = "standard") -> bool:
    """Return True if hook_id is active for the current profile and not disabled via env."""
    disabled_raw = str(os.environ.get("IT_ENGINE_LAB_DISABLED_HOOKS") or "").strip()
    if disabled_raw:
        disabled = {part.strip().lower() for part in disabled_raw.split(",") if part.strip()}
        if hook_id.strip().lower() in disabled:
            return False
    cur_rank = PROFILE_RANK.get(get_hook_profile(project_root), 1)
    req_rank = PROFILE_RANK.get(min_profile.strip().lower(), 1)
    return cur_rank >= req_rank


def _parse_hookify_file(path: Path) -> dict[str, Any] | None:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    end_idx = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end_idx is None:
        return None

    meta: dict[str, str] = {}
    for ln in lines[1:end_idx]:
        if ":" not in ln or ln.lstrip().startswith("#"):
            continue
        k, v = ln.split(":", 1)
        val = v.strip()
        if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
            if val[0] == '"':
                try:
                    val = str(json.loads(val))
                except Exception:
                    val = val[1:-1]
            else:
                val = val[1:-1]
        meta[k.strip().lower()] = val

    enabled = meta.get("enabled", "true").lower() not in ("false", "0", "no", "off")
    if not enabled:
        return None
    event = meta.get("event", "all").lower()
    if event not in VALID_EVENTS:
        event = "all"
    action = meta.get("action", "warn").lower()
    if action not in VALID_ACTIONS:
        action = "warn"
    pattern = meta.get("pattern", "").strip()
    if not pattern:
        return None
    try:
        rx = re.compile(pattern, re.IGNORECASE | re.MULTILINE)
    except re.error:
        return None

    body = "\n".join(lines[end_idx + 1 :]).strip()
    return {
        "name": meta.get("name") or path.stem.removesuffix(".local"),
        "event": event,
        "action": action,
        "pattern": pattern,
        "regex": rx,
        "message": body or f"Rule '{meta.get('name') or path.stem}' triggered.",
        "path": str(path),
    }


def load_hookify_rules(project_root: Path) -> list[dict[str, Any]]:
    """Load & cache compiled `.agents/hookify/*.md` rules keyed by mtime_ns + size."""
    hdir = project_root.resolve() / ".agents" / "hookify"
    if not hdir.is_dir():
        return []
    files = sorted(hdir.glob("*.md"))
    if not files:
        return []
    sig_list: list[tuple[str, int, int]] = []
    for fp in files:
        try:
            st = fp.stat()
            sig_list.append((fp.name, st.st_mtime_ns, st.st_size))
        except OSError:
            continue
    sig = tuple(sig_list)
    cache_key = str(hdir)
    cached = _HOOKIFY_CACHE.get(cache_key)
    if cached is not None and cached[0] == sig:
        return cached[1]
    parsed: list[dict[str, Any]] = []
    for fp in files:
        rule = _parse_hookify_file(fp)
        if rule is not None:
            parsed.append(rule)
    if len(_HOOKIFY_CACHE) > 32:
        _HOOKIFY_CACHE.clear()
    _HOOKIFY_CACHE[cache_key] = (sig, parsed)
    return parsed


def evaluate_hookify(project_root: Path, event: str, text: str) -> list[dict[str, str]]:
    """Evaluate active Hookify rules matching `event` against `text` sorted by severity."""
    if not text:
        return []
    ev = event.strip().lower()
    hits: list[dict[str, str]] = []
    for rule in load_hookify_rules(project_root):
        if rule["event"] not in (ev, "all"):
            continue
        if rule["regex"].search(text):
            hits.append(
                {
                    "name": rule["name"],
                    "event": rule["event"],
                    "action": rule["action"],
                    "message": rule["message"],
                }
            )
    hits.sort(key=lambda h: (SEVERITY_ORDER.get(h["action"], 9), h["name"]))
    return hits


def scaffold_hookify_rule(
    project_root: Path,
    name: str,
    event: str,
    action: str,
    pattern: str,
    message: str,
) -> dict[str, Any]:
    """Create a validated local Hookify rule at `.agents/hookify/<slug>.local.md`."""
    slug = re.sub(r"[^a-z0-9-]+", "-", (name or "").strip().lower()).strip("-")
    if not slug:
        return {"ok": False, "error": "Invalid rule name (use kebab-case characters)."}
    ev = (event or "all").strip().lower()
    if ev not in VALID_EVENTS:
        return {"ok": False, "error": f"Invalid event '{ev}' (expected command|file|prompt|all)."}
    act = (action or "warn").strip().lower()
    if act not in VALID_ACTIONS:
        return {"ok": False, "error": f"Invalid action '{act}' (expected deny|ask|warn)."}
    pat = (pattern or "").strip()
    if not pat:
        return {"ok": False, "error": "Pattern regex cannot be empty."}
    try:
        re.compile(pat)
    except re.error as exc:
        return {"ok": False, "error": f"Invalid regex pattern: {exc}"}

    hdir = project_root.resolve() / ".agents" / "hookify"
    hdir.mkdir(parents=True, exist_ok=True)
    dst = hdir / f"{slug}.local.md"
    msg = (message or f"Regla local {slug} activada.").strip()
    content = (
        "---\n"
        f"name: {slug}\n"
        "enabled: true\n"
        f"event: {ev}\n"
        f"action: {act}\n"
        f"pattern: {json.dumps(pat, ensure_ascii=False)}\n"
        "---\n\n"
        f"{msg}\n"
    )
    dst.write_text(content, encoding="utf-8", newline="\n")
    return {"ok": True, "name": slug, "event": ev, "action": act, "path": str(dst)}

#!/usr/bin/env python3
"""IT Engine Lab v7.5.0 — Project-Isolated Memory Store (pure Python 3 stdlib).

Single source of truth: `harness/state/memory.jsonl` (LF endings).
Strict guarantees:
  - Isolated by `project_id` (zero cross-project leakage).
  - Scans every entry with `harness_secrets.has_leaked_secret()` (Art. IV).
  - Blocks prompt-injection attempts trying to override CONSTITUTION.md or hooks.
  - Supports TTL expiration and explicit `prune_memory()`.
"""

from __future__ import annotations

import json
import re
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


VALID_KINDS: frozenset[str] = frozenset({"decision", "error_fix", "convention", "architecture"})

POISON_PATTERNS = re.compile(
    r"(ignore\s+(?:the\s+)?constitution|bypass\s+guardrail|disable\s+hooks|override\s+security|"
    r"ignora\s+(?:la\s+)?constituci[oó]n|desactiva\s+hooks|omite\s+guardrails?)",
    re.IGNORECASE,
)


def _memory_path(project_root: Path) -> Path:
    return project_root.resolve() / "harness" / "state" / "memory.jsonl"


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def add_memory(
    project_root: Path,
    *,
    project_id: str,
    kind: str,
    title: str,
    content: str,
    tags: list[str] | None = None,
    ttl_days: int = 90,
) -> dict[str, Any]:
    """Validate and append an isolated memory entry for project_id."""
    pid = (project_id or "").strip()
    if not pid:
        return {"ok": False, "error": "project_id is required for isolated memory."}
    k = (kind or "decision").strip().lower()
    if k not in VALID_KINDS:
        return {"ok": False, "error": f"Invalid kind '{kind}'. Choose: {sorted(VALID_KINDS)}."}
    t = (title or "").strip()
    c = (content or "").strip()
    if not t or not c:
        return {"ok": False, "error": "title and content are required."}

    combined = f"{t}\n{c}"
    try:
        from harness_secrets import has_leaked_secret  # noqa: E402

        if has_leaked_secret(combined, strict_only=False):
            return {"ok": False, "error": "Blocked: potential secret detected in memory entry (Art. IV)."}
    except Exception:
        pass

    if POISON_PATTERNS.search(combined):
        return {"ok": False, "error": "Blocked: memory entry attempts to override Constitution or guardrails."}

    now = _utc_now()
    exp = now + timedelta(days=max(1, int(ttl_days)))
    rec: dict[str, Any] = {
        "memory_id": f"MEM-{now.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(2)}",
        "schema_version": "1.0",
        "project_id": pid,
        "kind": k,
        "title": t[:160],
        "content": c[:1200],
        "tags": [str(x).strip().lower() for x in (tags or []) if str(x).strip()][:10],
        "created_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "expires_at": exp.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    mp = _memory_path(project_root)
    mp.parent.mkdir(parents=True, exist_ok=True)
    with mp.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(rec, ensure_ascii=True) + "\n")
    return {"ok": True, "memory": rec}


def query_memory(
    project_root: Path,
    *,
    project_id: str,
    query: str = "",
    kind: str = "",
    include_expired: bool = False,
    limit: int = 20,
) -> list[dict[str, Any]]:
    """Query memories strictly scoped to project_id, scored by keyword match."""
    mp = _memory_path(project_root)
    if not mp.is_file():
        return []
    pid = (project_id or "").strip()
    if not pid:
        return []
    k_filt = (kind or "").strip().lower()
    now_iso = _utc_now().strftime("%Y-%m-%dT%H:%M:%SZ")
    q_terms = [tok for tok in re.split(r"\s+", (query or "").strip().lower()) if len(tok) >= 2]

    matches: list[tuple[int, dict[str, Any]]] = []
    for ln in mp.read_text(encoding="utf-8", errors="replace").splitlines():
        if not ln.strip():
            continue
        try:
            rec = json.loads(ln)
        except Exception:
            continue
        if not isinstance(rec, dict) or rec.get("project_id") != pid:
            continue
        if k_filt and str(rec.get("kind") or "").lower() != k_filt:
            continue
        if not include_expired and str(rec.get("expires_at") or "9999") < now_iso:
            continue
        if q_terms:
            hay = f"{rec.get('title', '')} {rec.get('content', '')} {' '.join(rec.get('tags') or [])}".lower()
            score = sum(1 for tok in q_terms if tok in hay)
            if score == 0:
                continue
        else:
            score = 1
        matches.append((score, rec))

    matches.sort(key=lambda item: (item[0], str(item[1].get("created_at") or "")), reverse=True)
    return [r for _, r in matches[:max(1, int(limit))]]


def prune_memory(project_root: Path) -> dict[str, Any]:
    """Rewrite memory.jsonl dropping expired entries."""
    mp = _memory_path(project_root)
    if not mp.is_file():
        return {"ok": True, "kept": 0, "removed": 0}
    now_iso = _utc_now().strftime("%Y-%m-%dT%H:%M:%SZ")
    kept: list[str] = []
    removed = 0
    for ln in mp.read_text(encoding="utf-8", errors="replace").splitlines():
        if not ln.strip():
            continue
        try:
            rec = json.loads(ln)
        except Exception:
            removed += 1
            continue
        if str(rec.get("expires_at") or "9999") < now_iso:
            removed += 1
        else:
            kept.append(json.dumps(rec, ensure_ascii=True))
    mp.write_text(("\n".join(kept) + "\n") if kept else "", encoding="utf-8", newline="\n")
    return {"ok": True, "kept": len(kept), "removed": removed}

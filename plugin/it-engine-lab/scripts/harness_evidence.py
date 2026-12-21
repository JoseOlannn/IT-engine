#!/usr/bin/env python3
"""IT Engine Lab v7.4.0 — Verifiable Evidence Engine v2 (pure Python 3 stdlib).

Single source of truth: `harness/state/evidence.jsonl` (append-only, LF endings).
Links every gate verdict (G1-G7) to `project_id`, `run_id`, `commit_sha`, `exit_code`,
and UTC timestamp so gates reject stale commits, foreign projects, or generic events.
"""

from __future__ import annotations

import json
import secrets
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


VALID_GATES: frozenset[str] = frozenset({"G1", "G2", "G3", "G4", "G5", "G6", "G7"})
VALID_VERDICTS: frozenset[str] = frozenset({"PASS", "FAIL", "BLOCKED"})


def evidence_path(project_root: Path) -> Path:
    return project_root.resolve() / "harness" / "state" / "evidence.jsonl"


def get_head_sha(project_root: Path) -> str:
    """Return short git HEAD SHA for staleness comparison, or '' if unavailable."""
    root = project_root.resolve()
    if not (root / ".git").exists():
        return ""
    try:
        gp = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            timeout=3,
        )
        return gp.stdout.strip() if gp.returncode == 0 else ""
    except Exception:
        return ""


def _read_active_project_id(project_root: Path) -> str:
    prog = project_root.resolve() / "harness" / "state" / "PROGRESS.md"
    if prog.is_file():
        for ln in prog.read_text(encoding="utf-8", errors="replace").splitlines()[:20]:
            s = ln.strip()
            if s.startswith("slug:") or s.startswith("project:"):
                val = s.split(":", 1)[1].strip().strip('"').strip("'")
                if val and val != "none":
                    return val
    return project_root.resolve().name


def record_evidence(
    project_root: Path,
    *,
    gate: str,
    verdict: str,
    source: str,
    project_id: str | None = None,
    command: str = "",
    exit_code: int | None = None,
    reviewer: str = "",
    run_id: str = "",
    summary: str = "",
    commit_sha: str | None = None,
) -> dict[str, Any]:
    """Append a structured, versioned evidence record to harness/state/evidence.jsonl."""
    g = (gate or "").strip().upper()
    v = (verdict or "").strip().upper()
    if g not in VALID_GATES:
        return {"ok": False, "error": f"Invalid gate '{gate}'. Expected one of {sorted(VALID_GATES)}."}
    if v not in VALID_VERDICTS:
        return {"ok": False, "error": f"Invalid verdict '{verdict}'. Expected one of {sorted(VALID_VERDICTS)}."}
    if exit_code is not None and int(exit_code) != 0 and v == "PASS":
        return {"ok": False, "error": "Cannot record PASS verdict when exit_code != 0."}

    root = project_root.resolve()
    now = datetime.now(timezone.utc)
    ts = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    ev_id = f"EV-{now.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(2)}"
    pid = (project_id or "").strip() or _read_active_project_id(root)
    sha = get_head_sha(root) if commit_sha is None else str(commit_sha).strip()

    rec: dict[str, Any] = {
        "evidence_id": ev_id,
        "schema_version": "1.0",
        "gate": g,
        "project_id": pid,
        "run_id": (run_id or "").strip(),
        "commit_sha": sha,
        "source": (source or "manual").strip()[:64],
        "command": (command or "").strip()[:240],
        "exit_code": int(exit_code) if exit_code is not None else None,
        "verdict": v,
        "reviewer": (reviewer or "").strip()[:64],
        "summary": (summary or "").strip()[:300],
        "ts": ts,
    }
    ep = evidence_path(root)
    ep.parent.mkdir(parents=True, exist_ok=True)
    with ep.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(rec, ensure_ascii=True) + "\n")
    return {"ok": True, "evidence": rec, "path": str(ep)}


def load_evidence(
    project_root: Path,
    *,
    gate: str | None = None,
    project_id: str | None = None,
    limit: int = 200,
) -> list[dict[str, Any]]:
    """Read filtered evidence records from harness/state/evidence.jsonl."""
    ep = evidence_path(project_root)
    if not ep.is_file():
        return []
    g_filt = (gate or "").strip().upper()
    p_filt = (project_id or "").strip()
    out: list[dict[str, Any]] = []
    for ln in ep.read_text(encoding="utf-8", errors="replace").splitlines():
        if not ln.strip():
            continue
        try:
            rec = json.loads(ln)
        except Exception:
            continue
        if not isinstance(rec, dict):
            continue
        if g_filt and str(rec.get("gate") or "").upper() != g_filt:
            continue
        if p_filt and str(rec.get("project_id") or "") != p_filt:
            continue
        out.append(rec)
    return out[-max(1, int(limit)):]


def latest_gate_evidence(
    project_root: Path,
    gate: str,
    project_id: str,
) -> dict[str, Any] | None:
    """Return the most recent evidence record strictly matching both gate and project_id."""
    rows = load_evidence(project_root, gate=gate, project_id=project_id, limit=500)
    return rows[-1] if rows else None


def is_evidence_stale(project_root: Path, rec: dict[str, Any]) -> bool:
    """Return True when evidence commit_sha differs from the repository's current HEAD SHA."""
    ev_sha = str(rec.get("commit_sha") or "").strip()
    if not ev_sha:
        return False
    cur_sha = get_head_sha(project_root)
    if not cur_sha:
        return False
    return not (cur_sha.startswith(ev_sha) or ev_sha.startswith(cur_sha))

#!/usr/bin/env python3
"""IT Engine Lab v8.1.0 — Verifiable Evidence Engine v2.1 (pure Python 3 stdlib).

Single source of truth: `harness/state/evidence.jsonl` (append-only, LF endings).
Links every gate verdict (G1-G7) to `project_id`, `run_id`, full `HEAD` SHA,
SHA-256 content fingerprint of staged/unstaged/untracked changes (excluding
`harness/state/`), `exit_code`, and UTC timestamp so gates accurately distinguish
`valid`, `stale`, and `unverifiable` evidence without false positives from state files.
"""

from __future__ import annotations

import hashlib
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


def _is_excluded_state_path(rel_posix: str) -> bool:
    norm = rel_posix.replace("\\", "/").strip()
    while norm.startswith("./"):
        norm = norm[2:]
    norm = norm.rstrip("/")
    return norm == "harness/state" or norm.startswith("harness/state/")


def get_head_sha(project_root: Path, *, short: bool = False) -> str:
    """Return full git HEAD SHA (40 hex chars) by default, or short SHA when short=True."""
    root = project_root.resolve()
    if not (root / ".git").exists():
        return ""
    args = ["git", "-C", str(root), "rev-parse"]
    if short:
        args.append("--short")
    args.append("HEAD")
    try:
        gp = subprocess.run(args, capture_output=True, text=True, timeout=3)
        return gp.stdout.strip() if gp.returncode == 0 else ""
    except Exception:
        return ""


def _parse_porcelain_z(raw: bytes) -> list[tuple[str, str]]:
    """Parse `git status --porcelain=v1 -z` output into list of (xy, rel_path)."""
    if not raw:
        return []
    tokens = raw.split(b"\0")
    entries: list[tuple[str, str]] = []
    i = 0
    n = len(tokens)
    while i < n:
        tok = tokens[i]
        i += 1
        if len(tok) < 4:
            continue
        xy = tok[:2].decode("ascii", errors="replace")
        rel_path = tok[3:].decode("utf-8", errors="replace").replace("\\", "/")
        # Renames/copies carry an extra NUL-separated source path token
        if xy[0] in ("R", "C") and i < n:
            i += 1
        entries.append((xy, rel_path))
    return entries


def _hash_file_chunks(hasher: "hashlib._Hash", fp: Path) -> None:
    try:
        with fp.open("rb") as fh:
            while True:
                chunk = fh.read(65536)
                if not chunk:
                    break
                hasher.update(chunk)
    except OSError:
        hasher.update(b"<UNREADABLE>")


def compute_worktree_fingerprint(project_root: Path) -> dict[str, Any]:
    """Compute a deterministic SHA-256 fingerprint of HEAD + staged, unstaged & untracked content.

    Excludes `harness/state/` so writing evidence, logs, or handoffs never invalidates evidence.
    """
    root = project_root.resolve()
    if not (root / ".git").exists():
        return {
            "available": False,
            "clean": None,
            "head_sha": "",
            "fingerprint": "",
            "tracked_changed": 0,
            "staged_changed": 0,
            "unstaged_changed": 0,
            "untracked_count": 0,
            "excluded_state_files": 0,
            "reason": "not_a_git_repo",
        }
    try:
        chk = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--is-inside-work-tree"],
            capture_output=True,
            text=True,
            timeout=3,
        )
        if chk.returncode != 0 or chk.stdout.strip().lower() != "true":
            return {
                "available": False,
                "clean": None,
                "head_sha": "",
                "fingerprint": "",
                "tracked_changed": 0,
                "staged_changed": 0,
                "unstaged_changed": 0,
                "untracked_count": 0,
                "excluded_state_files": 0,
                "reason": "not_a_git_repo",
            }
    except Exception:
        return {
            "available": False,
            "clean": None,
            "head_sha": "",
            "fingerprint": "",
            "tracked_changed": 0,
            "staged_changed": 0,
            "unstaged_changed": 0,
            "untracked_count": 0,
            "excluded_state_files": 0,
            "reason": "git_unavailable",
        }

    head_sha = get_head_sha(root) or "UNBORN_HEAD"
    try:
        st_proc = subprocess.run(
            ["git", "-C", str(root), "status", "--porcelain=v1", "-z", "--untracked-files=all"],
            capture_output=True,
            timeout=10,
        )
        if st_proc.returncode != 0:
            return {
                "available": False,
                "clean": None,
                "head_sha": head_sha if head_sha != "UNBORN_HEAD" else "",
                "fingerprint": "",
                "tracked_changed": 0,
                "staged_changed": 0,
                "unstaged_changed": 0,
                "untracked_count": 0,
                "excluded_state_files": 0,
                "reason": "git_status_failed",
            }
        raw_entries = _parse_porcelain_z(st_proc.stdout)
    except Exception:
        return {
            "available": False,
            "clean": None,
            "head_sha": head_sha if head_sha != "UNBORN_HEAD" else "",
            "fingerprint": "",
            "tracked_changed": 0,
            "staged_changed": 0,
            "unstaged_changed": 0,
            "untracked_count": 0,
            "excluded_state_files": 0,
            "reason": "git_status_error",
        }

    excluded_state_files = 0
    relevant: list[tuple[str, str]] = []
    for xy, rel_path in raw_entries:
        if _is_excluded_state_path(rel_path):
            excluded_state_files += 1
            continue
        relevant.append((xy, rel_path))

    relevant.sort(key=lambda item: (item[1], item[0]))

    h = hashlib.sha256()
    h.update(b"HEAD:" + head_sha.encode("utf-8") + b"\n")

    staged_changed = 0
    unstaged_changed = 0
    untracked_count = 0
    tracked_changed = 0

    for xy, rel_path in relevant:
        h.update(f"ENTRY:{xy}:{rel_path}\n".encode("utf-8"))
        x_flag, y_flag = xy[0], xy[1]
        if xy == "??":
            untracked_count += 1
        else:
            tracked_changed += 1
            if x_flag != " ":
                staged_changed += 1
            if y_flag != " ":
                unstaged_changed += 1

        # Hash staged index blob content when path has staged changes
        if x_flag not in (" ", "?"):
            try:
                sp = subprocess.run(
                    ["git", "-C", str(root), "show", f":{rel_path}"],
                    capture_output=True,
                    timeout=5,
                )
                h.update(b"STAGED:")
                if sp.returncode == 0:
                    h.update(hashlib.sha256(sp.stdout).digest())
                else:
                    h.update(b"<DELETED>")
                h.update(b"\n")
            except Exception:
                h.update(b"STAGED:<ERROR>\n")

        # Hash live worktree file content (captures edits to already-modified & untracked files)
        fp = root / rel_path
        h.update(b"WORKTREE:")
        if fp.is_file():
            wh = hashlib.sha256()
            _hash_file_chunks(wh, fp)
            h.update(wh.digest())
        elif fp.is_symlink():
            try:
                h.update(b"SYMLINK:" + str(fp.readlink()).encode("utf-8", errors="replace"))
            except OSError:
                h.update(b"<SYMLINK_ERR>")
        else:
            h.update(b"<MISSING>")
        h.update(b"\n")

    return {
        "available": True,
        "clean": len(relevant) == 0,
        "head_sha": head_sha,
        "fingerprint": h.hexdigest(),
        "tracked_changed": tracked_changed,
        "staged_changed": staged_changed,
        "unstaged_changed": unstaged_changed,
        "untracked_count": untracked_count,
        "excluded_state_files": excluded_state_files,
        "reason": "ok",
    }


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
    worktree_fingerprint: str | None = None,
) -> dict[str, Any]:
    """Append a structured, versioned v2.1 evidence record to harness/state/evidence.jsonl."""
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

    wt = compute_worktree_fingerprint(root)
    if commit_sha is None:
        sha = wt["head_sha"] if (wt["available"] and wt["head_sha"] != "UNBORN_HEAD") else get_head_sha(root)
    else:
        sha = str(commit_sha).strip()
    fp = wt["fingerprint"] if worktree_fingerprint is None else str(worktree_fingerprint).strip()

    rec: dict[str, Any] = {
        "evidence_id": ev_id,
        "schema_version": "2.1",
        "gate": g,
        "project_id": pid,
        "run_id": (run_id or "").strip(),
        "commit_sha": sha,
        "worktree_fingerprint": fp,
        "worktree_clean": wt["clean"],
        "worktree_tracked_changed": wt["tracked_changed"],
        "worktree_untracked": wt["untracked_count"],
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


def evaluate_evidence_state(project_root: Path, rec: dict[str, Any]) -> dict[str, Any]:
    """Classify an evidence record as 'valid', 'stale', or 'unverifiable' against current git state."""
    ev_sha = str(rec.get("commit_sha") or "").strip()
    ev_fp = str(rec.get("worktree_fingerprint") or "").strip()
    wt = compute_worktree_fingerprint(project_root)

    if not wt["available"] or (not ev_sha and not ev_fp):
        return {
            "status": "unverifiable",
            "reason": "not_a_git_repo" if not wt["available"] else "missing_evidence_metadata",
            "current_head": wt.get("head_sha", ""),
            "current_fingerprint": wt.get("fingerprint", ""),
            "excluded_state_files": wt.get("excluded_state_files", 0),
        }

    cur_sha = str(wt.get("head_sha") or "")
    cur_fp = str(wt.get("fingerprint") or "")

    # Check HEAD commit match (prefix match preserves compatibility with legacy short SHAs)
    if ev_sha and cur_sha and not (cur_sha.startswith(ev_sha) or ev_sha.startswith(cur_sha)):
        return {
            "status": "stale",
            "reason": "head_sha_changed",
            "current_head": cur_sha,
            "current_fingerprint": cur_fp,
            "excluded_state_files": wt.get("excluded_state_files", 0),
        }

    # Check SHA-256 content fingerprint when recorded (v2.1+)
    if ev_fp:
        if ev_fp != cur_fp:
            return {
                "status": "stale",
                "reason": "worktree_content_changed",
                "current_head": cur_sha,
                "current_fingerprint": cur_fp,
                "excluded_state_files": wt.get("excluded_state_files", 0),
            }
        return {
            "status": "valid",
            "reason": "head_and_worktree_match",
            "current_head": cur_sha,
            "current_fingerprint": cur_fp,
            "excluded_state_files": wt.get("excluded_state_files", 0),
        }

    # Legacy v2.0 record (no worktree_fingerprint): dirty relevant worktree invalidates it
    if wt.get("clean") is False:
        return {
            "status": "stale",
            "reason": "dirty_worktree_legacy_evidence",
            "current_head": cur_sha,
            "current_fingerprint": cur_fp,
            "excluded_state_files": wt.get("excluded_state_files", 0),
        }
    return {
        "status": "valid",
        "reason": "legacy_head_match_clean",
        "current_head": cur_sha,
        "current_fingerprint": cur_fp,
        "excluded_state_files": wt.get("excluded_state_files", 0),
    }


def is_evidence_stale(project_root: Path, rec: dict[str, Any]) -> bool:
    """Return True when evidence is stale due to HEAD commit drift or worktree content changes."""
    return evaluate_evidence_state(project_root, rec)["status"] == "stale"

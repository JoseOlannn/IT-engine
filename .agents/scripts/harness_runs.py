#!/usr/bin/env python3
"""IT Engine Lab v7.5.0 — Task Graph DAG, Run Ledger & SHA-256 Approvals (pure Python 3 stdlib).

Single source of truth (append-only JSONL, LF endings):
  - `harness/state/runs.jsonl`       (run lifecycle & task transitions)
  - `harness/state/approvals.jsonl`  (SHA-256 argument-bound human approvals)
"""

from __future__ import annotations

import hashlib
import json
import re
import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


VALID_MODES: frozenset[str] = frozenset({"supervised", "hybrid", "autonomous"})
VALID_TASK_STATUS: frozenset[str] = frozenset({"pending", "ready", "running", "completed", "failed", "blocked", "cancelled"})


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _runs_path(project_root: Path) -> Path:
    return project_root.resolve() / "harness" / "state" / "runs.jsonl"


def _approvals_path(project_root: Path) -> Path:
    return project_root.resolve() / "harness" / "state" / "approvals.jsonl"


def _append_jsonl(path: Path, record: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(record, ensure_ascii=True) + "\n")


def _canonical_hash(action: str, args_payload: Any) -> str:
    blob = json.dumps({"action": str(action or "").strip(), "args": args_payload}, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def parse_tasks_dag(tasks_md: Path) -> dict[str, Any]:
    """Parse tasks.md into tasks with dependency edges, checking missing deps & cycles."""
    if not tasks_md.is_file():
        return {"ok": True, "tasks": [], "cycles": [], "missing_deps": []}

    text = tasks_md.read_text(encoding="utf-8", errors="replace")
    tasks: list[dict[str, Any]] = []
    cur: dict[str, Any] | None = None

    for raw in text.splitlines():
        m_head = re.match(r"^- \[([ xX!])\]\s+\*\*([A-Za-z0-9_.-]+)\*\*\s*(.*)$", raw)
        if m_head:
            if cur is not None:
                tasks.append(cur)
            mark = m_head.group(1)
            tid = m_head.group(2).strip()
            title = re.sub(r"`[^`]+`\s*[—-]?\s*", "", m_head.group(3)).strip() or m_head.group(3).strip()
            cur = {
                "task_id": tid,
                "title": title[:160],
                "deps": [],
                "role": "role-developer",
                "tier": "T1",
                "verify": "",
                "status": "completed" if mark.lower() == "x" else "pending",
                "evidence_id": "",
            }
            continue
        if cur is None:
            continue
        s = raw.strip()
        m_dep = re.search(r"(?:depends|deps)`?\s*:\s*`?([A-Za-z0-9_.,\s-]+)`?", s, re.IGNORECASE)
        if m_dep:
            dep_ids = [d.strip().strip("`") for d in re.split(r"[,\s]+", m_dep.group(1)) if d.strip() and d.strip().lower() not in ("none", "-")]
            cur["deps"] = list(dict.fromkeys(cur["deps"] + dep_ids))
        m_role = re.search(r"`role`\s*:\s*`([^`]+)`", s)
        if m_role:
            cur["role"] = m_role.group(1).strip()
        m_tier = re.search(r"`tier`\s*:\s*`(T1_fast|T[0-3])", s)
        if m_tier:
            cur["tier"] = m_tier.group(1).strip()
        m_ver = re.search(r"`verify`\s*:\s*`([^`]+)`", s)
        if m_ver:
            cur["verify"] = m_ver.group(1).strip()

    if cur is not None:
        tasks.append(cur)

    by_id = {t["task_id"]: t for t in tasks}
    missing_deps: list[str] = []
    for t in tasks:
        for d in t["deps"]:
            if d not in by_id:
                missing_deps.append(f"{t['task_id']}->{d}")

    # 3-color DFS cycle detection (0=unvisited, 1=visiting, 2=done)
    color: dict[str, int] = {tid: 0 for tid in by_id}
    cycles: list[str] = []

    def _dfs(node: str, stack: list[str]) -> None:
        color[node] = 1
        stack.append(node)
        for dep in by_id[node]["deps"]:
            if dep not in by_id:
                continue
            if color[dep] == 1:
                idx = stack.index(dep)
                cycles.append("->".join(stack[idx:] + [dep]))
            elif color[dep] == 0:
                _dfs(dep, stack)
        stack.pop()
        color[node] = 2

    for tid in by_id:
        if color[tid] == 0:
            _dfs(tid, [])

    # Mark initial ready tasks
    done_ids = {t["task_id"] for t in tasks if t["status"] == "completed"}
    for t in tasks:
        if t["status"] == "pending" and all(d in done_ids for d in t["deps"]):
            t["status"] = "ready"

    return {
        "ok": not cycles and not missing_deps,
        "tasks": tasks,
        "cycles": cycles,
        "missing_deps": missing_deps,
    }


def load_runs(project_root: Path) -> dict[str, dict[str, Any]]:
    """Reconstruct latest state of all runs from harness/state/runs.jsonl."""
    rp = _runs_path(project_root)
    if not rp.is_file():
        return {}
    runs: dict[str, dict[str, Any]] = {}
    for ln in rp.read_text(encoding="utf-8", errors="replace").splitlines():
        if not ln.strip():
            continue
        try:
            ev = json.loads(ln)
        except Exception:
            continue
        rid = str(ev.get("run_id") or "")
        if not rid:
            continue
        etype = str(ev.get("event") or "")
        if etype == "run.created":
            runs[rid] = dict(ev.get("state") or {})
        elif rid in runs:
            st = runs[rid]
            if etype == "run.status":
                st["status"] = ev.get("status", st.get("status"))
                st["updated_at"] = ev.get("ts", st.get("updated_at"))
            elif etype == "task.updated":
                tid = str(ev.get("task_id") or "")
                new_s = str(ev.get("status") or "")
                for t in st.get("tasks") or []:
                    if t["task_id"] == tid:
                        t["status"] = new_s
                        if ev.get("evidence_id"):
                            t["evidence_id"] = ev["evidence_id"]
                        break
                _refresh_ready_tasks(st)
                st["updated_at"] = ev.get("ts", st.get("updated_at"))
    return runs


def _refresh_ready_tasks(run_state: dict[str, Any]) -> None:
    tasks = run_state.get("tasks") or []
    done = {t["task_id"] for t in tasks if t.get("status") == "completed"}
    for t in tasks:
        if t.get("status") == "pending" and all(d in done for d in (t.get("deps") or [])):
            t["status"] = "ready"
    if tasks and all(t.get("status") == "completed" for t in tasks):
        run_state["status"] = "completed"


def create_run(
    project_root: Path,
    *,
    project_id: str = "",
    objective: str = "",
    mode: str = "hybrid",
    budget_tokens: int = 50000,
    max_retries: int = 3,
    tasks_path: Path | None = None,
) -> dict[str, Any]:
    """Create a validated DAG execution run persisted to harness/state/runs.jsonl."""
    m = (mode or "hybrid").strip().lower()
    if m not in VALID_MODES:
        return {"ok": False, "error": f"Invalid mode '{mode}'. Choose: {sorted(VALID_MODES)}."}
    root = project_root.resolve()
    pid = (project_id or "").strip()
    if not pid:
        prog = root / "harness" / "state" / "PROGRESS.md"
        if prog.is_file():
            for ln in prog.read_text(encoding="utf-8", errors="replace").splitlines()[:20]:
                if ln.strip().startswith("slug:"):
                    pid = ln.split(":", 1)[1].strip().strip('"').strip("'")
                    break
        pid = pid or root.name

    t_md = tasks_path or (root / "harness" / "specs" / "projects" / pid / "tasks.md")
    dag = parse_tasks_dag(t_md)
    if not dag["ok"]:
        return {
            "ok": False,
            "error": "Task DAG validation failed.",
            "cycles": dag["cycles"],
            "missing_deps": dag["missing_deps"],
        }

    now = _utc_now()
    run_id = f"RUN-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"
    state: dict[str, Any] = {
        "run_id": run_id,
        "project_id": pid,
        "objective": (objective or f"Run for {pid}").strip()[:240],
        "mode": m,
        "status": "running" if any(t["status"] != "completed" for t in dag["tasks"]) else ("completed" if dag["tasks"] else "created"),
        "budget_tokens": max(1000, int(budget_tokens)),
        "max_retries": max(0, int(max_retries)),
        "tasks": dag["tasks"],
        "created_at": now,
        "updated_at": now,
    }
    _append_jsonl(_runs_path(root), {"ts": now, "event": "run.created", "run_id": run_id, "state": state})
    return {"ok": True, "run": state}


def get_run(project_root: Path, run_id: str) -> dict[str, Any] | None:
    return load_runs(project_root).get((run_id or "").strip())


def get_active_run(project_root: Path) -> dict[str, Any] | None:
    runs = list(load_runs(project_root).values())
    if not runs:
        return None
    for r in reversed(runs):
        if r.get("status") in ("running", "paused", "awaiting_approval", "created"):
            return _summarize_run(project_root, r)
    return _summarize_run(project_root, runs[-1])


def _summarize_run(project_root: Path, run_state: dict[str, Any]) -> dict[str, Any]:
    tasks = run_state.get("tasks") or []
    done = sum(1 for t in tasks if t.get("status") == "completed")
    pending_apr = sum(
        1 for a in load_approvals(project_root).values()
        if a.get("run_id") == run_state.get("run_id") and a.get("status") == "pending"
    )
    return {
        "run_id": run_state.get("run_id"),
        "project_id": run_state.get("project_id"),
        "mode": run_state.get("mode"),
        "status": run_state.get("status"),
        "done": done,
        "total": len(tasks),
        "pending_approvals": pending_apr,
    }


def transition_run(project_root: Path, run_id: str, action: str) -> dict[str, Any]:
    """Pause, resume, or cancel a run cleanly (persisted event)."""
    act_map = {"pause": "paused", "resume": "running", "cancel": "cancelled"}
    target_status = act_map.get((action or "").strip().lower())
    if not target_status:
        return {"ok": False, "error": f"Invalid action '{action}'. Choose: pause|resume|cancel."}
    st = get_run(project_root, run_id)
    if st is None:
        return {"ok": False, "error": f"Run not found: {run_id}"}
    if st.get("status") in ("completed", "cancelled") and action != "cancel":
        return {"ok": False, "error": f"Cannot {action} run in terminal state '{st.get('status')}'."}
    now = _utc_now()
    _append_jsonl(_runs_path(project_root), {"ts": now, "event": "run.status", "run_id": run_id, "status": target_status})
    st["status"] = target_status
    st["updated_at"] = now
    return {"ok": True, "run": st}


def next_ready_tasks(project_root: Path, run_id: str) -> dict[str, Any]:
    """Return uncompleted tasks whose dependencies are satisfied (never repeats completed tasks)."""
    st = get_run(project_root, run_id)
    if st is None:
        return {"ok": False, "error": f"Run not found: {run_id}"}
    if st.get("status") in ("paused", "cancelled", "completed"):
        return {"ok": True, "run_id": run_id, "status": st.get("status"), "ready": []}
    ready = [t for t in (st.get("tasks") or []) if t.get("status") == "ready"]
    return {"ok": True, "run_id": run_id, "status": st.get("status"), "ready": ready}


def complete_task(
    project_root: Path,
    run_id: str,
    task_id: str,
    *,
    status: str = "completed",
    evidence_id: str = "",
) -> dict[str, Any]:
    """Record task completion/failure and advance dependent tasks in the DAG."""
    ns = (status or "completed").strip().lower()
    if ns not in VALID_TASK_STATUS:
        return {"ok": False, "error": f"Invalid task status '{status}'."}
    st = get_run(project_root, run_id)
    if st is None:
        return {"ok": False, "error": f"Run not found: {run_id}"}
    if not any(t["task_id"] == task_id for t in (st.get("tasks") or [])):
        return {"ok": False, "error": f"Task '{task_id}' not found in run '{run_id}'."}
    now = _utc_now()
    _append_jsonl(
        _runs_path(project_root),
        {"ts": now, "event": "task.updated", "run_id": run_id, "task_id": task_id, "status": ns, "evidence_id": evidence_id},
    )
    updated = get_run(project_root, run_id)
    return {"ok": True, "run": updated}


def load_approvals(project_root: Path) -> dict[str, dict[str, Any]]:
    ap = _approvals_path(project_root)
    if not ap.is_file():
        return {}
    out: dict[str, dict[str, Any]] = {}
    for ln in ap.read_text(encoding="utf-8", errors="replace").splitlines():
        if not ln.strip():
            continue
        try:
            ev = json.loads(ln)
        except Exception:
            continue
        aid = str(ev.get("approval_id") or "")
        if not aid:
            continue
        if ev.get("event") == "approval.requested":
            out[aid] = dict(ev.get("record") or {})
        elif ev.get("event") == "approval.decided" and aid in out:
            out[aid]["status"] = ev.get("decision")
            out[aid]["decided_by"] = ev.get("decided_by", "human")
            out[aid]["decided_at"] = ev.get("ts")
    return out


def request_approval(
    project_root: Path,
    run_id: str,
    *,
    action: str,
    args_payload: Any,
    risk: str = "critical",
    reason: str = "",
) -> dict[str, Any]:
    """Create a pending human approval bound to SHA-256 of exact (action, args_payload)."""
    now = _utc_now()
    aid = f"APR-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"
    rec = {
        "approval_id": aid,
        "run_id": run_id,
        "action": str(action or "").strip(),
        "payload_hash": _canonical_hash(action, args_payload),
        "risk": risk,
        "reason": reason[:240],
        "status": "pending",
        "created_at": now,
    }
    _append_jsonl(_approvals_path(project_root), {"ts": now, "event": "approval.requested", "approval_id": aid, "record": rec})
    return {"ok": True, "approval": rec}


def decide_approval(
    project_root: Path,
    approval_id: str,
    *,
    decision: str = "approved",
    decided_by: str = "human",
) -> dict[str, Any]:
    dec = (decision or "").strip().lower()
    if dec not in ("approved", "rejected", "expired", "cancelled"):
        return {"ok": False, "error": f"Invalid decision '{decision}'."}
    all_ap = load_approvals(project_root)
    if approval_id not in all_ap:
        return {"ok": False, "error": f"Approval not found: {approval_id}"}
    now = _utc_now()
    _append_jsonl(
        _approvals_path(project_root),
        {"ts": now, "event": "approval.decided", "approval_id": approval_id, "decision": dec, "decided_by": decided_by},
    )
    return {"ok": True, "approval": load_approvals(project_root)[approval_id]}


def verify_approval(
    project_root: Path,
    approval_id: str,
    *,
    action: str,
    args_payload: Any,
) -> dict[str, Any]:
    """Verify approval is granted AND exact action+args SHA-256 matches (prevents tampering)."""
    rec = load_approvals(project_root).get(approval_id)
    if rec is None:
        return {"valid": False, "reason": "approval_not_found"}
    if rec.get("status") != "approved":
        return {"valid": False, "reason": f"status_{rec.get('status')}"}
    expected = _canonical_hash(action, args_payload)
    if rec.get("payload_hash") != expected:
        return {"valid": False, "reason": "payload_hash_mismatch"}
    return {"valid": True, "approval_id": approval_id, "payload_hash": expected}

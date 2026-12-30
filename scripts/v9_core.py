#!/usr/bin/env python3
"""IT-ENGINE v9.0 (Beta) — Autonomous Engineering Core & Control Center Facade.

Pure Python 3.11+ stdlib. Includes 10-state TaskLifecycle FSM, repo-aware TaskPlanner,
priority + file-lock conflict-safe DagOrchestrator, checkpoints/resume & EngineeringControlCenter.
"""

from __future__ import annotations

import enum
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

try:
    from v9_intelligence import ProjectIntelligence
    from v9_memory import EngineeringMemory
    from v9_router import AdaptiveIntelligenceRouter, OutcomeTracker
    from v9_security import SecurityLevel, SecurityPolicy, utc_now
    from v9_verifier import IndependentVerifier, VerificationReport
except ImportError:
    from .v9_intelligence import ProjectIntelligence
    from .v9_memory import EngineeringMemory
    from .v9_router import AdaptiveIntelligenceRouter, OutcomeTracker
    from .v9_security import SecurityLevel, SecurityPolicy, utc_now
    from .v9_verifier import IndependentVerifier, VerificationReport

V9_ENGINE_VERSION = "9.0.0-beta.1"


class TaskState(str, enum.Enum):
    CREATED = "CREATED"
    ANALYZING = "ANALYZING"
    PLANNING = "PLANNING"
    READY = "READY"
    RUNNING = "RUNNING"
    VERIFYING = "VERIFYING"
    BLOCKED = "BLOCKED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


VALID_TRANSITIONS: dict[TaskState, frozenset[TaskState]] = {
    TaskState.CREATED: frozenset({TaskState.ANALYZING, TaskState.BLOCKED, TaskState.CANCELLED}),
    TaskState.ANALYZING: frozenset({TaskState.PLANNING, TaskState.BLOCKED, TaskState.FAILED, TaskState.CANCELLED}),
    TaskState.PLANNING: frozenset({TaskState.READY, TaskState.BLOCKED, TaskState.FAILED, TaskState.CANCELLED}),
    TaskState.READY: frozenset({TaskState.RUNNING, TaskState.BLOCKED, TaskState.CANCELLED}),
    TaskState.RUNNING: frozenset({TaskState.VERIFYING, TaskState.BLOCKED, TaskState.FAILED, TaskState.CANCELLED}),
    TaskState.VERIFYING: frozenset({TaskState.COMPLETED, TaskState.FAILED, TaskState.BLOCKED, TaskState.RUNNING, TaskState.CANCELLED}),
    TaskState.BLOCKED: frozenset({TaskState.READY, TaskState.ANALYZING, TaskState.FAILED, TaskState.CANCELLED}),
    TaskState.COMPLETED: frozenset(),
    TaskState.FAILED: frozenset({TaskState.READY, TaskState.CANCELLED}),
    TaskState.CANCELLED: frozenset(),
}


@dataclass
class TaskSpec:
    id: str
    objective: str
    scope: list[str]
    acceptance_criteria: list[str]
    depends_on: list[str] = field(default_factory=list)
    constraints: list[str] = field(default_factory=list)
    priority: int = 1  # 0=highest .. 3=lowest
    budget_usd: float = 0.50
    max_retries: int = 1
    max_duration_s: float = 60.0
    risk: str = "low"
    validation_strategy: str = "independent_test"
    producer_agent: str = "coder-agent"
    state: TaskState = TaskState.CREATED
    attempts: int = 0
    history: list[dict[str, str]] = field(default_factory=list)

    def transition(self, next_state: TaskState, reason: str = "") -> None:
        if next_state not in VALID_TRANSITIONS[self.state]:
            raise ValueError(f"Invalid transition for {self.id}: {self.state.value} -> {next_state.value}")
        self.history.append({"ts": utc_now(), "from": self.state.value, "to": next_state.value, "reason": reason})
        self.state = next_state

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "objective": self.objective,
            "scope": list(self.scope),
            "acceptance_criteria": list(self.acceptance_criteria),
            "depends_on": list(self.depends_on),
            "constraints": list(self.constraints),
            "priority": self.priority,
            "budget_usd": self.budget_usd,
            "max_retries": self.max_retries,
            "max_duration_s": self.max_duration_s,
            "risk": self.risk,
            "validation_strategy": self.validation_strategy,
            "producer_agent": self.producer_agent,
            "state": self.state.value,
            "attempts": self.attempts,
            "history": list(self.history),
        }


@dataclass
class OperationRecord:
    task_id: str
    agent: str
    tool: str
    action: str
    input_summary: str
    output_summary: str
    duration_ms: float
    cost_usd: float
    permission_level: int
    ok: bool
    ts: str = field(default_factory=utc_now)

    def to_dict(self) -> dict[str, Any]:
        return {
            "ts": self.ts,
            "task_id": self.task_id,
            "agent": self.agent,
            "tool": self.tool,
            "action": self.action,
            "input_summary": self.input_summary[:200],
            "output_summary": self.output_summary[:200],
            "duration_ms": round(self.duration_ms, 2),
            "cost_usd": round(self.cost_usd, 6),
            "permission_level": self.permission_level,
            "ok": self.ok,
        }


class TaskPlanner:
    """Repo-aware deterministic objective decomposition into a prioritized TaskSpec DAG."""

    @staticmethod
    def decompose_objective(objective: str, intel: ProjectIntelligence, *, max_targets: int = 3) -> list[TaskSpec]:
        ctx = intel.retrieve_relevant_context(objective, max_chars=2500, top_k=max_targets)
        target_files = [item["file"] for item in ctx["files"]]
        risk_info = intel.classify_change_risk(target_files)
        risk_lbl = str(risk_info.get("level") or "low")
        test_candidates: list[str] = []
        for tf in target_files:
            imp = intel.impact_analysis(tf)
            for tc in (imp.get("test_candidates") or []):
                if tc not in test_candidates:
                    test_candidates.append(tc)

        tasks = [
            TaskSpec(
                id="T1_ANALYZE",
                objective=f"Inspect scope & risks for: {objective[:120]}",
                scope=[],
                acceptance_criteria=["Relevant files mapped", "Change risk classified", "No unverified assumptions"],
                priority=0,
                risk="low",
                validation_strategy="ast_context_check",
                producer_agent="research-agent",
            ),
            TaskSpec(
                id="T2_IMPLEMENT",
                objective=f"Implement minimal verified change for: {objective[:120]}",
                scope=target_files,
                acceptance_criteria=["Minimal diff in scoped files", "0 syntax/security issues", "No protected test edits"],
                depends_on=["T1_ANALYZE"],
                constraints=["Pure stdlib", "LF endings", "Preserve v8.3.0 contracts"],
                priority=1,
                risk=risk_lbl,
                validation_strategy="static_and_unit_tests",
                producer_agent="coder-agent",
            ),
            TaskSpec(
                id="T3_VERIFY",
                objective=f"Independently verify tests & security for: {objective[:120]}",
                scope=test_candidates[:3],
                acceptance_criteria=["Independent verifier PASS", "0 regressions", "0 secret/tamper findings"],
                depends_on=["T2_IMPLEMENT"],
                priority=1,
                risk=risk_lbl,
                validation_strategy="independent_verifier",
                producer_agent="qa-agent",
            ),
        ]
        return tasks


class DagOrchestrator:
    """Bounded DAG executor with cycle checks, priority + file-conflict waves & JSON checkpoints."""

    def __init__(
        self,
        workspace_root: Path,
        *,
        checkpoint_path: Path | None = None,
        policy: SecurityPolicy | None = None,
        verifier: IndependentVerifier | None = None,
        total_budget_usd: float = 5.0,
        max_iterations: int = 50,
    ) -> None:
        self.workspace_root = Path(workspace_root).resolve()
        self.checkpoint_path = Path(checkpoint_path) if checkpoint_path else (self.workspace_root / "harness" / "state" / "v9" / "checkpoint.json")
        self.policy = policy or SecurityPolicy(self.workspace_root)
        self.verifier = verifier or IndependentVerifier()
        self.total_budget_usd = total_budget_usd
        self.max_iterations = max_iterations
        self.operations: list[OperationRecord] = []
        self.reports: dict[str, VerificationReport] = {}
        self.spent_usd = 0.0
        self._lock = threading.Lock()

    @staticmethod
    def detect_cycles(tasks: dict[str, TaskSpec]) -> list[list[str]]:
        color: dict[str, int] = {}
        cycles: list[list[str]] = []

        def dfs(nid: str, stack: list[str]) -> None:
            color[nid] = 1
            for dep in tasks[nid].depends_on:
                if dep not in tasks:
                    continue
                if color.get(dep) == 1:
                    cycles.append(stack[stack.index(dep):] + [dep])
                elif color.get(dep, 0) == 0:
                    dfs(dep, stack + [dep])
            color[nid] = 2

        for tid in sorted(tasks):
            if color.get(tid, 0) == 0:
                dfs(tid, [tid])
        return cycles

    @staticmethod
    def build_conflict_safe_waves(tasks: dict[str, TaskSpec], completed: set[str]) -> list[list[str]]:
        pending = set(tasks) - completed
        waves: list[list[str]] = []
        done = set(completed)
        while pending:
            ready = sorted(
                (t for t in pending if all(d in done for d in tasks[t].depends_on)),
                key=lambda tid: (tasks[tid].priority, tid),
            )
            if not ready:
                break
            wave: list[str] = []
            locked_scopes: set[str] = set()
            for tid in ready:
                scope = set(tasks[tid].scope)
                if scope and (scope & locked_scopes):
                    continue
                wave.append(tid)
                locked_scopes |= scope
            if not wave:
                wave = [ready[0]]
            waves.append(wave)
            done.update(wave)
            pending.difference_update(wave)
        return waves

    def save_checkpoint(self, run_id: str, tasks: dict[str, TaskSpec], status: str) -> None:
        payload = {
            "run_id": run_id,
            "engine_version": V9_ENGINE_VERSION,
            "status": status,
            "updated_at": utc_now(),
            "spent_usd": round(self.spent_usd, 6),
            "tasks": {tid: t.to_dict() for tid, t in tasks.items()},
            "operations": [op.to_dict() for op in self.operations],
            "verifications": {tid: rep.to_dict() for tid, rep in self.reports.items()},
        }
        self.checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
        self.checkpoint_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n")

    def load_checkpoint(self) -> dict[str, Any] | None:
        if not self.checkpoint_path.is_file():
            return None
        return json.loads(self.checkpoint_path.read_text(encoding="utf-8"))

    def run(
        self,
        run_id: str,
        task_list: list[TaskSpec],
        executor: Callable[[TaskSpec], dict[str, Any]],
        *,
        max_workers: int = 2,
        cancel_event: threading.Event | None = None,
        resume_from_checkpoint: bool = False,
    ) -> dict[str, Any]:
        tasks: dict[str, TaskSpec] = {t.id: t for t in task_list}
        for t in tasks.values():
            for dep in t.depends_on:
                if dep not in tasks:
                    return {"ok": False, "status": "invalid_dag", "error": f"missing_dep:{t.id}->{dep}"}
        cycles = self.detect_cycles(tasks)
        if cycles:
            return {"ok": False, "status": "cycle_detected", "cycles": cycles}

        completed_ids: set[str] = set()
        if resume_from_checkpoint:
            ckpt = self.load_checkpoint()
            if ckpt:
                self.spent_usd = float(ckpt.get("spent_usd") or 0.0)
                for tid, saved in (ckpt.get("tasks") or {}).items():
                    if tid in tasks and saved.get("state") == TaskState.COMPLETED.value:
                        tasks[tid].state = TaskState.COMPLETED
                        tasks[tid].attempts = int(saved.get("attempts") or 1)
                        completed_ids.add(tid)

        for t in tasks.values():
            if t.id not in completed_ids and t.state == TaskState.CREATED:
                t.transition(TaskState.ANALYZING, "dag_start")
                t.transition(TaskState.PLANNING, "scope_validated")
                t.transition(TaskState.READY, "dependencies_mapped")

        waves = self.build_conflict_safe_waves(tasks, completed_ids)
        iterations = 0
        final_status = "completed"
        skipped_resumed = sorted(completed_ids)

        def _exec_one(spec: TaskSpec) -> tuple[str, bool, str]:
            nonlocal iterations
            if cancel_event and cancel_event.is_set():
                spec.transition(TaskState.CANCELLED, "cancel_event")
                return spec.id, False, "cancelled"
            with self._lock:
                if self.spent_usd >= self.total_budget_usd:
                    spec.transition(TaskState.BLOCKED, "budget_exceeded")
                    return spec.id, False, "budget_exceeded"
                if iterations >= self.max_iterations:
                    spec.transition(TaskState.BLOCKED, "max_iterations_exceeded")
                    return spec.id, False, "max_iterations_exceeded"
                iterations += 1

            while spec.attempts <= spec.max_retries:
                spec.attempts += 1
                spec.transition(TaskState.RUNNING, f"attempt_{spec.attempts}")
                t0 = time.perf_counter()
                try:
                    out = executor(spec)
                except Exception as exc:
                    out = {"ok": False, "error": str(exc), "cost_usd": 0.0}
                dt_ms = (time.perf_counter() - t0) * 1000.0
                cost = float(out.get("cost_usd") or 0.0)
                with self._lock:
                    self.spent_usd += cost
                    self.operations.append(OperationRecord(
                        task_id=spec.id,
                        agent=spec.producer_agent,
                        tool=str(out.get("tool") or "executor"),
                        action=str(out.get("action") or "execute"),
                        input_summary=spec.objective,
                        output_summary=str(out.get("summary") or out.get("error") or ""),
                        duration_ms=dt_ms,
                        cost_usd=cost,
                        permission_level=int(out.get("permission_level") or SecurityLevel.L1_EXPERIMENTAL_WRITE),
                        ok=bool(out.get("ok")),
                    ))
                if not out.get("ok"):
                    spec.transition(TaskState.FAILED, str(out.get("error") or "executor_failed"))
                    if spec.attempts <= spec.max_retries:
                        spec.transition(TaskState.READY, "retry")
                        continue
                    return spec.id, False, "failed"

                spec.transition(TaskState.VERIFYING, "independent_check")
                if out.get("verification_report") is not None:
                    cand_rep = out["verification_report"]
                    if (
                        isinstance(cand_rep, VerificationReport)
                        and self.verifier.is_authentic_report(cand_rep, expected_task_id=spec.id)
                        and cand_rep.producer_agent != self.verifier.verifier_id
                    ):
                        rep = cand_rep
                    else:
                        rep = VerificationReport(
                            task_id=spec.id,
                            producer_agent=spec.producer_agent,
                            verifier_id=self.verifier.verifier_id,
                            agent_claimed_pass=bool(out.get("claimed_pass", True)),
                            observed_exit_code=1,
                            independently_verified=False,
                            verdict="FORGED_EVIDENCE_DETECTED",
                            test_hashes_before={},
                            test_hashes_after={},
                            stderr_excerpt="Unissued or forged verification_report rejected.",
                        )
                elif out.get("test_argv"):
                    rep = self.verifier.verify(
                        task_id=spec.id,
                        producer_agent=spec.producer_agent,
                        workspace_root=Path(out.get("workspace_root") or self.workspace_root),
                        test_argv=list(out["test_argv"]),
                        protected_tests=list(out.get("protected_tests") or []),
                        baseline_test_hashes=out.get("baseline_test_hashes"),
                        static_files=list(out.get("static_files") or []),
                        agent_claimed_pass=bool(out.get("claimed_pass", True)),
                        policy=self.policy,
                    )
                else:
                    ev_ok = bool(out.get("evidence_verified", False))
                    rep = VerificationReport(
                        task_id=spec.id,
                        producer_agent=spec.producer_agent,
                        verifier_id=self.verifier.verifier_id,
                        agent_claimed_pass=bool(out.get("claimed_pass", True)),
                        observed_exit_code=0 if ev_ok else 1,
                        independently_verified=ev_ok,
                        verdict="PASS" if ev_ok else "FAIL",
                        test_hashes_before={},
                        test_hashes_after={},
                    )

                with self._lock:
                    self.reports[spec.id] = rep
                if rep.independently_verified and rep.verdict == "PASS":
                    spec.transition(TaskState.COMPLETED, f"verified:{rep.evidence_id or 'ok'}")
                    return spec.id, True, "completed"
                spec.transition(TaskState.FAILED, f"verification_{rep.verdict}")
                if spec.attempts <= spec.max_retries and rep.verdict not in {"TAMPERING_DETECTED", "SELF_APPROVAL_BLOCKED", "FORGED_EVIDENCE_DETECTED"}:
                    spec.transition(TaskState.READY, "retry_after_verify_fail")
                    continue
                return spec.id, False, rep.verdict.lower()
            return spec.id, False, "failed"

        failed_ids: set[str] = set()
        for wave in waves:
            if cancel_event and cancel_event.is_set():
                final_status = "cancelled"
                break
            runnable: list[TaskSpec] = []
            for tid in wave:
                spec = tasks[tid]
                if any(d in failed_ids for d in spec.depends_on):
                    spec.transition(TaskState.BLOCKED, "upstream_dependency_failed")
                    failed_ids.add(tid)
                else:
                    runnable.append(spec)
            if not runnable:
                continue
            with ThreadPoolExecutor(max_workers=max(1, min(max_workers, len(runnable)))) as pool:
                futs = [pool.submit(_exec_one, sp) for sp in runnable]
                for fut in as_completed(futs):
                    tid, ok, st_lbl = fut.result()
                    if ok:
                        completed_ids.add(tid)
                    else:
                        failed_ids.add(tid)
                        if st_lbl == "cancelled":
                            final_status = "cancelled"
                        elif final_status == "completed":
                            final_status = "failed"
            self.save_checkpoint(run_id, tasks, "running" if final_status == "completed" else final_status)

        self.save_checkpoint(run_id, tasks, final_status)
        return {
            "ok": final_status == "completed" and len(completed_ids) == len(tasks),
            "engine_version": V9_ENGINE_VERSION,
            "run_id": run_id,
            "status": final_status,
            "waves": waves,
            "completed_tasks": sorted(completed_ids),
            "failed_tasks": sorted(failed_ids),
            "skipped_resumed_tasks": skipped_resumed,
            "spent_usd": round(self.spent_usd, 6),
            "iterations": iterations,
            "verifications": {k: v.to_dict() for k, v in self.reports.items()},
            "tasks": {k: v.to_dict() for k, v in tasks.items()},
        }


class EngineeringControlCenter:
    """Unified runtime facade for CLI, MCP, HTTP & Virtual Office integration."""

    def __init__(self, workspace_root: Path, state_dir: Path | None = None) -> None:
        self.workspace_root = Path(workspace_root).resolve()
        self.state_dir = Path(state_dir).resolve() if state_dir else (self.workspace_root / "harness" / "state" / "v9")
        self.policy = SecurityPolicy(self.workspace_root, audit_log=self.state_dir / "audit.jsonl")
        self.memory = EngineeringMemory(self.state_dir / "memory.jsonl")
        self.tracker = OutcomeTracker(self.state_dir / "routing_outcomes.jsonl")
        self.router = AdaptiveIntelligenceRouter(self.tracker)
        self.intel = ProjectIntelligence(self.workspace_root)
        self.verifier = IndependentVerifier()
        self.orchestrator = DagOrchestrator(
            self.workspace_root,
            checkpoint_path=self.state_dir / "checkpoint.json",
            policy=self.policy,
            verifier=self.verifier,
        )

    def status(self) -> dict[str, Any]:
        ckpt = self.orchestrator.load_checkpoint()
        scan = self.intel.scan()
        mem_exp = self.memory.export_json()
        return {
            "ok": True,
            "engine_version": V9_ENGINE_VERSION,
            "workspace": str(self.workspace_root),
            "repo_intelligence": {
                "file_count": scan["file_count"],
                "total_lines": scan["total_lines"],
                "cycle_count": len(scan["cycles"]),
                "fingerprint": scan["fingerprint"],
                "top_hotspot": scan["hotspots"][0] if scan["hotspots"] else None,
            },
            "last_run": {
                "run_id": ckpt.get("run_id") if ckpt else None,
                "status": ckpt.get("status") if ckpt else "idle",
                "spent_usd": ckpt.get("spent_usd") if ckpt else 0.0,
                "task_count": len(ckpt.get("tasks") or {}) if ckpt else 0,
            },
            "memory": {
                "store_counts": mem_exp["store_counts"],
                "contradiction_count": mem_exp["contradiction_count"],
            },
            "audit_tail_count": len(self.policy.read_audit_tail(limit=50)),
        }

    def plan_objective(self, objective: str) -> dict[str, Any]:
        specs = TaskPlanner.decompose_objective(objective, self.intel)
        tasks = {t.id: t for t in specs}
        cycles = self.orchestrator.detect_cycles(tasks)
        waves = self.orchestrator.build_conflict_safe_waves(tasks, set()) if not cycles else []
        return {
            "ok": not cycles,
            "engine_version": V9_ENGINE_VERSION,
            "objective": objective,
            "task_count": len(specs),
            "cycles": cycles,
            "conflict_safe_waves": waves,
            "tasks": [t.to_dict() for t in specs],
        }

    def cost_summary(self) -> dict[str, Any]:
        ckpt = self.orchestrator.load_checkpoint()
        ops = (ckpt.get("operations") or []) if ckpt else []
        by_agent: dict[str, float] = {}
        for op in ops:
            k = str(op.get("agent") or "unknown")
            by_agent[k] = round(by_agent.get(k, 0.0) + float(op.get("cost_usd") or 0.0), 6)
        return {"ok": True, "total_usd": round(sum(float(o.get("cost_usd") or 0.0) for o in ops), 6), "operation_count": len(ops), "by_agent": by_agent}

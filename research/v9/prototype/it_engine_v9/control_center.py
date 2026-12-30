"""Engineering Control Center: unified real-data CLI & JSON API for IT-ENGINE v9.0."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .core import DagOrchestrator, TaskSpec
from .intelligence import ProjectIntelligence
from .memory import EngineeringMemory
from .router import AdaptiveIntelligenceRouter, OutcomeTracker
from .security import SecurityPolicy
from .verifier import IndependentVerifier


class EngineeringControlCenter:
    """Facade exposing live state, planning, memory, routing, verification & audit APIs."""

    def __init__(self, workspace_root: Path, state_dir: Path | None = None) -> None:
        self.workspace_root = Path(workspace_root).resolve()
        self.state_dir = Path(state_dir).resolve() if state_dir else (self.workspace_root / ".v9_state")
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
            "version": "9.0.0-alpha.1",
            "workspace": str(self.workspace_root),
            "repo_intelligence": {
                "file_count": scan["file_count"],
                "total_lines": scan["total_lines"],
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

    def inspect_plan(self, task_specs: list[TaskSpec]) -> dict[str, Any]:
        tasks = {t.id: t for t in task_specs}
        cycles = self.orchestrator.detect_cycles(tasks)
        waves = self.orchestrator.build_conflict_safe_waves(tasks, set()) if not cycles else []
        return {
            "ok": not cycles,
            "task_count": len(tasks),
            "cycles": cycles,
            "conflict_safe_waves": waves,
            "tasks": [t.to_dict() for t in task_specs],
        }

    def audit_log(self, limit: int = 50) -> list[dict[str, Any]]:
        return self.policy.read_audit_tail(limit=limit)

    def cost_summary(self) -> dict[str, Any]:
        ckpt = self.orchestrator.load_checkpoint()
        ops = (ckpt.get("operations") or []) if ckpt else []
        return {
            "total_usd": round(sum(float(o.get("cost_usd") or 0.0) for o in ops), 6),
            "operation_count": len(ops),
            "by_agent": _sum_costs_by(ops, "agent"),
        }


def _sum_costs_by(ops: list[dict[str, Any]], key: str) -> dict[str, float]:
    out: dict[str, float] = {}
    for op in ops:
        k = str(op.get(key) or "unknown")
        out[k] = round(out.get(k, 0.0) + float(op.get("cost_usd") or 0.0), 6)
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="it-engine-v9", description="IT-ENGINE v9.0 Experimental Control Center")
    parser.add_argument("--workspace", default=".")
    parser.add_argument("--state-dir", default="")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    p_ctx = sub.add_parser("context")
    p_ctx.add_argument("query")
    p_ctx.add_argument("--max-chars", type=int, default=4000)
    p_rt = sub.add_parser("route")
    p_rt.add_argument("task_kind")
    p_rt.add_argument("--complexity", type=int, default=2)
    p_rt.add_argument("--deterministic", action="store_true")
    p_rt.add_argument("--local-only", action="store_true")
    sub.add_parser("memory")
    sub.add_parser("audit")
    sub.add_parser("costs")
    ns = parser.parse_args(argv)

    cc = EngineeringControlCenter(Path(ns.workspace), state_dir=Path(ns.state_dir) if ns.state_dir else None)
    if ns.cmd == "status":
        out: Any = cc.status()
    elif ns.cmd == "context":
        out = cc.intel.retrieve_relevant_context(ns.query, max_chars=ns.max_chars)
    elif ns.cmd == "route":
        out = cc.router.select(
            task_kind=ns.task_kind,
            complexity=ns.complexity,
            deterministic_capable=ns.deterministic,
            local_only=ns.local_only,
        ).to_dict()
    elif ns.cmd == "memory":
        out = cc.memory.export_json()
    elif ns.cmd == "audit":
        out = {"entries": cc.audit_log(limit=50)}
    else:
        out = cc.cost_summary()
    sys.stdout.write(json.dumps(out, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

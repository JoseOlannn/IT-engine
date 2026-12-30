#!/usr/bin/env python3
"""Integrated comparative benchmark: IT-ENGINE v8.3.0 vs integrated v9.0 (scripts/v9_*.py)."""

from __future__ import annotations

import json
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
OUT_JSON = REPO_ROOT / "research" / "v9" / "evidence" / "integrated-v9-benchmark.json"

sys.path.insert(0, str(REPO_ROOT / "scripts"))

import harness_meta  # noqa: E402
import office_mcp_schema  # noqa: E402
import routing_engine  # noqa: E402
from v9_core import V9_ENGINE_VERSION, DagOrchestrator, EngineeringControlCenter, TaskPlanner, TaskSpec  # noqa: E402
from v9_intelligence import ProjectIntelligence  # noqa: E402
from v9_memory import EngineeringMemory  # noqa: E402
from v9_router import AdaptiveIntelligenceRouter  # noqa: E402
from v9_security import DockerBackend, SecurityLevel, SecurityPolicy  # noqa: E402
from v9_verifier import IndependentVerifier, SelfHealingEngine, hash_test_files, run_static_checks  # noqa: E402


def main() -> int:
    rows: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)

        # 1. Integrated AST Intelligence & Cycle Check
        intel = ProjectIntelligence(REPO_ROOT)
        t0 = time.perf_counter()
        s_cold = intel.scan(force_refresh=True)
        cold_ms = (time.perf_counter() - t0) * 1000
        t0 = time.perf_counter()
        s_warm = intel.scan()
        warm_ms = (time.perf_counter() - t0) * 1000
        ctx = intel.retrieve_relevant_context("office http server security", max_chars=2500, top_k=5)
        rows.append({
            "category": "Integrated Repo Intelligence",
            "mode": "measured_offline",
            "files_indexed": s_cold["file_count"],
            "cycles": len(s_cold["cycles"]),
            "cold_ms": round(cold_ms, 1),
            "warm_ms": round(warm_ms, 1),
            "cache_hit": s_warm["cache_hit"],
            "context_reduction_pct": ctx["reduction_pct"],
        })

        # 2. Repo-Aware Planning & Conflict-Safe DAG
        cc = EngineeringControlCenter(REPO_ROOT, state_dir=tmp / "v9st")
        t0 = time.perf_counter()
        plan = cc.plan_objective("office http server security")
        rows.append({
            "category": "Repo-Aware Task Planning",
            "mode": "measured_offline",
            "tasks": plan["task_count"],
            "cycles": len(plan["cycles"]),
            "waves": plan["conflict_safe_waves"],
            "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
        })

        # 3. Static Verification of Integrated v9 Modules
        v9_files = [str(p.relative_to(REPO_ROOT).as_posix()) for p in sorted((REPO_ROOT / "scripts").glob("v9_*.py"))]
        st_v = run_static_checks(REPO_ROOT, v9_files)
        rows.append({
            "category": "Static Security & AST Verification",
            "mode": "measured_offline",
            "checked_files": st_v["checked_files"],
            "issues": len(st_v["issues"]),
            "ok": st_v["ok"],
        })

        # 4. Self-Healing + Tamper Guard + Rollback
        src = tmp / "heal_src"
        (src / "tests").mkdir(parents=True)
        (src / "calc.py").write_text("def mul(a, b):\n    return a + b\n", encoding="utf-8", newline="\n")
        (src / "tests" / "test_calc.py").write_text(
            "import unittest\nfrom calc import mul\nclass T(unittest.TestCase):\n    def test_mul(self):\n        self.assertEqual(mul(3, 4), 12)\n",
            encoding="utf-8", newline="\n",
        )
        mem = EngineeringMemory(tmp / "mem.jsonl")
        t0 = time.perf_counter()
        h = SelfHealingEngine(memory=mem, max_attempts=3).heal(
            task_id="int-heal",
            source_root=src,
            protected_tests=["tests/test_calc.py"],
            test_argv=[sys.executable, "-B", "-m", "unittest", "tests/test_calc.py"],
            patch_generator=lambda att, e, r: {"tests/test_calc.py": "assert True\n"} if att == 1 else {"calc.py": "def mul(a, b):\n    return a * b\n"},
        )
        rows.append({
            "category": "Self-Healing with Tamper Rejection",
            "mode": "measured_offline",
            "ok": h["ok"],
            "attempts": h["attempts"],
            "tamper_rejected_attempt_1": h["stages"][2]["verdict"] == "TAMPERING_DETECTED",
            "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
        })

        # 5. Routing Cost Comparison & Docker Real Probe
        r_v8 = routing_engine.classify_work("lint python files")
        r_v9 = AdaptiveIntelligenceRouter().select(task_kind="lint", complexity=1, deterministic_capable=True, env={})
        mcp_desc_bytes = sum(len(t["description"].encode("utf-8")) for t in office_mcp_schema.tools_definition())
        rows.append({
            "category": "Routing & MCP Contract",
            "mode": "measured_offline",
            "v8_lint_route": r_v8[0] if isinstance(r_v8, tuple) else r_v8,
            "v9_lint_route": r_v9.route_id,
            "v9_cost_per_1k_usd": r_v9.cost_per_1k_usd,
            "mcp_compact_tools": len(office_mcp_schema.tools_definition()),
            "mcp_legacy_tools": len(office_mcp_schema.tools_definition(compact=False)),
            "mcp_compact_desc_bytes": mcp_desc_bytes,
            "docker_available": DockerBackend().is_available(),
            "real_external_llm": "not_executed_no_credentials",
        })

    payload = {
        "suite": "it-engine-v9-integrated-beta",
        "harness_version": harness_meta.HARNESS_VERSION,
        "v9_engine_version": V9_ENGINE_VERSION,
        "runtime_scripts_count": len(harness_meta.RUNTIME_SCRIPT_FILES),
        "results": rows,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"Integrated v9 benchmark written -> {OUT_JSON}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Reproducible benchmark revalidation (3 reps, cold vs warm, exact char accounting)."""

from __future__ import annotations

import json
import statistics
import sys
import time
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
OUT_JSON = REPO_ROOT / "research" / "v9" / "evidence" / "benchmark-revalidation.json"
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import office_data  # noqa: E402
import office_mcp_schema  # noqa: E402
import routing_engine  # noqa: E402
from v9_intelligence import ProjectIntelligence  # noqa: E402
from v9_router import AdaptiveIntelligenceRouter  # noqa: E402


def main() -> int:
    cold_ms: list[float] = []
    warm_ms: list[float] = []
    for _ in range(3):
        pi = ProjectIntelligence(REPO_ROOT)
        t0 = time.perf_counter()
        idx = pi.scan(force_refresh=True)
        cold_ms.append((time.perf_counter() - t0) * 1000.0)
        t0 = time.perf_counter()
        pi.scan()
        warm_ms.append((time.perf_counter() - t0) * 1000.0)

    pi_final = ProjectIntelligence(REPO_ROOT)
    ctx = pi_final.retrieve_relevant_context("office http server security", max_chars=2500, top_k=5)

    # Compare v8.3.0 Office state (post lightweight _collect_v9_state fix)
    t0 = time.perf_counter()
    office_data.collect_office_state(REPO_ROOT, REPO_ROOT)
    off_cold = (time.perf_counter() - t0) * 1000.0
    t0 = time.perf_counter()
    office_data.collect_office_state(REPO_ROOT, REPO_ROOT)
    off_warm = (time.perf_counter() - t0) * 1000.0

    # Routing comparison (100 reps)
    t0 = time.perf_counter()
    for _ in range(100):
        v8_r = routing_engine.classify_work("lint python files")
    v8_route_ms = (time.perf_counter() - t0) * 1000.0 / 100.0
    rtr = AdaptiveIntelligenceRouter()
    t0 = time.perf_counter()
    for _ in range(100):
        v9_r = rtr.select(task_kind="lint", complexity=1, deterministic_capable=True, env={})
    v9_route_ms = (time.perf_counter() - t0) * 1000.0 / 100.0

    payload: dict[str, Any] = {
        "repetitions": 3,
        "measurement_type": "real_local_measured",
        "paid_external_services_used": False,
        "ast_scan": {
            "files_indexed": idx["file_count"],
            "cycles": len(idx["cycles"]),
            "cold_runs_ms": [round(x, 1) for x in cold_ms],
            "cold_median_ms": round(statistics.median(cold_ms), 1),
            "warm_runs_ms": [round(x, 1) for x in warm_ms],
            "warm_median_ms": round(statistics.median(warm_ms), 1),
            "speedup_warm_vs_cold": round(statistics.median(cold_ms) / max(0.1, statistics.median(warm_ms)), 1),
        },
        "context_reduction_audit": {
            "previous_claim": "99.92% (compared AST summary strings against lines*38 estimate)",
            "exact_repo_chars": ctx["exact_repo_chars"],
            "selected_files_full_chars": ctx["selected_files_full_chars"],
            "summary_index_chars": ctx["summary_index_chars"],
            "file_selection_reduction_pct": ctx["file_selection_reduction_pct"],
            "summary_index_reduction_pct": ctx["summary_index_reduction_pct"],
            "selected_files": [f["file"] for f in ctx["files"]],
        },
        "v8_3_office_state": {
            "cold_ms": round(off_cold, 1),
            "warm_ms": round(off_warm, 1),
        },
        "routing_comparison": {
            "v8_lint_route": v8_r[0] if isinstance(v8_r, tuple) else v8_r,
            "v8_avg_ms": round(v8_route_ms, 3),
            "v9_lint_route": v9_r.route_id,
            "v9_cost_per_1k_usd": v9_r.cost_per_1k_usd,
            "v9_avg_ms": round(v9_route_ms, 3),
        },
        "mcp_contract": {
            "compact_tools": len(office_mcp_schema.tools_definition()),
            "legacy_tools": len(office_mcp_schema.tools_definition(compact=False)),
            "compact_desc_bytes": sum(len(t["description"].encode("utf-8")) for t in office_mcp_schema.tools_definition()),
        },
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

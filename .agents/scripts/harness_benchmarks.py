#!/usr/bin/env python3
"""IT Engine Lab — Provider-Agnostic Equivalence Benchmarks (Pure Python 3 stdlib).

Runs the EXACT same provider-agnostic workflow (`analyze -> plan -> execute -> verify -> report`)
across multiple configured targets (`provider:<id>` or `agent:<id>`) without modifying workflow
structure. Strictly separates `measured`, `estimated`, and `unavailable` metrics and refuses
to declare a quality winner from mocks or missing quality evaluations.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Callable

try:
    from harness_meta import HARNESS_VERSION
    from harness_orchestrator import AGNOSTIC_STAGES, run_adaptive_workflow
except ImportError:
    from .harness_meta import HARNESS_VERSION
    from .harness_orchestrator import AGNOSTIC_STAGES, run_adaptive_workflow


__all__ = [
    "run_equivalence_benchmark",
]


def _parse_target(raw: str) -> tuple[str, str]:
    t = str(raw or "").strip()
    if ":" in t:
        kind, ident = t.split(":", 1)
        return kind.strip().lower(), ident.strip().lower()
    return "provider", t.lower()


def run_equivalence_benchmark(
    project_root: Path,
    objective: str,
    targets: list[str],
    *,
    execution_kind: str = "controlled_loopback",
    dry_run: bool = False,
    stages: tuple[str, ...] = AGNOSTIC_STAGES,
    env: dict[str, str] | None = None,
    which_fn: Callable[[str], str | None] | None = None,
    home_dir: Path | None = None,
    binary_overrides: dict[str, str] | None = None,
    base_url_overrides: dict[str, str] | None = None,
    timeout_s: float = 15.0,
) -> dict[str, Any]:
    """Compare targets on an identical provider-agnostic workflow with honest metric separation."""
    clean_targets = [str(t).strip() for t in targets if str(t).strip()]
    if not clean_targets:
        return {"ok": False, "error": "At least one target is required."}

    rows: list[dict[str, Any]] = []
    stage_sets: list[list[str]] = []

    for tgt in clean_targets:
        kind, ident = _parse_target(tgt)
        wf_ovr: dict[str, Any] = {
            "mode": "single",
            "routing_strategy": "manual",
            "primary_provider": ident if kind == "provider" else "",
            "primary_agent": ident if kind == "agent" else "",
            "fallback_policy": {"enabled": False, "allow_non_idempotent_retry": False, "require_compatible_capabilities": True},
        }
        rep = run_adaptive_workflow(
            project_root,
            objective,
            project_id=f"bench-{ident}",
            workflow_overrides=wf_ovr,
            stages=stages,
            dry_run=dry_run,
            env=env,
            which_fn=which_fn,
            home_dir=home_dir,
            binary_overrides=binary_overrides,
            base_url_overrides=base_url_overrides,
            timeout_s=timeout_s,
        )
        t_list = rep.get("tasks") or []
        stage_ids = [str(t.get("id") or "") for t in t_list]
        if stage_ids:
            stage_sets.append(stage_ids)
        completed = sum(1 for t in t_list if t.get("status") == "completed")
        total = len(t_list)
        total_ms = round(sum(float(t.get("duration_ms") or 0.0) for t in t_list), 1)
        in_tok = sum(int((t.get("usage") or {}).get("input_tokens") or 0) for t in t_list)
        out_tok = sum(int((t.get("usage") or {}).get("output_tokens") or 0) for t in t_list)
        retries = sum(max(0, int(t.get("attempts_made") or 1) - 1) for t in t_list)
        costs = [float(t["cost_usd"]) for t in t_list if isinstance(t.get("cost_usd"), (int, float))]
        cost_val = round(sum(costs), 6) if costs else None
        synth = str(rep.get("final_synthesis") or "")
        fp = hashlib.sha256(synth.encode("utf-8")).hexdigest()[:12]

        unavailable = ["quality_score", "local_ram_mb"]
        if cost_val is None:
            unavailable.append("cost_usd")

        rows.append(
            {
                "target": f"{kind}:{ident}",
                "ok": bool(rep.get("ok")),
                "status": rep.get("status", "failed"),
                "stage_ids": stage_ids,
                "measured": {
                    "duration_ms": total_ms,
                    "stages_completed": completed,
                    "stages_total": total,
                    "success_rate": round(completed / total, 3) if total else 0.0,
                    "input_tokens": in_tok,
                    "output_tokens": out_tok,
                    "cost_usd": cost_val,
                    "retries": retries,
                    "output_fingerprint": fp,
                },
                "estimated": {},
                "unavailable": unavailable,
                "error_code": rep.get("error_code", ""),
            }
        )

    structural_eq = len(stage_sets) == len(clean_targets) and all(s == stage_sets[0] for s in stage_sets)
    return {
        "ok": True,
        "version": HARNESS_VERSION,
        "objective": objective,
        "execution_kind": "dry_run" if dry_run else execution_kind,
        "structural_equivalence": structural_eq,
        "results": rows,
        "winner_declaration": (
            "not_declared_no_human_or_real_quality_eval"
            if dry_run or execution_kind != "real_provider"
            else "requires_explicit_quality_rubric"
        ),
        "secrets_exposed": False,
    }

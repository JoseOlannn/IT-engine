#!/usr/bin/env python3
"""IT Engine Lab v8.2.0 — Ultra-Eco Token Auditor, Pruning & Benchmarks Facade.

Pure Python 3 stdlib. Preserves the complete public API while delegating to flat,
cycle-free sibling modules:
  - `eco_audit.py`:      static token audit & compact HANDOFF.md generator
  - `eco_pruning.py`:    stack profile detection, reversible skill pruning & restore
  - `eco_benchmarks.py`: FinOps USD estimates, session benchmarks, snapshots & replay
"""

from __future__ import annotations

try:
    from eco_audit import (
        _est_tokens,
        _extract_skill_desc,
        _git_lines,
        _measure_agents_dir,
        _measure_rules_dir,
        _measure_skills_dir,
        _norm_file_bytes,
        audit_token_footprint,
        generate_handoff_snapshot,
    )
    from eco_benchmarks import (
        _TIER_REF_USD,
        benchmark_session_savings,
        build_session_replay,
        capture_eco_snapshot,
        compare_eco_baselines,
        estimate_finops_usd,
    )
    from eco_pruning import (
        detect_repo_profile,
        optimize_token_footprint,
        prune_skills_reversible,
        restore_pruned_skills,
    )
except ImportError:
    from .eco_audit import (
        _est_tokens,
        _extract_skill_desc,
        _git_lines,
        _measure_agents_dir,
        _measure_rules_dir,
        _measure_skills_dir,
        _norm_file_bytes,
        audit_token_footprint,
        generate_handoff_snapshot,
    )
    from .eco_benchmarks import (
        _TIER_REF_USD,
        benchmark_session_savings,
        build_session_replay,
        capture_eco_snapshot,
        compare_eco_baselines,
        estimate_finops_usd,
    )
    from .eco_pruning import (
        detect_repo_profile,
        optimize_token_footprint,
        prune_skills_reversible,
        restore_pruned_skills,
    )

__all__ = [
    "audit_token_footprint",
    "generate_handoff_snapshot",
    "estimate_finops_usd",
    "detect_repo_profile",
    "optimize_token_footprint",
    "benchmark_session_savings",
    "prune_skills_reversible",
    "restore_pruned_skills",
    "capture_eco_snapshot",
    "compare_eco_baselines",
    "build_session_replay",
]

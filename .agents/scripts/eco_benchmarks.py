#!/usr/bin/env python3
"""IT Engine Lab — Ultra-Eco FinOps Estimates, Session Benchmarks & Replay.

Pure Python 3 stdlib. Depends only on `eco_audit` and leaf `runtime_detector`
(zero circular fallback to `office_data`).
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from eco_audit import audit_token_footprint
    from runtime_detector import (
        detect_local_runtimes,
        read_antigravity_transcript_telemetry,
    )
except ImportError:
    from .eco_audit import audit_token_footprint
    from .runtime_detector import (
        detect_local_runtimes,
        read_antigravity_transcript_telemetry,
    )


# Reference per-turn USD estimates by Gemini 4 effort tier (illustrative FinOps comparison vs all-Carbon)
_TIER_REF_USD: dict[str, float] = {
    "T0": 0.0012,       # Gemini 4 Hydrogen (flash_lite)
    "T1_fast": 0.0035,  # Gemini Helium (flash)
    "T1": 0.0055,       # Gemini 4 Neon (flash)
    "T2": 0.0240,       # Gemini 4 Carbon (pro)
    "T3": 0.0360,       # Gemini 4 Carbon (+ /boost)
}


def estimate_finops_usd(project_root: Path) -> dict[str, Any]:
    """Estimate FinOps spend by Gemini 4 tier vs an all-Carbon baseline from audit.jsonl."""
    audit_path = project_root.resolve() / "harness" / "state" / "audit.jsonl"
    tier_counts: dict[str, int] = {"T0": 0, "T1_fast": 0, "T1": 0, "T2": 0, "T3": 0}
    saved_bytes = 0
    if audit_path.is_file():
        for ln in audit_path.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                ev = json.loads(ln)
            except Exception:
                continue
            saved_bytes += int(ev.get("saved_bytes") or 0)
            if ev.get("event") in ("route", "subagent", "skill", "command"):
                t = str(ev.get("tier") or "")
                if t in tier_counts:
                    tier_counts[t] += 1

    total_events = sum(tier_counts.values())
    actual_usd = sum(cnt * _TIER_REF_USD[t] for t, cnt in tier_counts.items())
    baseline_usd = total_events * _TIER_REF_USD["T2"]
    saved_tokens = saved_bytes // 4
    exec_saved_usd = (saved_tokens / 1_000_000.0) * 3.50
    routing_saved_usd = max(0.0, baseline_usd - actual_usd)
    total_saved_usd = routing_saved_usd + exec_saved_usd
    saved_pct = round((routing_saved_usd / baseline_usd) * 100.0, 1) if baseline_usd > 0 else 0.0
    try:
        real_tel = read_antigravity_transcript_telemetry()
    except Exception:
        real_tel = {"available": False}
    return {
        "events_counted": total_events,
        "tier_counts": tier_counts,
        "est_actual_usd": round(actual_usd, 4),
        "est_all_carbon_usd": round(baseline_usd, 4),
        "est_saved_usd": round(total_saved_usd, 4),
        "routing_saved_pct": saved_pct,
        "exec_test_saved_tokens": saved_tokens,
        "real_telemetry": real_tel,
    }


def benchmark_session_savings(project_root: Path, harness_root: Path | None = None) -> dict[str, Any]:
    """Measure combined static footprint, log compaction savings, FinOps USD & live cache hit %."""
    p_root = project_root.resolve()
    h_root = (harness_root or p_root).resolve()
    audit = audit_token_footprint(p_root, h_root)

    saved_bytes = 0
    raw_bytes = 0
    route_counts: dict[str, int] = {}
    audit_path = p_root / "harness" / "state" / "audit.jsonl"
    if audit_path.is_file():
        for ln in audit_path.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                ev = json.loads(ln)
            except Exception:
                continue
            saved_bytes += int(ev.get("saved_bytes") or 0)
            raw_bytes += int(ev.get("raw_bytes") or 0)
            if ev.get("event") == "route":
                t = str(ev.get("tier") or "T1")
                route_counts[t] = route_counts.get(t, 0) + 1

    cache_hit_pct = 0.0
    in_tok = cache_tok = out_tok = 0
    active_model = "Sin detectar"
    try:
        live = (detect_local_runtimes() or {}).get("antigravity_live") or {}
        if live.get("available"):
            cache_hit_pct = float(live.get("cache_hit_pct") or 0.0)
            in_tok = int(live.get("input_tokens") or 0)
            cache_tok = int(live.get("cache_read_tokens") or 0)
            out_tok = int(live.get("output_tokens") or 0)
            active_model = str(live.get("active_model_display") or active_model)
    except Exception:
        pass

    usd_saved = 0.0
    usd_pct = 0.0
    try:
        usd_est = estimate_finops_usd(p_root)
        usd_saved = float(usd_est.get("est_saved_usd") or 0.0)
        usd_pct = float(usd_est.get("routing_saved_pct") or 0.0)
    except Exception:
        pass

    return {
        "ok": True,
        "workspace": str(p_root),
        "static_tokens_per_turn": int(audit.get("total_tokens_per_turn") or 0),
        "workspace_tokens_per_turn": int(audit.get("workspace_tokens_per_turn") or 0),
        "potential_static_savings_tokens": int(audit.get("potential_savings_tokens_per_turn") or 0),
        "breakdown": audit.get("breakdown") or {},
        "log_raw_bytes": raw_bytes,
        "log_saved_bytes": saved_bytes,
        "log_est_saved_tokens": saved_bytes // 4,
        "routing_saved_usd": round(usd_saved, 4),
        "routing_saved_pct": round(usd_pct, 1),
        "route_counts": route_counts,
        "live_model": active_model,
        "cache_hit_pct": round(cache_hit_pct, 1),
        "input_tokens": in_tok,
        "cache_read_tokens": cache_tok,
        "output_tokens": out_tok,
    }


def capture_eco_snapshot(project_root: Path, harness_root: Path | None = None) -> dict[str, Any]:
    """Capture a reproducible, non-double-counted Eco snapshot matching baseline-v8.1.1 schema."""
    p_root = project_root.resolve()
    h_root = (harness_root or p_root).resolve()
    audit = audit_token_footprint(p_root, h_root)
    eb = benchmark_session_savings(p_root, h_root)
    bd = audit.get("breakdown") or {}
    sw = bd.get("static_workspace") or {}
    sp = bd.get("skill_abs_paths") or {}
    ms = bd.get("mcp_surface") or {}
    dc = bd.get("duplicate_context") or {}
    return {
        "meta": {
            "schema_version": "1.0",
            "measured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "estimator": "ceil(bytes/4)_heuristic_not_exact_tokenizer",
        },
        "static_workspace": {
            "total_bytes": int(sw.get("bytes") or audit.get("workspace_bytes") or 0),
            "total_est_tokens": int(sw.get("est_tokens") or audit.get("workspace_tokens_per_turn") or 0),
            "skills_desc_bytes": int(sw.get("skills_desc_bytes") or 0),
            "agents_md_bytes": int(sw.get("agents_md_bytes") or 0),
            "gemini_md_bytes": int(sw.get("gemini_md_bytes") or 0),
            "agents_desc_bytes": int(sw.get("agents_desc_bytes") or 0),
        },
        "skill_abs_paths_overhead": {
            "workspace_skills_path_bytes": int(sp.get("workspace_bytes") or 0),
            "workspace_skills_path_est_tokens": int(sp.get("workspace_est_tokens") or 0),
            "duplicate_plugin_path_bytes": int(sp.get("plugin_dup_bytes") or 0),
            "duplicate_plugin_path_est_tokens": int(sp.get("plugin_dup_est_tokens") or 0),
        },
        "mcp_surface": {
            "mode": str(ms.get("mode") or "unknown"),
            "tools_count": int(ms.get("tools_count") or 0),
            "handlers_internal": int(ms.get("handlers_internal") or 0),
            "schema_json_bytes": int(ms.get("schema_bytes") or 0),
            "schema_json_est_tokens": int(ms.get("schema_est_tokens") or 0),
            "names_list_bytes": int(ms.get("names_list_bytes") or 0),
            "names_list_est_tokens": int(ms.get("names_list_est_tokens") or 0),
        },
        "duplicate_and_third_party_plugins": {
            "duplicate_it_engine_lab": bool(dc.get("duplicate_it_engine_lab")),
            "duplicate_plugin_bytes": int(dc.get("plugin_bytes") or 0),
            "duplicate_plugin_est_tokens": int(dc.get("plugin_est_tokens") or 0),
            "third_party_plugins_bytes": int(dc.get("third_party_bytes") or 0),
            "third_party_plugins_est_tokens": int(dc.get("third_party_est_tokens") or 0),
        },
        "observed_cache_telemetry": {
            "cache_hit_pct": eb.get("cache_hit_pct"),
            "input_tokens": eb.get("input_tokens"),
            "cache_read_tokens": eb.get("cache_read_tokens"),
            "output_tokens": eb.get("output_tokens"),
            "log_raw_bytes": eb.get("log_raw_bytes"),
            "log_saved_bytes": eb.get("log_saved_bytes"),
            "log_est_saved_tokens": eb.get("log_est_saved_tokens"),
            "routing_saved_usd": eb.get("routing_saved_usd"),
            "routing_saved_pct": eb.get("routing_saved_pct"),
        },
    }


def compare_eco_baselines(baseline_path: Path, current_snap: dict[str, Any]) -> dict[str, Any]:
    """Compare current Eco snapshot against an immutable baseline JSON across separate categories."""
    if not baseline_path.is_file():
        return {"ok": False, "error": f"Baseline file not found: {baseline_path}"}
    base = json.loads(baseline_path.read_text(encoding="utf-8"))

    def _delta(b_val: int, c_val: int) -> dict[str, Any]:
        diff = c_val - b_val
        pct = round((diff / b_val) * 100.0, 1) if b_val > 0 else 0.0
        return {"before": b_val, "after": c_val, "delta": diff, "delta_pct": pct}

    b_sw = base.get("static_workspace") or {}
    c_sw = current_snap.get("static_workspace") or {}
    b_sp = base.get("skill_abs_paths_overhead") or {}
    c_sp = current_snap.get("skill_abs_paths_overhead") or {}
    b_mc = base.get("mcp_surface") or {}
    c_mc = current_snap.get("mcp_surface") or {}
    b_dp = base.get("duplicate_and_third_party_plugins") or {}
    c_dp = current_snap.get("duplicate_and_third_party_plugins") or {}
    b_oc = base.get("observed_cache_telemetry") or {}
    c_oc = current_snap.get("observed_cache_telemetry") or {}

    return {
        "ok": True,
        "baseline_version": (base.get("meta") or {}).get("harness_version"),
        "baseline_commit": (base.get("meta") or {}).get("commit_short"),
        "estimator": "ceil(bytes/4)_heuristic_not_exact_tokenizer",
        "categories": {
            "static_workspace_bytes": _delta(int(b_sw.get("total_bytes") or 0), int(c_sw.get("total_bytes") or 0)),
            "static_workspace_est_tokens": _delta(int(b_sw.get("total_est_tokens") or 0), int(c_sw.get("total_est_tokens") or 0)),
            "skill_abs_paths_bytes": _delta(int(b_sp.get("workspace_skills_path_bytes") or 0), int(c_sp.get("workspace_skills_path_bytes") or 0)),
            "mcp_tools_count": _delta(int(b_mc.get("tools_count") or 0), int(c_mc.get("tools_count") or 0)),
            "mcp_schema_bytes": _delta(int(b_mc.get("schema_json_bytes") or 0), int(c_mc.get("schema_json_bytes") or 0)),
            "mcp_schema_est_tokens": _delta(int(b_mc.get("schema_json_est_tokens") or 0), int(c_mc.get("schema_json_est_tokens") or 0)),
            "duplicate_plugin_bytes": _delta(int(b_dp.get("duplicate_plugin_bytes") or 0), int(c_dp.get("duplicate_plugin_bytes") or 0)),
            "log_saved_bytes": _delta(int(b_oc.get("log_saved_bytes") or 0), int(c_oc.get("log_saved_bytes") or 0)),
        },
        "observed_cache_hit_pct": {
            "before": b_oc.get("cache_hit_pct"),
            "after": c_oc.get("cache_hit_pct"),
        },
    }


def build_session_replay(project_root: Path, limit: int = 25) -> dict[str, Any]:
    """Build a concise chronological replay of recent harness events, tiers, guards, and token savings."""
    p_root = project_root.resolve()
    audit_path = p_root / "harness" / "state" / "audit.jsonl"
    events: list[dict[str, Any]] = []
    if audit_path.is_file():
        for ln in audit_path.read_text(encoding="utf-8", errors="replace").splitlines()[-max(1, limit * 2):]:
            try:
                ev = json.loads(ln)
            except Exception:
                continue
            kind = str(ev.get("event") or "event")
            summary = str(
                ev.get("summary")
                or ev.get("cmd")
                or ev.get("reason")
                or ev.get("type")
                or ""
            ).strip()[:100]
            events.append(
                {
                    "ts": str(ev.get("ts") or ""),
                    "event": kind,
                    "tier": str(ev.get("tier") or "-"),
                    "agent": str(ev.get("callee") or ev.get("type") or "orquestador"),
                    "decision": str(ev.get("decision") or ""),
                    "saved_tokens": int(ev.get("saved_bytes") or 0) // 4,
                    "summary": summary,
                }
            )
    tail = events[-max(1, limit):]
    usd = estimate_finops_usd(p_root)
    return {
        "ok": True,
        "workspace": str(p_root),
        "count": len(tail),
        "finops_usd": usd,
        "events": tail,
    }

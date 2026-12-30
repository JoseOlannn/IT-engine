#!/usr/bin/env python3
"""IT-ENGINE v9.0 (Beta) — Adaptive Model & Tool Router (Deterministic-First).

Pure Python 3.11+ stdlib. Tracks historical success/failure rates, obeys privacy
and budget caps, provides fallback chains, and labels unverified cloud routes honestly.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_TIERS: tuple[dict[str, Any], ...] = (
    {"id": "deterministic_tool", "kind": "deterministic", "cost_per_1k_usd": 0.0, "est_latency_ms": 5, "local": True, "capability": 2, "env_vars": []},
    {"id": "local_model", "kind": "local_llm", "cost_per_1k_usd": 0.0, "est_latency_ms": 600, "local": True, "capability": 3, "env_vars": []},
    {"id": "economy_model", "kind": "cloud_llm", "cost_per_1k_usd": 0.0005, "est_latency_ms": 400, "local": False, "capability": 3, "env_vars": ["GEMINI_API_KEY", "OPENAI_API_KEY"]},
    {"id": "high_capacity_model", "kind": "cloud_llm", "cost_per_1k_usd": 0.012, "est_latency_ms": 1400, "local": False, "capability": 5, "env_vars": ["ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY"]},
    {"id": "specialized_agent", "kind": "agent_cli", "cost_per_1k_usd": 0.02, "est_latency_ms": 4000, "local": False, "capability": 5, "env_vars": ["OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY"]},
)


class OutcomeTracker:
    """Persistent JSONL outcome tracker for evidence-based routing."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = Path(path) if path else None
        self._stats: dict[str, dict[str, Any]] = {}
        self._load()

    def _load(self) -> None:
        if not self.path or not self.path.is_file():
            return
        for ln in self.path.read_text(encoding="utf-8", errors="replace").splitlines():
            if not ln.strip():
                continue
            try:
                rec = json.loads(ln)
            except json.JSONDecodeError:
                continue
            k = f"{rec.get('task_kind')}:{rec.get('route_id')}"
            s = self._stats.setdefault(k, {"ok": 0, "fail": 0, "total_ms": 0.0})
            s["ok" if rec.get("ok") else "fail"] += 1
            s["total_ms"] += float(rec.get("duration_ms") or 0.0)

    def record(self, task_kind: str, route_id: str, *, ok: bool, duration_ms: float = 0.0) -> None:
        k = f"{task_kind}:{route_id}"
        s = self._stats.setdefault(k, {"ok": 0, "fail": 0, "total_ms": 0.0})
        s["ok" if ok else "fail"] += 1
        s["total_ms"] += float(duration_ms)
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8", newline="\n") as fh:
                fh.write(json.dumps({"task_kind": task_kind, "route_id": route_id, "ok": ok, "duration_ms": duration_ms}) + "\n")

    def success_rate(self, task_kind: str, route_id: str) -> float | None:
        s = self._stats.get(f"{task_kind}:{route_id}")
        if not s:
            return None
        total = s["ok"] + s["fail"]
        return (s["ok"] / total) if total > 0 else None


@dataclass
class RouteChoice:
    route_id: str
    kind: str
    cost_per_1k_usd: float
    local: bool
    verified_live: bool
    verification_status: str
    fallback_chain: list[str]
    reason: str
    candidates_considered: list[dict[str, Any]]

    def to_dict(self) -> dict[str, Any]:
        return {
            "route_id": self.route_id,
            "kind": self.kind,
            "cost_per_1k_usd": self.cost_per_1k_usd,
            "local": self.local,
            "verified_live": self.verified_live,
            "verification_status": self.verification_status,
            "fallback_chain": list(self.fallback_chain),
            "reason": self.reason,
            "candidates_considered": list(self.candidates_considered),
        }


class AdaptiveIntelligenceRouter:
    """Selects lowest-cost eligible route meeting complexity, privacy & historical reliability."""

    def __init__(self, tracker: OutcomeTracker | None = None) -> None:
        self.tracker = tracker or OutcomeTracker()

    def select(
        self,
        *,
        task_kind: str,
        complexity: int = 2,
        deterministic_capable: bool = False,
        local_only: bool = False,
        max_cost_per_1k_usd: float = 0.05,
        env: dict[str, str] | None = None,
    ) -> RouteChoice:
        eff_env = os.environ if env is None else env
        candidates: list[dict[str, Any]] = []
        eligible: list[tuple[float, dict[str, Any], bool, str]] = []

        for tier in _TIERS:
            tid = tier["id"]
            if local_only and not tier["local"]:
                candidates.append({"id": tid, "eligible": False, "skip_reason": "blocked_by_local_only"})
                continue
            if tier["cost_per_1k_usd"] > max_cost_per_1k_usd:
                candidates.append({"id": tid, "eligible": False, "skip_reason": "exceeds_cost_budget"})
                continue
            if tid == "deterministic_tool" and not deterministic_capable:
                candidates.append({"id": tid, "eligible": False, "skip_reason": "requires_reasoning"})
                continue
            if tier["capability"] < complexity and not (tid == "deterministic_tool" and deterministic_capable):
                candidates.append({"id": tid, "eligible": False, "skip_reason": "insufficient_capability"})
                continue

            sr = self.tracker.success_rate(task_kind, tid)
            has_cred = (not tier["env_vars"]) or any(bool(eff_env.get(v)) for v in tier["env_vars"])
            verif_status = "deterministic_local" if tid == "deterministic_tool" else ("credentials_present" if has_cred else "unverified_external_no_credentials")
            if sr is not None and sr < 0.5:
                candidates.append({"id": tid, "eligible": False, "skip_reason": f"low_success_rate({sr:.2f})"})
                continue

            bonus = -(sr or 0.75) * 0.01
            score = tier["cost_per_1k_usd"] + (0.0 if tid == "deterministic_tool" else 0.0002) + bonus
            candidates.append({"id": tid, "eligible": True, "score": round(score, 6), "success_rate": sr, "verification_status": verif_status})
            eligible.append((score, tier, has_cred, verif_status))

        if not eligible:
            return RouteChoice(
                route_id="local_model",
                kind="local_llm",
                cost_per_1k_usd=0.0,
                local=True,
                verified_live=False,
                verification_status="fallback_no_eligible_route",
                fallback_chain=["local_model"],
                reason="No route met all constraints; fell back to local_model (unverified).",
                candidates_considered=candidates,
            )

        eligible.sort(key=lambda item: item[0])
        _, chosen, has_cred, verif_status = eligible[0]
        chain = [item[1]["id"] for item in eligible]
        return RouteChoice(
            route_id=chosen["id"],
            kind=chosen["kind"],
            cost_per_1k_usd=chosen["cost_per_1k_usd"],
            local=chosen["local"],
            verified_live=(chosen["id"] == "deterministic_tool" or has_cred),
            verification_status=verif_status,
            fallback_chain=chain,
            reason=f"Selected lowest-cost eligible route '{chosen['id']}' for task_kind={task_kind}, complexity={complexity}.",
            candidates_considered=candidates,
        )

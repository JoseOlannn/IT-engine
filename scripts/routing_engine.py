#!/usr/bin/env python3
"""IT Engine Lab — Unified Adaptive Routing & Live Plugin-Data Resolver (Python 3 stdlib).

Single source of truth imported by agy_hooks_src.py (agy_hooks.py), harness_cli.py,
office_data.py, and render_office_snapshot.py so model-tier precedence and
Antigravity plugin_data / plugin-data workspace resolution never drift.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any


TIER_TABLE: list[dict[str, str]] = [
    {
        "tier": "T0",
        "gemini4": "Gemini 4 Hydrogen",
        "effort": "low",
        "effort_es": "Bajo",
        "agy_slot": "flash_lite",
        "gemini_cli": "gemini-2.5-flash-lite",
        "vscode": "Gemini 4 Hydrogen / Copilot Mini",
        "claude_cli": "haiku",
        "codex_cli": "gpt-5-mini",
        "workload": "Docs desde evidencia, runbooks, releases, boilerplate, /retro",
    },
    {
        "tier": "T1_fast",
        "gemini4": "Gemini 4 Argon",
        "effort": "low_medium",
        "effort_es": "Bajo-Medio",
        "agy_slot": "flash",
        "gemini_cli": "gemini-2.5-flash",
        "vscode": "Gemini 4 Argon",
        "claude_cli": "sonnet",
        "codex_cli": "gpt-5-codex-mini",
        "workload": "Investigación rápida, lookup, credenciales read-only, Cloud FinOps, SQL S",
    },
    {
        "tier": "T1",
        "gemini4": "Gemini 4 Neon",
        "effort": "medium",
        "effort_es": "Medio",
        "agy_slot": "flash",
        "gemini_cli": "gemini-2.5-flash",
        "vscode": "Gemini 4 Neon",
        "claude_cli": "sonnet",
        "codex_cli": "gpt-5-codex",
        "workload": "Implementación S/M, refactorer, tests, mobile, observabilidad, a11y, UX",
    },
    {
        "tier": "T2",
        "gemini4": "Gemini 4 Carbon",
        "effort": "high",
        "effort_es": "Alto",
        "agy_slot": "pro",
        "gemini_cli": "gemini-2.5-pro",
        "vscode": "Gemini 4 Carbon",
        "claude_cli": "opus",
        "codex_cli": "gpt-5",
        "workload": "Orquestador, Fases 1-3, architect, seguridad API, debugger, critic, prod/IAM",
    },
    {
        "tier": "T3",
        "gemini4": "Gemini 4 Carbon (+ /boost)",
        "effort": "very_high",
        "effort_es": "Muy Alto",
        "agy_slot": "pro",
        "gemini_cli": "gemini-2.5-pro",
        "vscode": "Gemini 4 Carbon",
        "claude_cli": "fable",
        "codex_cli": "gpt-5",
        "workload": "Críticos prod/IAM/SEV1, migraciones complejas o escalado profundo (/boost)",
    },
]

TIER_BY_KEY: dict[str, dict[str, str]] = {row["tier"]: row for row in TIER_TABLE}
TIER_RANK: dict[str, int] = {"T0": 0, "T1_fast": 1, "T1": 2, "T2": 3, "T3": 4}

CRITICAL_TOUCHES: list[str] = [
    "prod",
    "production",
    "iam",
    "secret",
    "credential",
    "delete",
    "drop",
    "truncate",
    "destroy",
    "network",
    "firewall",
    "dns",
    "payment",
    "billing",
    "pii",
]

ARGON_AGENTS = {
    "researcher", "credential-checker", "role-data-analyst", "role-sysadmin", "role-cloud-finops",
    "role-sales-revops", "role-finance-bizops",
}
HYDROGEN_AGENTS = {"doc-writer", "retro", "release-manager", "role-copywriter-brand", "role-customer-success"}
CARBON_AGENTS = {
    "orquestador", "planner", "architect", "critic", "security-reviewer", "evaluator", "debugger",
    "gtm-strategist", "role-solutions-architect", "role-project-manager", "role-software-engineer",
    "role-devsecops", "role-sre", "role-ai-engineer", "role-product-owner",
    "role-incident-commander", "role-api-security", "role-legal-compliance",
}

CRITICAL_ESCALATE_RE = re.compile(
    r"(/boost|\bsev1\b|\bincidente\b|\brollback\b|\bdrop\s+table\b|\bdelete\s+all\b|\bdestroy\b|"
    r"\bcriticality[=:\s]+critical\b|\bproducci[oó]n\b.*\b(iam|secret|bd|migraci[oó]n)\b|"
    r"\b(prod|production)\b.*\b(iam|secret|destroy|drop|delete)\b)",
    re.IGNORECASE,
)
SECURITY_ARCH_RE = re.compile(
    r"\b(arquitectura|architecture|dise[nñ]a|disena|design|microservicios|microservices|causa\s+ra[ií]z|"
    r"root\s+cause|seguridad|security|owasp|bola|idor|auditor[ií]a|auditoria|audita|(?<!token-)audit|amenaza|"
    r"threat|migraci[oó]n|migration|refactor\s+(grande|completo|profundo)|escalabilidad|adr|"
    r"gdpr|ccpa|compliance|soc2|iso.?27001|legal|gtm|go-to-market)\b|/plan\b",
    re.IGNORECASE,
)
PHASE_LOW_OVERRIDE_RE = re.compile(r"\b(typo|errata|traduce|translate)\b", re.IGNORECASE)
MECHANICAL_DOCS_RE = re.compile(
    r"\b(typo|errata|orthograph|traduce|traducci[oó]n|translate|resume|resumen|summarize|explica|"
    r"docstring|comentario|comment|formato|format|renombra|rename|changelog|docs|readme|documenta|"
    r"runbook|manual|copywriting|copy|faq|release\s+notes|onboarding\s+email)\b|/retro\b",
    re.IGNORECASE,
)
FAST_LOOKUP_RE = re.compile(
    r"\b(research|busca|lookup|inspecciona|inspect|lista\b|consulta\b|query\b|\bsql\b|finops|costos?|"
    r"costo|credenciales|credential|verifica\s+r[aá]pido|checa\b|estado\b|status\b|triage|"
    r"pricing|ltv|cac|unit\s+economics|roi|crm|presupuesto|qu[eé]\s+se\s+puede\s+mejorar|"
    r"revisa\s+r[aá]pido|token.?audit|drift)\b",
    re.IGNORECASE,
)
IMPL_RE = re.compile(
    r"\b(implementa|crea|endpoint|api\b|componente|ui\b|ux\b|test|prueba|playwright|fix\b|corrige|bug\b|"
    r"arregla|cambia|agrega|agregale|agr[eé]gale|pon\b|quita|mueve|ajusta|mejora|estilo|css\b|html\b|"
    r"vista|pantalla|oficina|animaci[oó]n|animacion|bot[oó]n|boton|"
    r"refactor|modulariza|script|cli\b|pipeline|docker|terraform|"
    r"marketing|campa[nñ]a|seo|landing|funnel|embudo|utm)\b",
    re.IGNORECASE,
)
_ACK_WORD = r"(?:ok|vale|si|s[ií]|dale|hazlo|adelante|continua|contin[uú]a|perfecto|listo|gracias|entendido|va|claro)"
QUICK_ACK_RE = re.compile(
    rf"^\s*{_ACK_WORD}(?:[\s,!.]+\s*{_ACK_WORD})*[!.\s?]*$",
    re.IGNORECASE,
)


def effort_for_tier(tier: str) -> tuple[str, str]:
    row = TIER_BY_KEY.get((tier or "T1").strip(), TIER_BY_KEY["T1"])
    return row["effort"], row["effort_es"]


def classify_task_effort(
    text: str,
    role_id: str = "",
    phase: int = 0,
) -> tuple[str, str, str, str, str]:
    """Classify task knowledge/effort adaptively across T0 (Bajo) .. T3 (Muy Alto).

    Strict precedence: T3 > T2 (security/arch) > Phase 1-3 > T0 (mechanical) > T1_fast > T1.
    Returns (tier, slot, model_name, effort_en, effort_es).
    """
    low = (text or "").lower()
    rid = (role_id or "").strip().lower()

    if rid == "role-incident-commander" or CRITICAL_ESCALATE_RE.search(low):
        return "T3", "pro", "Gemini 4 Carbon (+ /boost)", "very_high", "Muy Alto"
    if SECURITY_ARCH_RE.search(low):
        return "T2", "pro", "Gemini 4 Carbon", "high", "Alto"
    if phase in (1, 2, 3) and not PHASE_LOW_OVERRIDE_RE.search(low) and not QUICK_ACK_RE.search(low):
        return "T2", "pro", "Gemini 4 Carbon", "high", "Alto"
    if QUICK_ACK_RE.search(low) or MECHANICAL_DOCS_RE.search(low):
        return "T0", "flash_lite", "Gemini 4 Hydrogen", "low", "Bajo"
    if FAST_LOOKUP_RE.search(low):
        return "T1_fast", "flash", "Gemini 4 Argon", "low_medium", "Bajo-Medio"
    if IMPL_RE.search(low):
        return "T1", "flash", "Gemini 4 Neon", "medium", "Medio"
    if rid in HYDROGEN_AGENTS:
        return "T0", "flash_lite", "Gemini 4 Hydrogen", "low", "Bajo"
    if rid in ARGON_AGENTS:
        return "T1_fast", "flash", "Gemini 4 Argon", "low_medium", "Bajo-Medio"
    if rid in CARBON_AGENTS and rid != "orquestador":
        return "T2", "pro", "Gemini 4 Carbon", "high", "Alto"
    if rid and rid != "orquestador":
        return "T1", "flash", "Gemini 4 Neon", "medium", "Medio"
    return "T1", "flash", "Gemini 4 Neon", "medium", "Medio"


def classify_work(
    desc: str,
    work_type: str | None = None,
    size: str = "M",
    phase: int = 0,
    criticality: str = "medium",
) -> tuple[str, str, str]:
    """Deterministic tier resolver used by `harness_cli.py route`, sharing regex precedence."""
    low = (desc or "").lower()
    inferred_type = (work_type or "").strip().lower()
    if not inferred_type:
        if re.search(r"\b(security|seguridad|iam|audit|auditoria|auditor[ií]a|audita|threat|amenaza|secret|secrets|cve|owasp|bola|idor)\b", low):
            inferred_type = "security-review"
        elif SECURITY_ARCH_RE.search(low) or re.search(r"\bcost\b", low):
            inferred_type = "architecture"
        elif QUICK_ACK_RE.search(low) or MECHANICAL_DOCS_RE.search(low):
            inferred_type = "docs"
        elif FAST_LOOKUP_RE.search(low):
            inferred_type = "research"
        else:
            inferred_type = "implementation"

    hits = [kw for kw in CRITICAL_TOUCHES if re.search(rf"\b{re.escape(kw)}\b", low)]
    if criticality == "critical" or CRITICAL_ESCALATE_RE.search(low):
        return "T3", "critical-very-high", f"criticality={criticality}, touches={hits or 'none'}"
    if hits:
        return "T2", "critical-work", f"criticality={criticality}, touches={hits}"
    if inferred_type in ("security-review", "threat-model", "compliance"):
        return "T2", "security-review", f"type={inferred_type}"
    if inferred_type in ("architecture", "root-cause", "migration-design", "cost-model", "incident", "deployment-design"):
        return "T2", "design-and-diagnosis", f"type={inferred_type}"
    if phase in (1, 2, 3) and not PHASE_LOW_OVERRIDE_RE.search(low):
        return "T2", "framing-planning", f"phase={phase} (framing/validation/planning)"
    if inferred_type in ("docs", "runbook", "formatting", "classification", "summarization", "boilerplate", "changelog", "triage"):
        return "T0", "mechanical", f"type={inferred_type}"
    if size.upper() == "L" and inferred_type in ("implementation", "refactor", "migration"):
        return "T2", "large-engineering", f"type={inferred_type}, size=L"
    if inferred_type in ("research", "lookup", "credential-check", "quick-script", "query") and size.upper() in ("S", "M"):
        return "T1_fast", "fast-inspection", f"type={inferred_type}, size={size.upper()}"
    if inferred_type in ("implementation", "test", "iac-module", "pipeline", "script", "refactor", "config", "query", "dashboard", "rollout-config") and size.upper() in ("S", "M"):
        return "T1", "standard-engineering", f"type={inferred_type}, size={size.upper()}"
    return "T1", "default", f"type={inferred_type}, size={size.upper()}"


def _dedup_paths(paths: list[Path]) -> list[Path]:
    out: list[Path] = []
    seen: set[str] = set()
    for p in paths:
        key = str(p)
        if key not in seen:
            seen.add(key)
            out.append(p)
    return out


def plugin_data_write_dirs() -> list[Path]:
    """Return plugin-data dirs for active-workspace pointers without leaking during temp tests.

    Antigravity's MCP runtime provides `${PLUGIN_DATA}` under `~/.gemini/antigravity/plugin_data/it-engine-lab`
    (underscore), while legacy workspace hooks defaulted to `plugin-data` (hyphen).
    When `PLUGIN_DATA` points to a temp test dir outside `~/.gemini/antigravity`, only that isolated dir is returned.
    """
    agy_root = (Path.home() / ".gemini" / "antigravity").resolve()
    primary = agy_root / "plugin_data" / "it-engine-lab"
    legacy = agy_root / "plugin-data" / "it-engine-lab"
    env_val = os.environ.get("PLUGIN_DATA", "").strip()
    if env_val:
        env_p = Path(env_val)
        try:
            env_res = env_p.resolve()
            is_real_agy = env_res == agy_root or agy_root in env_res.parents
        except Exception:
            is_real_agy = False
        if is_real_agy:
            return _dedup_paths([env_p, primary, legacy])
        return [env_p]
    return [primary, legacy]


def plugin_data_read_dirs() -> list[Path]:
    return plugin_data_write_dirs()


def read_newest_active_workspace() -> Path | None:
    """Pick the most recently updated existing workspace across plugin_data & plugin-data pointers."""
    best_key: tuple[str, float] | None = None
    best_path: Path | None = None
    for base_dir in plugin_data_read_dirs():
        ptr_file = base_dir / "active-workspace.json"
        if not ptr_file.is_file():
            continue
        try:
            data: Any = json.loads(ptr_file.read_text(encoding="utf-8", errors="replace"))
            ws_str = str((data or {}).get("workspace") or "").strip()
            if not ws_str:
                continue
            cand = Path(ws_str).resolve()
            if not cand.is_dir():
                continue
            updated_at = str(data.get("updated_at") or "")
            mtime = ptr_file.stat().st_mtime
            key = (updated_at, mtime)
            if best_key is None or key > best_key:
                best_key = key
                best_path = cand
        except Exception:
            continue
    return best_path

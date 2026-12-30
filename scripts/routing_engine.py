#!/usr/bin/env python3
"""IT Engine Lab — Unified Adaptive Routing & Live Plugin-Data Resolver (Python 3 stdlib).

Single source of truth imported by agy_hooks_src.py (agy_hooks.py), harness_cli.py,
office_data.py, and render_office_snapshot.py so model-tier precedence and
Antigravity plugin_data / plugin-data workspace resolution never drift.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime, timezone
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
        "gemini4": "Gemini Helium",
        "effort": "low_medium",
        "effort_es": "Bajo-Medio",
        "agy_slot": "flash",
        "gemini_cli": "gemini-2.5-flash",
        "vscode": "Gemini Helium",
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

HELIUM_AGENTS = {
    "researcher", "credential-checker", "role-data-analyst", "role-sysadmin", "role-cloud-finops",
    "role-sales-revops", "role-finance-bizops", "role-presales-solutions",
}
ARGON_AGENTS = HELIUM_AGENTS  # legacy alias
HYDROGEN_AGENTS = {"doc-writer", "retro", "release-manager", "role-copywriter-brand", "role-customer-success"}
CARBON_AGENTS = {
    "orquestador", "planner", "architect", "critic", "security-reviewer", "evaluator", "debugger",
    "gtm-strategist", "role-solutions-architect", "role-project-manager", "role-software-engineer",
    "role-devsecops", "role-sre", "role-ai-engineer", "role-product-owner",
    "role-incident-commander", "role-api-security", "role-legal-compliance",
    "role-cto-advisor", "role-pentester-redteam",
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


NEGATED_ACTION_RE = re.compile(
    r"(\bno\s+(?:despliegues?|ejecutes?|toques?|modifiques?|borres?|elimines?|apliques?|destruyas?)\b|"
    r"\b(?:do\s+not|don'?t)\s+(?:deploy|run|touch|delete|drop|modify|destroy|apply)\b|"
    r"\bsin\s+(?:tocar|modificar|desplegar|ejecutar|borrar)\b|"
    r"\bsolo\s+(?:explica|documenta|resume|describe|traduce)\b|"
    r"\bjust\s+(?:explain|document|summarize|describe)\b|"
    r"\b(?:explica|documenta)\s+(?:qu[eé]\s+hace|c[oó]mo\s+funciona)\b)",
    re.IGNORECASE,
)


def classify_task_effort(
    text: str,
    role_id: str = "",
    phase: int = 0,
) -> tuple[str, str, str, str, str]:
    """Classify task knowledge/effort adaptively across T0 (Bajo) .. T3 (Muy Alto).

    Strict precedence: T3 (unless negated non-boost/sev1) > T2 (security/arch) > Phase 1-3 > T0 > T1_fast > T1.
    Returns (tier, slot, model_name, effort_en, effort_es).
    """
    low = (text or "").lower()
    rid = (role_id or "").strip().lower()
    negated = bool(NEGATED_ACTION_RE.search(low)) and "/boost" not in low and not re.search(r"\bsev1\b", low)

    if rid == "role-incident-commander" or (not negated and CRITICAL_ESCALATE_RE.search(low)):
        return "T3", "pro", "Gemini 4 Carbon (+ /boost)", "very_high", "Muy Alto"
    if negated and re.search(r"\b(solo\s+(?:explica|documenta|resume|traduce)|just\s+(?:explain|document|summarize|describe)|(?:explica|documenta)\s+(?:qu[eé]\s+hace|c[oó]mo\s+funciona))\b", low):
        return "T0", "flash_lite", "Gemini 4 Hydrogen", "low", "Bajo"
    if SECURITY_ARCH_RE.search(low):
        return "T2", "pro", "Gemini 4 Carbon", "high", "Alto"
    if phase in (1, 2, 3) and not PHASE_LOW_OVERRIDE_RE.search(low) and not QUICK_ACK_RE.search(low):
        return "T2", "pro", "Gemini 4 Carbon", "high", "Alto"
    if QUICK_ACK_RE.search(low) or MECHANICAL_DOCS_RE.search(low):
        return "T0", "flash_lite", "Gemini 4 Hydrogen", "low", "Bajo"
    if FAST_LOOKUP_RE.search(low):
        return "T1_fast", "flash", "Gemini Helium", "low_medium", "Bajo-Medio"
    if IMPL_RE.search(low):
        return "T1", "flash", "Gemini 4 Neon", "medium", "Medio"
    if rid in HYDROGEN_AGENTS:
        return "T0", "flash_lite", "Gemini 4 Hydrogen", "low", "Bajo"
    if rid in HELIUM_AGENTS:
        return "T1_fast", "flash", "Gemini Helium", "low_medium", "Bajo-Medio"
    if rid in CARBON_AGENTS and rid != "orquestador":
        return "T2", "pro", "Gemini 4 Carbon", "high", "Alto"
    if rid and rid != "orquestador":
        return "T1", "flash", "Gemini 4 Neon", "medium", "Medio"
    return "T1", "flash", "Gemini 4 Neon", "medium", "Medio"


def explain_route(text: str, role_id: str = "", phase: int = 0) -> dict[str, Any]:
    """Router 2.0 explainable classification (0 LLM calls) with intents, negations & risk rationale."""
    low = (text or "").lower()
    tier, slot, model, effort_key, effort_es = classify_task_effort(text, role_id, phase)
    intents: list[str] = []
    if CRITICAL_ESCALATE_RE.search(low):
        intents.append("critical")
    if SECURITY_ARCH_RE.search(low):
        intents.append("security_arch")
    if QUICK_ACK_RE.search(low) or MECHANICAL_DOCS_RE.search(low):
        intents.append("docs_mechanical")
    if FAST_LOOKUP_RE.search(low):
        intents.append("fast_lookup")
    if IMPL_RE.search(low):
        intents.append("implementation")
    if not intents:
        intents.append("general")

    neg_m = NEGATED_ACTION_RE.search(low)
    negated = bool(neg_m) and "/boost" not in low and not re.search(r"\bsev1\b", low)
    risk_map = {"T0": "low", "T1_fast": "low_medium", "T1": "medium", "T2": "high", "T3": "critical"}
    reasons: list[str] = []
    if tier == "T3":
        reasons.append("Detectado impacto crítico (prod/IAM/SEV1/destrucción o /boost); requiere compuerta humana (Art. III).")
    elif negated:
        reasons.append(f"Negación o contexto explicativo detectado ('{neg_m.group(0)}'); se suprime escalado T3 falso.")
    if "security_arch" in intents and tier == "T2":
        reasons.append("Intención de arquitectura, seguridad o diagnóstico profundo; prioridad alta sobre tareas mecánicas.")
    if len(intents) > 1:
        reasons.append(f"Solicitud mixta ({', '.join(intents)}); prevalece la intención de mayor riesgo.")
    if phase in (1, 2, 3) and tier == "T2":
        reasons.append(f"Fase SDD {phase}/7 requiere razonamiento alto.")
    if not reasons:
        reasons.append(f"Clasificado determinísticamente en {tier} ({effort_es}) por contenido y rol.")

    return {
        "tier": tier,
        "slot": slot,
        "model": model,
        "effort": effort_key,
        "effort_es": effort_es,
        "risk_level": risk_map.get(tier, "medium"),
        "intents": intents,
        "negated_risks": negated,
        "negation_match": neg_m.group(0) if neg_m else "",
        "requires_approval": tier == "T3",
        "recommended_agent": (role_id or "orquestador").strip().lower(),
        "reasons": reasons,
    }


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


def read_disk_harness_version(harness_root: Path) -> str:
    """Read current HARNESS_VERSION directly from disk so long-lived servers detect upgrades."""
    candidates = (
        harness_root / "scripts" / "harness_meta.py",
        harness_root / ".agents" / "scripts" / "harness_meta.py",
        Path(__file__).resolve().parent / "harness_meta.py",
    )
    for meta_file in candidates:
        if meta_file.is_file():
            try:
                txt = meta_file.read_text(encoding="utf-8", errors="replace")
                m = re.search(r'HARNESS_VERSION\s*=\s*["\']([^"\']+)["\']', txt)
                if m:
                    return m.group(1).strip()
            except Exception:
                continue
    return "7.1.0"


def _write_json_atomic(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.parent / f".{path.name}.tmp.{os.getpid()}"
    try:
        tmp.write_text(json.dumps(payload, ensure_ascii=True), encoding="utf-8", newline="\n")
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass


def read_pinned_office_workspace() -> Path | None:
    """Return explicitly pinned workspace for the Virtual Office, or None in Auto mode."""
    best_key: tuple[str, float] | None = None
    best_ws = ""
    for base_dir in plugin_data_read_dirs():
        pin_file = base_dir / "office-pinned-workspace.json"
        if not pin_file.is_file():
            continue
        try:
            data: Any = json.loads(pin_file.read_text(encoding="utf-8", errors="replace"))
            updated_at = str((data or {}).get("updated_at") or "")
            key = (updated_at, pin_file.stat().st_mtime)
            if best_key is None or key > best_key:
                best_key = key
                best_ws = str((data or {}).get("workspace") or "").strip()
        except Exception:
            continue
    if not best_ws:
        return None
    try:
        cand = Path(best_ws).resolve()
        return cand if cand.is_dir() else None
    except Exception:
        return None


def set_pinned_office_workspace(workspace_path: str | None) -> dict[str, Any]:
    """Pin Virtual Office to a specific workspace directory, or clear (empty/None) for Auto live follow."""
    raw = str(workspace_path or "").strip()
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if not raw:
        payload = {"workspace": "", "mode": "auto", "updated_at": now_iso}
        for base_dir in plugin_data_write_dirs():
            _write_json_atomic(base_dir / "office-pinned-workspace.json", payload)
        return {"ok": True, "mode": "auto", "workspace": ""}
    try:
        cand = Path(raw).resolve()
    except Exception as exc:
        return {"ok": False, "error": f"Invalid workspace path: {exc}"}
    if not cand.is_dir():
        return {"ok": False, "error": f"Workspace directory not found: {raw}"}
    payload = {"workspace": str(cand), "mode": "pinned", "updated_at": now_iso}
    for base_dir in plugin_data_write_dirs():
        _write_json_atomic(base_dir / "office-pinned-workspace.json", payload)
    return {"ok": True, "mode": "pinned", "workspace": str(cand)}


def read_recent_workspaces(limit: int = 10) -> list[dict[str, str]]:
    """Return deduplicated recent Antigravity workspaces newest-first across plugin_data dirs."""
    by_norm: dict[str, dict[str, str]] = {}

    def _consider(ws_str: str, upd: str) -> None:
        if not ws_str:
            return
        try:
            cand = Path(ws_str).resolve()
            if not cand.is_dir():
                return
        except Exception:
            return
        norm = os.path.normcase(str(cand))
        prev = by_norm.get(norm)
        if prev is None or upd > prev.get("updated_at", ""):
            by_norm[norm] = {
                "workspace": str(cand),
                "name": cand.name or str(cand),
                "updated_at": upd,
            }

    for base_dir in plugin_data_read_dirs():
        rec_file = base_dir / "recent-workspaces.json"
        if rec_file.is_file():
            try:
                rows = json.loads(rec_file.read_text(encoding="utf-8", errors="replace"))
                if isinstance(rows, list):
                    for item in rows:
                        if isinstance(item, dict):
                            _consider(str(item.get("workspace") or "").strip(), str(item.get("updated_at") or ""))
            except Exception:
                pass
        ptr_file = base_dir / "active-workspace.json"
        if ptr_file.is_file():
            try:
                ptr = json.loads(ptr_file.read_text(encoding="utf-8", errors="replace"))
                if isinstance(ptr, dict):
                    _consider(str(ptr.get("workspace") or "").strip(), str(ptr.get("updated_at") or ""))
            except Exception:
                pass
        state_root = base_dir / "state"
        if state_root.is_dir():
            unmatched_hashes: dict[str, str] = {}
            for sd in state_root.iterdir():
                if not sd.is_dir():
                    continue
                ws_meta = sd / "workspace.json"
                if ws_meta.is_file():
                    try:
                        wm = json.loads(ws_meta.read_text(encoding="utf-8", errors="replace"))
                        if isinstance(wm, dict):
                            _consider(str(wm.get("workspace") or "").strip(), str(wm.get("updated_at") or ""))
                            continue
                    except Exception:
                        pass
                if "_" in sd.name:
                    h8 = sd.name.rsplit("_", 1)[-1].lower()
                    if len(h8) == 8 and all(c in "0123456789abcdef" for c in h8):
                        mt = 0.0
                        for fn in ("live-activity.json", "audit.jsonl"):
                            fp = sd / fn
                            if fp.is_file():
                                mt = max(mt, fp.stat().st_mtime)
                        upd_iso = datetime.fromtimestamp(mt, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if mt > 0 else ""
                        if h8 not in unmatched_hashes or upd_iso > unmatched_hashes[h8]:
                            unmatched_hashes[h8] = upd_iso
            if unmatched_hashes:
                try:
                    agy_root = (Path.home() / ".gemini" / "antigravity").resolve()
                    bd_res = base_dir.resolve()
                    is_real_agy = bd_res == agy_root or agy_root in bd_res.parents
                except Exception:
                    is_real_agy = False
                if is_real_agy:
                    for sub in ("Documents", "Projects", "projects", "Repos", "repos", "dev", "workspace", "workspaces", "code", "src", "Desktop"):
                        parent = Path.home() / sub
                        if not parent.is_dir():
                            continue
                        try:
                            for cand in parent.iterdir():
                                if not cand.is_dir() or cand.name.startswith("."):
                                    continue
                                cand_res = cand.resolve()
                                dg = hashlib.sha256(str(cand_res).encode("utf-8", errors="replace")).hexdigest()[:8].lower()
                                if dg in unmatched_hashes:
                                    _consider(str(cand_res), unmatched_hashes.pop(dg))
                                    if not unmatched_hashes:
                                        break
                        except Exception:
                            continue
                        if not unmatched_hashes:
                            break
    items = sorted(by_norm.values(), key=lambda x: x.get("updated_at", ""), reverse=True)
    return items[: max(1, limit)]


def register_active_workspace(workspace_path: Path, set_active: bool = True) -> None:
    """Register workspace in recent-workspaces.json and optionally set active-workspace.json (clearing stale pin)."""
    try:
        ws = Path(workspace_path).resolve()
        if not ws.is_dir():
            return
    except Exception:
        return
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    ws_str = str(ws)
    entry = {"workspace": ws_str, "name": ws.name or ws_str, "updated_at": now_iso}
    ptr_payload = {"workspace": ws_str, "updated_at": now_iso, "session": "cli-serve"}
    norm_cur = os.path.normcase(ws_str)

    for base_dir in plugin_data_write_dirs():
        if set_active:
            _write_json_atomic(base_dir / "active-workspace.json", ptr_payload)
        rec_file = base_dir / "recent-workspaces.json"
        existing_rows: list[dict[str, str]] = []
        if rec_file.is_file():
            try:
                loaded = json.loads(rec_file.read_text(encoding="utf-8", errors="replace"))
                if isinstance(loaded, list):
                    for row in loaded:
                        if isinstance(row, dict) and row.get("workspace"):
                            if os.path.normcase(str(row["workspace"])) != norm_cur:
                                existing_rows.append(
                                    {
                                        "workspace": str(row["workspace"]),
                                        "name": str(row.get("name") or Path(str(row["workspace"])).name),
                                        "updated_at": str(row.get("updated_at") or ""),
                                    }
                                )
            except Exception:
                existing_rows = []
        _write_json_atomic(rec_file, [entry, *existing_rows[:9]])

    st_dir = ws / "harness" / "state"
    if st_dir.is_dir():
        _write_json_atomic(st_dir / "workspace.json", entry)
    if set_active:
        set_pinned_office_workspace(None)


def get_effective_tier_table(project_root: Path | None = None) -> list[dict[str, str]]:
    """Return a copy of TIER_TABLE overlaid with optional .harness-models.json overrides."""
    table = [dict(row) for row in TIER_TABLE]
    if project_root is None:
        return table
    try:
        from runtime_detector import load_model_overrides  # noqa: E402

        overrides = load_model_overrides(project_root)
    except Exception:
        overrides = {}
    if not overrides:
        return table
    for row in table:
        ov = overrides.get(row["tier"])
        if not ov:
            continue
        for k, v in ov.items():
            if k in row and v:
                row[k] = v
                row["overridden"] = "1"
    return table

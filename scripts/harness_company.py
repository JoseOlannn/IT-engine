#!/usr/bin/env python3
"""IT Engine Lab v7.0.0 — IT Company OS (Brand Context Onboarding & Multi-Dept Squads).

Pure Python 3 stdlib module powering:
  - `it-engine company show|init` (reads/writes harness/company/BRAND-CONTEXT.md)
  - `it-engine squad list|run` (4 end-to-end IT company squads with structured deliverables)
  - Virtual Office CEO Command Center (`company` state + `POST /api/squad` + `office_run_squad`)
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


COMPANY_SQUADS: dict[str, dict[str, Any]] = {
    "proposal": {
        "id": "proposal",
        "title": "Propuesta B2B",
        "prefix": "PROPOSAL",
        "summary": "Propuesta comercial completa: alcance, arquitectura, costos/margen, pricing y riesgos legales.",
        "roles": [
            "business-analyst",
            "architect",
            "role-finance-bizops",
            "role-sales-revops",
            "role-legal-compliance",
        ],
        "sections": [
            "Resumen Ejecutivo y Problema del Cliente",
            "Alcance MVP, Entregables y Exclusiones (Non-goals)",
            "Arquitectura Propuesta y Stack Aprobado",
            "Estimacion de Esfuerzo, Costos Cloud/IA y Margen",
            "Estructura de Precios, Hitos y Condiciones",
            "Riesgos Legales / Privacidad (requiere revision legal humana)",
        ],
    },
    "launch": {
        "id": "launch",
        "title": "Lanzamiento SaaS",
        "prefix": "LAUNCH",
        "summary": "Go-To-Market + QA + Seguridad + Deploy + SEO/Copy listos para salir a produccion.",
        "roles": [
            "role-product-owner",
            "role-ux-ui",
            "role-qa-automation",
            "role-api-security",
            "role-devops",
            "role-marketing-pm",
            "role-growth-seo",
            "role-copywriter-brand",
        ],
        "sections": [
            "Criterios de Aceptacion y Checklist Go/No-Go",
            "Validacion UX / Accesibilidad Responsive",
            "Evidencia QA E2E y Pruebas Negativas OWASP",
            "Plan de Deploy, Rollback y Monitoreo",
            "Calendario GTM, UTM y SEO Tecnico",
            "Copy de Landing, Email Onboarding y Release Notes",
        ],
    },
    "incident": {
        "id": "incident",
        "title": "Respuesta Incidente",
        "prefix": "INCIDENT",
        "summary": "Contencion SEV1-SEV3, diagnostico raiz, telemetria, comunicado a clientes y postmortem.",
        "roles": [
            "role-incident-commander",
            "role-sre",
            "debugger",
            "role-observability",
            "role-customer-success",
            "retro",
        ],
        "sections": [
            "Severidad, Impacto y Contencion Inmediata (dry-run/prod gate)",
            "Linea de Tiempo Verificada (UTC)",
            "Causa Raiz y Evidencia (logs/trazas/path:line)",
            "Comunicado Claro para Clientes y SLA",
            "Regresiones / Guardrails Preventivos y Lecciones",
        ],
    },
    "audit-client": {
        "id": "audit-client",
        "title": "Auditoria Cliente",
        "prefix": "CLIENT-AUDIT",
        "summary": "Auditoria tecnica y FinOps de un repositorio cliente con plan de remediacion priorizado.",
        "roles": [
            "architect",
            "security-reviewer",
            "role-dba",
            "performance-profiler",
            "role-cloud-finops",
        ],
        "sections": [
            "Mapa de Arquitectura y Deuda Tecnica",
            "Hallazgos de Seguridad / Secretos / OWASP",
            "Consultas, Indices y Riesgos de Base de Datos",
            "Cuellos de Botella de Rendimiento y Benchmarks",
            "Oportunidades Cloud & AI FinOps (ahorro estimado)",
            "Roadmap Priorizado (Quick Wins -> Estructural)",
        ],
    },
}


def _slugify(raw: str) -> str:
    clean = re.sub(r"[^a-z0-9-]+", "-", (raw or "demo").strip().lower()).strip("-")
    return clean[:48] or "demo"


def _brand_path(project_root: Path) -> Path:
    return project_root.resolve() / "harness" / "company" / "BRAND-CONTEXT.md"


def _extract_field(text: str, label_prefix: str) -> str:
    pattern = re.compile(rf"^\s*-\s*\*\*{re.escape(label_prefix)}:\*\*\s*(.+)$", re.MULTILINE)
    m = pattern.search(text)
    if not m:
        return ""
    val = m.group(1).strip().strip("`")
    if val.startswith("<") and val.endswith(">"):
        return ""
    return val


def read_company_context(project_root: Path) -> dict[str, Any]:
    """Read harness/company/BRAND-CONTEXT.md safely (zero secrets)."""
    bp = _brand_path(project_root)
    if not bp.is_file():
        return {
            "exists": False,
            "configured": False,
            "name": "",
            "value_prop": "",
            "tone": "",
            "icp": "",
            "pricing": "",
            "jurisdiction": "",
            "stack": "",
            "path": str(bp),
        }
    text = bp.read_text(encoding="utf-8", errors="replace")
    name = _extract_field(text, "Nombre comercial")
    configured = bool(name and "<Tu Empresa>" not in name)
    return {
        "exists": True,
        "configured": configured,
        "name": name,
        "value_prop": _extract_field(text, "Propuesta de valor (1 frase)"),
        "tone": _extract_field(text, "Tono de voz"),
        "icp": _extract_field(text, "Cliente ideal (B2B / B2C)"),
        "pricing": _extract_field(text, "Planes / Tiers objetivo"),
        "jurisdiction": _extract_field(text, "Jurisdicción y privacidad"),
        "stack": _extract_field(text, "Stack aprobado"),
        "path": str(bp),
    }


def write_company_context(
    project_root: Path,
    *,
    name: str,
    value_prop: str = "",
    tone: str = "",
    icp: str = "",
    pricing: str = "",
    jurisdiction: str = "",
    stack: str = "",
) -> dict[str, Any]:
    """Persist structured IT company context into harness/company/BRAND-CONTEXT.md."""
    clean_name = (name or "").strip()
    if not clean_name:
        return {"ok": False, "error": "Company --name is required."}
    bp = _brand_path(project_root)
    bp.parent.mkdir(parents=True, exist_ok=True)
    content = "\n".join([
        "# Contexto Empresarial y Marca (BRAND-CONTEXT)",
        "",
        "Completa este archivo una sola vez para alinear a todos los agentes de Producto, Marketing, Ventas, Legal y Desarrollo en tu empresa.",
        "*(No genera consumo de tokens hasta que una tarea lo consulte explicitamente.)*",
        "",
        "## 1. Identidad de la Empresa",
        f"- **Nombre comercial:** {clean_name}",
        f"- **Propuesta de valor (1 frase):** {value_prop.strip() or '<Qué problema resuelves, para quién y por qué eres diferente>'}",
        f"- **Tono de voz:** {tone.strip() or 'Directo, tecnico pero cercano, orientado a ROI'}",
        "",
        "## 2. Público Objetivo (ICP) y Mercado",
        f"- **Cliente ideal (B2B / B2C):** {icp.strip() or '<Rol, tamaño de empresa, industria, región>'}",
        "- **Dolores principales (Top 3):**",
        "  1. <Dolor 1>",
        "  2. <Dolor 2>",
        "  3. <Dolor 3>",
        "- **Competidores / Alternativas actuales:** <Competidor A, hojas de cálculo, proceso manual>",
        "",
        "## 3. Modelo de Negocio y Precios",
        "- **Monetización:** <SaaS suscripción / Uso / Licencia / Servicios>",
        f"- **Planes / Tiers objetivo:** {pricing.strip() or 'Starter, Pro, Enterprise'}",
        "- **KPIs norte:** <MRR, Activación D7, CAC Payback, Churn mensual>",
        "",
        "## 4. Canales GTM y Alcance Legal",
        "- **Canales prioritarios:** <SEO orgánico, LinkedIn, Email onboarding, Alianzas, Ads>",
        f"- **Jurisdicción y privacidad:** {jurisdiction.strip() or 'LFPDPPP / GDPR / CCPA — revisión obligatoria por asesoría legal humana'}",
        f"- **Stack aprobado:** {stack.strip() or '<Frontend, Backend, BD, Analytics/CRM>'}",
        "",
    ])
    bp.write_text(content, encoding="utf-8")
    return {"ok": True, "path": str(bp), "company": read_company_context(project_root)}


def list_squads() -> list[dict[str, Any]]:
    return [
        {
            "id": sq["id"],
            "title": sq["title"],
            "prefix": sq["prefix"],
            "summary": sq["summary"],
            "roles": list(sq["roles"]),
            "role_count": len(sq["roles"]),
        }
        for sq in COMPANY_SQUADS.values()
    ]


def run_squad(
    project_root: Path,
    squad_id: str,
    target: str = "demo",
    apply: bool = False,
) -> dict[str, Any]:
    """Build orchestration prompt (and optional markdown deliverable) for an IT company squad."""
    key = (squad_id or "").strip().lower()
    sq = COMPANY_SQUADS.get(key)
    if sq is None:
        return {"ok": False, "error": f"Unknown squad '{squad_id}'. Choose: {', '.join(COMPANY_SQUADS)}."}

    slug = _slugify(target)
    company = read_company_context(project_root)
    co_label = company["name"] if company["configured"] else "<tu empresa (configura con it-engine company init)>"
    rel_out = f"harness/specs/squads/{sq['prefix']}-{slug}.md"
    out_path = project_root.resolve() / rel_out
    role_chain = " -> ".join(f"`{r}`" for r in sq["roles"])
    prompt = (
        f"Ejecuta el squad `{sq['id']}` ({sq['title']}) para `{slug}` en {co_label}. "
        f"Coordina en orden: {', '.join(sq['roles'])}. "
        f"Lee `harness/company/BRAND-CONTEXT.md` si aplica y completa `{rel_out}` con evidencia (Art. I) y checklist PASS/FAIL."
    )

    written = False
    if apply:
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        lines = [
            f"# {sq['title']} — {slug}",
            "",
            f"- **Empresa:** {co_label}",
            f"- **Squad:** `{sq['id']}` ({len(sq['roles'])} especialistas)",
            f"- **Cadena:** {role_chain}",
            f"- **Generado:** {now}",
            "",
            "## Prompt de Orquestacion",
            f"> {prompt}",
            "",
        ]
        for idx, sec in enumerate(sq["sections"], 1):
            lines.extend([
                f"## {idx}. {sec}",
                "- [ ] Pendiente de completar con evidencia (`path:line`, comando o `[UNVERIFIED]`).",
                "",
            ])
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text("\n".join(lines), encoding="utf-8")
        written = True

    return {
        "ok": True,
        "squad": sq["id"],
        "title": sq["title"],
        "slug": slug,
        "roles": list(sq["roles"]),
        "prompt": prompt,
        "deliverable_path": str(out_path),
        "deliverable_rel": rel_out,
        "written": written,
    }

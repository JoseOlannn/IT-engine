#!/usr/bin/env python3
"""IT Engine Lab v7.2.0 — IT Company OS (Brand Context Onboarding, 6 Multi-Dept Squads & HTML/PDF Export).

Pure Python 3 stdlib module powering:
  - `it-engine company show|init` (reads/writes harness/company/BRAND-CONTEXT.md)
  - `it-engine squad list|run|export` (6 end-to-end IT company squads + print-ready HTML/PDF export)
  - Virtual Office CEO Command Center (`company` state + `POST /api/squad` + `office_run_squad`)
"""

from __future__ import annotations

import html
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
    "rfp": {
        "id": "rfp",
        "title": "Respuesta RFP/RFI",
        "prefix": "RFP",
        "summary": "Respuesta tecnica RFP/RFI: matriz de cumplimiento, arquitectura, entrega, TCO y revision CTO.",
        "roles": [
            "role-presales-solutions",
            "architect",
            "role-scrum-delivery",
            "role-finance-bizops",
            "role-cto-advisor",
        ],
        "sections": [
            "Resumen Ejecutivo y Alcance PoC",
            "Matriz de Cumplimiento (CUMPLE / PARCIAL / NO CUMPLE / ROADMAP)",
            "Arquitectura Tecnica e Integraciones",
            "Plan de Entrega, Hitos y Dependencias",
            "Pricing, TCO Estimado y Margen Bruto",
            "Supuestos, Exclusiones y Riesgos Ejecutivos",
        ],
    },
    "redteam": {
        "id": "redteam",
        "title": "Red Team & LLM Sec",
        "prefix": "REDTEAM",
        "summary": "Pentest autorizado en staging: superficie OWASP API/Web, LLM prompt injection, CVSS y cumplimiento.",
        "roles": [
            "role-pentester-redteam",
            "role-api-security",
            "role-ai-engineer",
            "role-legal-compliance",
        ],
        "sections": [
            "Alcance Autorizado y Reglas de Enfrentamiento (Art. III)",
            "Modelo de Amenazas y Superficie de Ataque",
            "Hallazgos OWASP API/Web y LLM Adversarial",
            "Plan de Remediacion Priorizado por CVSS y Re-test",
            "Impacto Regulatorio y Sign-off Humano",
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
    bp.write_text(content, encoding="utf-8", newline="\n")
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
        out_path.write_text("\n".join(lines), encoding="utf-8", newline="\n")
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


def _inline_md_to_html(text: str) -> str:
    esc = html.escape(text, quote=True)
    esc = re.sub(r"`([^`]+)`", r"<code>\1</code>", esc)
    esc = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", esc)
    esc = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", esc)
    return esc


def _markdown_to_html_body(md_text: str) -> str:
    lines = md_text.replace("\r\n", "\n").splitlines()
    out: list[str] = []
    in_ul = False
    in_table = False
    in_code = False

    def close_blocks() -> None:
        nonlocal in_ul, in_table
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_table:
            out.append("</tbody></table>")
            in_table = False

    for raw in lines:
        s = raw.strip()
        if s.startswith("```"):
            close_blocks()
            if in_code:
                out.append("</code></pre>")
                in_code = False
            else:
                out.append("<pre><code>")
                in_code = True
            continue
        if in_code:
            out.append(html.escape(raw, quote=False))
            continue
        if not s:
            close_blocks()
            continue
        if re.match(r"^-{3,}$", s):
            close_blocks()
            out.append("<hr />")
            continue
        if s.startswith("### "):
            close_blocks()
            out.append(f"<h3>{_inline_md_to_html(s[4:].strip())}</h3>")
            continue
        if s.startswith("## "):
            close_blocks()
            out.append(f"<h2>{_inline_md_to_html(s[3:].strip())}</h2>")
            continue
        if s.startswith("# "):
            close_blocks()
            out.append(f"<h1>{_inline_md_to_html(s[2:].strip())}</h1>")
            continue
        if s.startswith("> "):
            close_blocks()
            out.append(f"<blockquote>{_inline_md_to_html(s[2:].strip())}</blockquote>")
            continue
        if s.startswith("|") and s.endswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if all(re.match(r"^:?-{2,}:?$", c) for c in cells if c):
                continue
            if in_ul:
                out.append("</ul>")
                in_ul = False
            if not in_table:
                out.append("<table><thead><tr>" + "".join(f"<th>{_inline_md_to_html(c)}</th>" for c in cells) + "</tr></thead><tbody>")
                in_table = True
            else:
                out.append("<tr>" + "".join(f"<td>{_inline_md_to_html(c)}</td>" for c in cells) + "</tr>")
            continue
        m_chk = re.match(r"^[-*]\s+\[([ xX])\]\s+(.*)$", s)
        m_li = re.match(r"^[-*]\s+(.*)$", s)
        if m_chk or m_li:
            if in_table:
                out.append("</tbody></table>")
                in_table = False
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            if m_chk:
                mark = "[x]" if m_chk.group(1).lower() == "x" else "[ ]"
                out.append(f'<li class="task"><span class="chk">{mark}</span> {_inline_md_to_html(m_chk.group(2))}</li>')
            else:
                out.append(f"<li>{_inline_md_to_html(m_li.group(1))}</li>")
            continue
        close_blocks()
        out.append(f"<p>{_inline_md_to_html(s)}</p>")

    close_blocks()
    if in_code:
        out.append("</code></pre>")
    return "\n".join(out)


def export_deliverable_html(
    project_root: Path,
    md_path: str | Path,
    out_path: str | Path | None = None,
) -> dict[str, Any]:
    """Export a markdown squad deliverable to print/PDF-ready Warm Editorial HTML (pure stdlib)."""
    root = project_root.resolve()
    src = Path(md_path)
    if not src.is_absolute():
        src = (root / src).resolve()
    if not src.is_file():
        return {"ok": False, "error": f"Markdown deliverable not found: {src}"}

    dst = Path(out_path) if out_path else src.with_suffix(".html")
    if not dst.is_absolute():
        dst = (root / dst).resolve()

    md_text = src.read_text(encoding="utf-8", errors="replace")
    company = read_company_context(root)
    co_name = company["name"] if company["configured"] else "IT Engine Lab"
    co_vp = company["value_prop"] if company.get("value_prop") else "Entregable tecnico estructurado — listo para imprimir o guardar como PDF."
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    title = src.stem.replace("-", " ").replace("_", " ")
    for ln in md_text.splitlines():
        if ln.startswith("# "):
            title = ln[2:].strip()
            break

    body_html = _markdown_to_html_body(md_text)
    doc = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{html.escape(title, quote=True)} — {html.escape(co_name, quote=True)}</title>
<style>
  :root {{ --bg:#F6F4EE; --card:#FFFDF8; --ink:#3B2818; --muted:#6F5A45; --line:#D6CCB8; --accent:#5A9446; --gold:#F6CE55; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; padding:32px 20px; background:var(--bg); color:var(--ink); font-family:ui-sans-serif,system-ui,-apple-system,Segoe UI,sans-serif; line-height:1.58; }}
  .sheet {{ max-width:860px; margin:0 auto; background:var(--card); border:2px solid var(--ink); border-radius:14px; padding:36px 40px; box-shadow:6px 6px 0 var(--ink); }}
  .brand-bar {{ display:flex; justify-content:space-between; align-items:flex-start; gap:16px; border-bottom:3px solid var(--ink); padding-bottom:16px; margin-bottom:24px; }}
  .brand-name {{ font-size:20px; font-weight:900; letter-spacing:-0.02em; }}
  .brand-vp {{ font-size:12.5px; color:var(--muted); margin-top:4px; max-width:540px; }}
  .meta-pill {{ background:var(--accent); color:#FFFDF8; font-size:11px; font-weight:700; padding:5px 10px; border-radius:999px; border:1.5px solid var(--ink); white-space:nowrap; }}
  h1 {{ font-family:Georgia,serif; font-size:28px; margin:0 0 12px; color:var(--ink); }}
  h2 {{ font-family:Georgia,serif; font-size:19px; margin:26px 0 8px; padding-bottom:4px; border-bottom:1.5px solid var(--line); page-break-after:avoid; }}
  h3 {{ font-size:15px; margin:18px 0 6px; page-break-after:avoid; }}
  p {{ margin:8px 0; }}
  ul {{ margin:8px 0 12px; padding-left:20px; }}
  li {{ margin:4px 0; }}
  li.task {{ list-style:none; margin-left:-16px; }}
  .chk {{ font-family:ui-monospace,Consolas,monospace; font-weight:700; color:var(--accent); margin-right:6px; }}
  blockquote {{ margin:12px 0; padding:10px 14px; background:#EFE9DC; border-left:4px solid var(--accent); border-radius:6px; font-size:13.5px; }}
  code {{ font-family:ui-monospace,Consolas,monospace; font-size:0.9em; background:#EFE9DC; padding:1px 5px; border-radius:4px; }}
  pre {{ background:#2B1D12; color:#FFFDF8; padding:12px 14px; border-radius:8px; overflow-x:auto; }}
  pre code {{ background:transparent; color:inherit; padding:0; }}
  table {{ width:100%; border-collapse:collapse; margin:12px 0; font-size:13px; }}
  th, td {{ border:1px solid var(--line); padding:7px 10px; text-align:left; }}
  th {{ background:#EFE9DC; font-weight:700; }}
  hr {{ border:0; border-top:1px solid var(--line); margin:20px 0; }}
  .doc-foot {{ margin-top:32px; padding-top:12px; border-top:1px solid var(--line); font-size:11px; color:var(--muted); display:flex; justify-content:space-between; }}
  @media print {{
    body {{ background:#FFFFFF; padding:0; }}
    .sheet {{ border:0; box-shadow:none; padding:18px 16px; max-width:none; }}
    h2, h3, table, blockquote, pre {{ page-break-inside:avoid; }}
  }}
</style>
</head>
<body>
<article class="sheet">
  <header class="brand-bar">
    <div>
      <div class="brand-name">{html.escape(co_name, quote=True)}</div>
      <div class="brand-vp">{html.escape(co_vp, quote=True)}</div>
    </div>
    <div class="meta-pill">Print / PDF Ready</div>
  </header>
  {body_html}
  <footer class="doc-foot">
    <span>Fuente: {html.escape(src.name, quote=True)}</span>
    <span>Generado: {html.escape(now_utc, quote=True)} · IT Engine Lab</span>
  </footer>
</article>
</body>
</html>
"""
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(doc, encoding="utf-8", newline="\n")
    return {
        "ok": True,
        "source": str(src),
        "output": str(dst),
        "bytes": len(doc.encode("utf-8")),
        "company": co_name,
        "title": title,
    }

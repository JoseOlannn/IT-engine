"""IT Engine Lab v7.2.0 — RFP / RFI Technical Response Squad Workflow.

Run via Antigravity `run_workflow` tool:
  run_workflow(
      ScriptPath="harness/workflows/company_rfp_squad.py",
      Args={"target": "cliente-rfp"},
      Description="Coordinate presales -> architect/scrum/finops -> CTO review for an RFP/RFI response",
  )
"""

from __future__ import annotations

from pathlib import Path


target = str((args or {}).get("target") or "rfp-demo").strip()  # type: ignore[name-defined]
brand_ctx = Path("harness/company/BRAND-CONTEXT.md")
ctx_note = brand_ctx.read_text(encoding="utf-8", errors="replace")[:1000] if brand_ctx.is_file() else "(BRAND-CONTEXT.md no configurado)"

presales = await agent(  # type: ignore[name-defined]
    prompt=f"Rol `role-presales-solutions` — Estructura descubrimiento tecnico, matriz de cumplimiento (CUMPLE/PARCIAL/NO CUMPLE/ROADMAP) y alcance PoC para `{target}`.\n{ctx_note}",
    model="flash",
)
arch, scrum, finops = await parallel(  # type: ignore[name-defined]
    agent(prompt=f"Subagente `architect` — Arquitectura tecnica, integraciones y riesgos para `{target}`.\nPresales:\n{presales}", model="pro"),
    agent(prompt=f"Rol `role-scrum-delivery` — Plan de entrega por hitos, dependencias y supuestos para `{target}`.\nPresales:\n{presales}", model="flash"),
    agent(prompt=f"Rol `role-finance-bizops` — TCO, estimacion cloud/IA, margen bruto y riesgos de precio para `{target}`.\nPresales:\n{presales}", model="flash"),
)
cto = await agent(  # type: ignore[name-defined]
    prompt=f"Rol `role-cto-advisor` — Revision ejecutiva build-vs-buy, compromisos y riesgos clave para `{target}`.\nArch:\n{arch}\nDelivery:\n{scrum}\nFinOps:\n{finops}",
    model="pro",
)

out_file = Path(f"harness/specs/squads/RFP-{target}.md")
out_file.parent.mkdir(parents=True, exist_ok=True)
out_file.write_text(
    f"# Respuesta RFP/RFI — {target}\n\n## Pre-Sales & Matriz de Cumplimiento\n{presales}\n\n## Arquitectura\n{arch}\n\n## Plan de Entrega\n{scrum}\n\n## TCO y Finanzas\n{finops}\n\n## Revision Ejecutiva CTO\n{cto}\n",
    encoding="utf-8",
    newline="\n",
)
output = {"ok": True, "target": target, "deliverable": str(out_file)}

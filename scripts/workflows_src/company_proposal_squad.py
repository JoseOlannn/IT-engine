"""IT Engine Lab v7.0.0 — B2B Proposal Squad Workflow.

Run via Antigravity `run_workflow` tool:
  run_workflow(
      ScriptPath="harness/workflows/company_proposal_squad.py",
      Args={"target": "acme-corp"},
      Description="Coordinate business-analyst -> architect -> finance -> sales -> legal for a B2B proposal",
  )
"""

from __future__ import annotations

from pathlib import Path


ROLES = [
    ("business-analyst", "flash", "Analizar alcance, dolores y criterios de exito usando BRAND-CONTEXT.md."),
    ("architect", "pro", "Definir arquitectura MVP, integraciones y riesgos tecnicos con evidencia."),
    ("role-finance-bizops", "flash", "Estimar costos cloud/IA, esfuerzo, margen bruto y break-even."),
    ("role-sales-revops", "flash", "Redactar tiers de pricing, hitos y condiciones comerciales."),
    ("role-legal-compliance", "pro", "Listar riesgos de privacidad/licencias (marcar para revision legal humana)."),
]

target = str((args or {}).get("target") or "cliente-demo").strip()  # type: ignore[name-defined]
brand_ctx = Path("harness/company/BRAND-CONTEXT.md")
ctx_note = brand_ctx.read_text(encoding="utf-8", errors="replace")[:1200] if brand_ctx.is_file() else "(BRAND-CONTEXT.md no configurado)"

results = []
for role_id, model_slot, goal in ROLES:
    res = await agent(  # type: ignore[name-defined]
        prompt=f"Rol `{role_id}` — Propuesta B2B para `{target}`.\nObjetivo: {goal}\nContexto empresa:\n{ctx_note}",
        model=model_slot,
    )
    results.append({"role": role_id, "output": str(res)})

summary = "\n\n".join(f"## {r['role']}\n{r['output']}" for r in results)
out_file = Path(f"harness/specs/squads/PROPOSAL-{target}.md")
out_file.parent.mkdir(parents=True, exist_ok=True)
out_file.write_text(f"# Propuesta B2B — {target}\n\n{summary}\n", encoding="utf-8")
output = {"ok": True, "target": target, "deliverable": str(out_file), "roles": [r["role"] for r in results]}

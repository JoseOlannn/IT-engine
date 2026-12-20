"""IT Engine Lab v7.0.0 — Incident Response Squad Workflow (SEV1-SEV3).

Run via Antigravity `run_workflow` tool:
  run_workflow(
      ScriptPath="harness/workflows/company_incident_squad.py",
      Args={"target": "api-latency-sev2"},
      Description="Coordinate incident-commander, sre/debugger, observability, customer-success & retro",
  )
"""

from __future__ import annotations

from pathlib import Path


target = str((args or {}).get("target") or "incidente-activo").strip()  # type: ignore[name-defined]

triage = await agent(  # type: ignore[name-defined]
    prompt=f"Rol `role-incident-commander` — Incidente `{target}`. Define severidad, impacto y plan de contencion (dry-run en prod, Art. III).",
    model="pro",
)
diag, obs = await parallel(  # type: ignore[name-defined]
    agent(prompt=f"Rol `debugger` + `role-sre` — Aisla causa raiz con evidencia (`path:line`/logs) para `{target}`.\nTriage:\n{triage}", model="pro"),
    agent(prompt=f"Rol `role-observability` — Senala metricas/trazas/alertas faltantes para `{target}`.", model="flash"),
)
comms = await agent(  # type: ignore[name-defined]
    prompt=f"Rol `role-customer-success` — Redacta comunicado claro de estado y SLA para clientes sobre `{target}`.\nTriage:\n{triage}",
    model="flash_lite",
)
post = await agent(  # type: ignore[name-defined]
    prompt=f"Rol `retro` — Redacta acciones preventivas y guardrails para evitar que `{target}` se repita.\nDiag:\n{diag}\nObs:\n{obs}",
    model="flash_lite",
)

out_file = Path(f"harness/specs/squads/INCIDENT-{target}.md")
out_file.parent.mkdir(parents=True, exist_ok=True)
out_file.write_text(
    f"# Incidente — {target}\n\n## Triage\n{triage}\n\n## Diagnostico\n{diag}\n\n## Observabilidad\n{obs}\n\n## Comunicado\n{comms}\n\n## Postmortem\n{post}\n",
    encoding="utf-8",
)
output = {"ok": True, "target": target, "deliverable": str(out_file)}

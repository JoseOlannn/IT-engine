"""IT Engine Lab v7.1.0 — Client Technical & FinOps Audit Squad Workflow.

Run via Antigravity `run_workflow` tool:
  run_workflow(
      ScriptPath="harness/workflows/company_audit_client_squad.py",
      Args={"target": "cliente-acme"},
      Description="Parallel architect + security + DBA + profiler + FinOps audit into CLIENT-AUDIT-<target>.md",
  )
"""

from __future__ import annotations

from pathlib import Path


target = str((args or {}).get("target") or "cliente-audit").strip()  # type: ignore[name-defined]

arch, sec, dba, perf, fin = await parallel(  # type: ignore[name-defined]
    agent(prompt=f"Rol `architect` — Audita arquitectura, limites y deuda tecnica de `{target}` con evidencia `path:line`.", model="pro"),
    agent(prompt=f"Rol `security-reviewer` — Audita secretos, IAM, dependencias y riesgos OWASP de `{target}`.", model="pro"),
    agent(prompt=f"Rol `role-dba` — Revisa consultas lentas, indices y migraciones seguras de `{target}`.", model="flash"),
    agent(prompt=f"Rol `performance-profiler` — Identifica cuellos de botella y benchmarks base de `{target}`.", model="flash"),
    agent(prompt=f"Rol `role-cloud-finops` — Detecta desperdicios cloud/IA y plan de ahorro para `{target}`.", model="flash"),
)

out_file = Path(f"harness/specs/squads/CLIENT-AUDIT-{target}.md")
out_file.parent.mkdir(parents=True, exist_ok=True)
out_file.write_text(
    f"# Auditoria Cliente — {target}\n\n## Arquitectura\n{arch}\n\n## Seguridad\n{sec}\n\n## Base de Datos\n{dba}\n\n## Rendimiento\n{perf}\n\n## FinOps\n{fin}\n",
    encoding="utf-8",
)
output = {"ok": True, "target": target, "deliverable": str(out_file)}

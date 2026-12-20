"""IT Engine Lab v7.1.0 — SaaS Launch Squad Workflow.

Run via Antigravity `run_workflow` tool:
  run_workflow(
      ScriptPath="harness/workflows/company_launch_squad.py",
      Args={"target": "mi-saas-v1"},
      Description="Coordinate PO -> UX/QA/API-Sec -> DevOps -> Marketing/SEO/Copy for a SaaS launch",
  )
"""

from __future__ import annotations

from pathlib import Path


target = str((args or {}).get("target") or "saas-launch").strip()  # type: ignore[name-defined]
brand_ctx = Path("harness/company/BRAND-CONTEXT.md")
ctx_note = brand_ctx.read_text(encoding="utf-8", errors="replace")[:1000] if brand_ctx.is_file() else "(BRAND-CONTEXT.md no configurado)"

po = await agent(  # type: ignore[name-defined]
    prompt=f"Rol `role-product-owner` — Define criterios Go/No-Go y alcance final para lanzar `{target}`.\n{ctx_note}",
    model="pro",
)
ux, qa, sec = await parallel(  # type: ignore[name-defined]
    agent(prompt=f"Rol `role-ux-ui` — Checklist responsive y accesibilidad para `{target}`.\nPO:\n{po}", model="flash"),
    agent(prompt=f"Rol `role-qa-automation` — Plan E2E y evidencia PASS/FAIL para `{target}`.\nPO:\n{po}", model="flash"),
    agent(prompt=f"Rol `role-api-security` — Revision OWASP API Top 10 / 401-403 para `{target}`.", model="pro"),
)
ops = await agent(  # type: ignore[name-defined]
    prompt=f"Rol `role-devops` — Plan de deploy (dry-run en prod, Art. III), rollback y monitoreo para `{target}`.\nQA:\n{qa}\nSec:\n{sec}",
    model="flash",
)
mkt, seo, copy = await parallel(  # type: ignore[name-defined]
    agent(prompt=f"Rol `role-marketing-pm` — Calendario GTM y matriz UTM para `{target}`.\n{ctx_note}", model="flash"),
    agent(prompt=f"Rol `role-growth-seo` — Checklist SEO tecnico (meta/OG/canonical/sitemap/JSON-LD) para `{target}`.", model="flash"),
    agent(prompt=f"Rol `role-copywriter-brand` — Copy landing, email onboarding y release notes para `{target}`.\n{ctx_note}", model="flash_lite"),
)

out_file = Path(f"harness/specs/squads/LAUNCH-{target}.md")
out_file.parent.mkdir(parents=True, exist_ok=True)
out_file.write_text(
    f"# Lanzamiento SaaS — {target}\n\n## PO\n{po}\n\n## UX\n{ux}\n\n## QA\n{qa}\n\n## Seguridad API\n{sec}\n\n## DevOps\n{ops}\n\n## Marketing GTM\n{mkt}\n\n## SEO\n{seo}\n\n## Copy\n{copy}\n",
    encoding="utf-8",
)
output = {"ok": True, "target": target, "deliverable": str(out_file)}

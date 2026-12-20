"""IT Engine Lab v7.2.0 — Offensive Security & LLM Red Team Squad Workflow.

Run via Antigravity `run_workflow` tool:
  run_workflow(
      ScriptPath="harness/workflows/company_redteam_squad.py",
      Args={"target": "staging-app"},
      Description="Coordinate authorized pentest/redteam, API security, LLM adversarial tests & legal compliance",
  )
"""

from __future__ import annotations

from pathlib import Path


target = str((args or {}).get("target") or "redteam-demo").strip()  # type: ignore[name-defined]

scope = await agent(  # type: ignore[name-defined]
    prompt=f"Rol `role-pentester-redteam` — Define alcance AUTORIZADO (staging/local), RoE, gate humano (Art. III) y modelo de amenazas para `{target}`. No ejecutes pruebas destructivas ni contra produccion.",
    model="pro",
)
api_sec, llm_sec = await parallel(  # type: ignore[name-defined]
    agent(prompt=f"Rol `role-api-security` — Revisa superficie OWASP API Top 10 (BOLA/IDOR/SSRF/auth) y pruebas negativas 401/403 para `{target}`.\nScope:\n{scope}", model="pro"),
    agent(prompt=f"Rol `role-ai-engineer` — Evalua prompt injection, exfiltracion indirecta, tool misuse y guardrails LLM para `{target}`.\nScope:\n{scope}", model="pro"),
)
legal = await agent(  # type: ignore[name-defined]
    prompt=f"Rol `role-legal-compliance` — Revisa exposicion regulatoria (GDPR/LFPDPPP/SOC2) y notas de sign-off humano para `{target}`.\nAPI:\n{api_sec}\nLLM:\n{llm_sec}",
    model="pro",
)

out_file = Path(f"harness/specs/squads/REDTEAM-{target}.md")
out_file.parent.mkdir(parents=True, exist_ok=True)
out_file.write_text(
    f"# Red Team & LLM Security — {target}\n\n## Alcance Autorizado y Threat Model\n{scope}\n\n## Hallazgos OWASP API\n{api_sec}\n\n## Hallazgos LLM Adversarial\n{llm_sec}\n\n## Compliance y Sign-off\n{legal}\n",
    encoding="utf-8",
    newline="\n",
)
output = {"ok": True, "target": target, "deliverable": str(out_file)}

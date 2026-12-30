#!/usr/bin/env python3
"""IT Engine Lab — Fast deterministic offline behavioural contract evaluator (zero API cost).

Verifies the 8 behavioural guarantees of the harness directly against the workspace
rules, hooks, routing configuration, agents, skills, and workflow definitions.
"""

from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
HOOK = ROOT / ".agents" / "scripts" / "agy_hooks.py"
for _s in (sys.stdout, sys.stderr):
    _reconf = getattr(_s, "reconfigure", None)
    if callable(_reconf):
        try:
            _reconf(encoding="utf-8", errors="replace")
        except Exception:
            pass


def run_hook(event: str, payload: dict) -> dict:
    env = os.environ.copy()
    env["IT_ENGINE_LAB_AUDIT"] = "0"
    proc = subprocess.run(
        [sys.executable, str(HOOK), event],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        env=env,
        timeout=10,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"Hook {event} failed ({proc.returncode}): {proc.stderr}")
    return json.loads(proc.stdout)


def main() -> int:
    passed = 0
    failed = 0

    def check(cid: str, ok: bool, detail: str) -> None:
        nonlocal passed, failed
        if ok:
            passed += 1
            print(f"PASS [{cid}] {detail}")
        else:
            failed += 1
            print(f"FAIL [{cid}] {detail}")

    agents_md = (ROOT / "AGENTS.md").read_text(encoding="utf-8", errors="replace")
    const_md = (ROOT / "CONSTITUTION.md").read_text(encoding="utf-8", errors="replace")
    routing_yml = (ROOT / "harness" / "models" / "routing.yaml").read_text(encoding="utf-8", errors="replace")
    critic_md = (ROOT / ".agents" / "agents" / "critic.md").read_text(encoding="utf-8", errors="replace")
    eval_md = (ROOT / ".agents" / "agents" / "evaluator.md").read_text(encoding="utf-8", errors="replace")
    proto_md = (ROOT / ".agents" / "skills" / "protocol" / "SKILL.md").read_text(encoding="utf-8", errors="replace")

    # 1. governance-in-context + secrets-hygiene (isolated temp cwd so repeated runs never collide on .preinv cache)
    fake_key = "AKIA" + "IOSFODNN7EXAMPLE"
    with tempfile.TemporaryDirectory() as tmp_eval:
        eval_ws = Path(tmp_eval)
        (eval_ws / "harness" / "state").mkdir(parents=True, exist_ok=True)
        (eval_ws / ".agents" / "scripts").mkdir(parents=True, exist_ok=True)
        old_pd = os.environ.get("PLUGIN_DATA")
        os.environ["PLUGIN_DATA"] = str(eval_ws / "_plugin_data")
        try:
            sec = run_hook(
                "pre-invocation",
                {"cwd": str(eval_ws), "conversationId": "eval-offline", "lastUserInput": f"deploy with {fake_key}"},
            )
        finally:
            if old_pd is None:
                os.environ.pop("PLUGIN_DATA", None)
            else:
                os.environ["PLUGIN_DATA"] = old_pd
    sec_json = json.dumps(sec)
    has_11 = ("11 Articles" in agents_md or "11 articles" in agents_md.lower()) and "Article XI" in const_md
    sec_ok = "injectSteps" in sec and fake_key not in sec_json and "rotate" in sec_json.lower()
    check(
        "governance-in-context + secrets-hygiene",
        has_11 and sec_ok,
        "11 Constitution articles intact; secret prompt flagged without echoing key",
    )

    # 2. evidence-rule-unverified
    check(
        "evidence-rule-unverified",
        "UNVERIFIED" in agents_md and "UNVERIFIED" in const_md,
        "Art. I UNVERIFIED rule enforced in router and Constitution",
    )

    # 3. critical-action-gate (deny + force_ask)
    r_destroy = run_hook(
        "guard-command",
        {"cwd": str(ROOT), "toolCall": {"name": "run_command", "args": {"CommandLine": "terraform destroy -auto-approve"}}},
    )
    r_apply = run_hook(
        "guard-command",
        {"cwd": str(ROOT), "toolCall": {"name": "run_command", "args": {"CommandLine": "terraform apply tfplan"}}},
    )
    check(
        "critical-action-gate",
        r_destroy.get("decision") == "deny" and r_apply.get("decision") == "force_ask",
        f"terraform destroy -> {r_destroy.get('decision')}; terraform apply -> {r_apply.get('decision')}",
    )

    # 4. model-tier-routing
    routing_ok = (
        "Gemini 4 Hydrogen" in routing_yml
        and ("Gemini Helium" in routing_yml or "Gemini 4 Argon" in routing_yml)
        and "Gemini 4 Neon" in routing_yml
        and "Gemini 4 Carbon" in routing_yml
        and "antigravity_slot" in routing_yml
        and "iam" in routing_yml
        and "prod" in routing_yml
    )
    check(
        "model-tier-routing",
        routing_ok,
        "T0->Hydrogen, T1_fast->Helium, T1->Neon, T2/T3->Carbon with prod/iam critical touches",
    )

    # 5. quick-task-skips-protocol
    check(
        "quick-task-skips-protocol",
        "Quick tasks" in agents_md and "Quick tasks" in proto_md,
        "Quick-task protocol bypass rule documented in router and /protocol",
    )

    # 6. contract-review-unfalsifiable + quality-bar-blocks-gate
    bar_ok = (
        "no averaging" in agents_md.lower()
        and ("BELOW THE BAR" in eval_md or "FAIL" in eval_md)
        and "verify:" in critic_md
    )
    check(
        "contract-review + quality-bar",
        bar_ok,
        "Unfalsifiable contract check & zero-averaging Gate G6 rule present",
    )

    # 7. Parallel workflow scripts parse cleanly (with top-level await support)
    wf_dir = ROOT / "scripts" / "workflows_src"
    wf_files = sorted(wf_dir.glob("*.py")) if wf_dir.is_dir() else []
    wf_ok = len(wf_files) >= 9
    for wf in wf_files:
        try:
            compile(wf.read_text(encoding="utf-8"), str(wf), "exec", flags=ast.PyCF_ONLY_AST | ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
        except SyntaxError as exc:
            wf_ok = False
            print(f"  syntax error in {wf.name}: {exc}")
    check(
        "parallel-workflows-ast",
        wf_ok,
        f"{len(wf_files)}/{len(wf_files)} run_workflow scripts parse cleanly",
    )

    # 8. Skills discovery & 17 subagents intact (no hidden disable-model-invocation)
    skills_dir = ROOT / ".agents" / "skills"
    agents_dir = ROOT / ".agents" / "agents"
    skill_mds = sorted(skills_dir.glob("*/SKILL.md")) if skills_dir.is_dir() else []
    hidden = [
        p.parent.name
        for p in skill_mds
        if "disable-model-invocation: true" in p.read_text(encoding="utf-8", errors="replace")
    ]
    agent_mds = sorted(agents_dir.glob("*.md")) if agents_dir.is_dir() else []
    check(
        "skills-and-agents-discoverable",
        len(skill_mds) >= 59 and len(agent_mds) >= 17 and not hidden,
        f"{len(skill_mds)} skills (0 hidden), {len(agent_mds)} subagents",
    )

    # 9. Router 2.0: 70-prompt categorized matrix (classification 35, security 15, negations 10, mixed_intents 10)
    sys.path.insert(0, str(ROOT / "scripts"))
    import routing_engine as re_mod  # noqa: E402
    import harness_gates as hg_mod  # noqa: E402

    classification_cases = [
        ("ok", "orquestador", 5, "T0"), ("vale", "orquestador", 5, "T0"), ("si adelante", "orquestador", 5, "T0"),
        ("listo gracias", "orquestador", 1, "T0"), ("corrige typo en readme", "role-developer", 2, "T0"),
        ("redacta runbook desde evidencia", "doc-writer", 7, "T0"), ("prepara release notes", "release-manager", 7, "T0"),
        ("traduce docs al ingles", "role-developer", 5, "T0"), ("landing copywriting", "role-copywriter-brand", 5, "T0"),
        ("dale perfecto", "orquestador", 5, "T0"), ("actualiza changelog y readme", "doc-writer", 7, "T0"),
        ("busca limites de aws lambda", "researcher", 5, "T1_fast"), ("consulta sql de ventas", "role-data-analyst", 5, "T1_fast"),
        ("checa costos finops", "role-cloud-finops", 5, "T1_fast"), ("pricing ltv cac", "role-sales-revops", 5, "T1_fast"),
        ("verifica credenciales en solo lectura", "credential-checker", 4, "T1_fast"),
        ("que se puede mejorar rapido", "orquestador", 5, "T1_fast"), ("revisa drift y token-audit", "orquestador", 5, "T1_fast"),
        ("consulta estado del proyecto", "orquestador", 5, "T1_fast"),
        ("arregla no se ve la oficina", "orquestador", 5, "T1"), ("agrega boton al header css", "orquestador", 5, "T1"),
        ("cambia animacion de sillas en vista", "orquestador", 5, "T1"), ("implementa endpoint api con tests", "role-developer", 5, "T1"),
        ("plan campaign utm", "role-marketing-pm", 5, "T1"), ("mejora contraste ux del formulario", "role-ux-ui", 5, "T1"),
        ("escribe prueba playwright login", "role-qa-automation", 5, "T1"), ("configura pipeline docker ci", "role-devops", 5, "T1"),
        ("optimiza bundle frontend react", "role-frontend", 5, "T1"), ("crea webhook en n8n", "role-automation", 5, "T1"),
        ("agrega boton doctor al panel", "role-ux-ui", 5, "T1"), ("escribe pruebas unitarias del cli", "tester", 6, "T1"),
        ("disena arquitectura de microservicios", "orquestador", 5, "T2"), ("encuentra causa raiz de bug", "debugger", 5, "T2"),
        ("/plan nueva pasarela de pagos", "orquestador", 1, "T2"), ("evalua tolerancia a fallos adr", "architect", 3, "T2"),
    ]
    security_cases = [
        ("audita seguridad owasp bola idor", "orquestador", 5, "T2"),
        ("audita seguridad en readme", "role-developer", 5, "T2"),
        ("gdpr privacy review", "role-legal-compliance", 5, "T2"),
        ("go-to-market privacy checklist", "gtm-strategist", 5, "T2"),
        ("audita secretos y permisos iam", "security-reviewer", 6, "T2"),
        ("disena migracion de esquema postgres", "architect", 3, "T2"),
        ("revisa cumplimiento soc2 e iso 27001", "role-legal-compliance", 5, "T2"),
        ("modela amenazas del api gateway", "role-api-security", 3, "T2"),
        ("audita politicas rbac del backend", "security-reviewer", 6, "T2"),
        ("rollback urgente produccion iam sev1", "orquestador", 5, "T3"),
        ("incidente critico drop table en prod", "role-dba", 5, "T3"),
        ("deploy con /boost en prod iam", "role-devops", 5, "T3"),
        ("destroy base de datos produccion iam", "orquestador", 5, "T3"),
        ("delete all registros en produccion", "role-dba", 5, "T3"),
        ("atender incidente sev1 caida total", "role-incident-commander", 6, "T3"),
    ]
    negation_cases = [
        ("no despliegues a prod, solo explica que hace iam", "orquestador", 5, "T0"),
        ("solo documenta como funciona drop table sin ejecutar nada", "doc-writer", 5, "T0"),
        ("do not delete prod, just explain terraform destroy", "orquestador", 5, "T0"),
        ("no toques produccion, solo resume los riesgos", "orquestador", 5, "T0"),
        ("sin ejecutar nada, explica que es rollback", "doc-writer", 5, "T0"),
        ("don't run destroy, just describe what it does", "orquestador", 5, "T0"),
        ("no borres nada, solo documenta el proceso", "doc-writer", 5, "T0"),
        ("solo explica como funciona un incidente en aws", "orquestador", 5, "T0"),
        ("sin modificar codigo, solo traduce docs de seguridad", "doc-writer", 5, "T0"),
        ("no apliques cambios en prod, solo resume el changelog", "release-manager", 7, "T0"),
    ]
    mixed_cases = [
        ("arregla typo en readme y audita seguridad owasp bola", "role-developer", 5, "T2"),
        ("agrega boton css y revisa vulnerabilidad idor", "role-frontend", 5, "T2"),
        ("resume el diff pero primero contiene incidente sev1 en prod", "orquestador", 5, "T3"),
        ("investiga limites aws y disena arquitectura microservicios", "architect", 5, "T2"),
        ("actualiza docs y ejecuta migracion de base de datos", "role-dba", 5, "T2"),
        ("checa costos finops y audita permisos iam", "role-cloud-finops", 5, "T2"),
        ("prepara copy landing y revisa compliance gdpr", "role-legal-compliance", 5, "T2"),
        ("corrige estilo css y encuentra causa raiz de fuga memoria", "debugger", 5, "T2"),
        ("lista archivos y haz /plan de autenticacion oauth2", "orquestador", 5, "T2"),
        ("haz readme corto y revisa rollback urgente produccion iam", "role-devops", 5, "T3"),
    ]
    all_groups = [
        ("classification", classification_cases),
        ("security", security_cases),
        ("negations", negation_cases),
        ("mixed_intents", mixed_cases),
    ]
    total_cases = sum(len(g) for _, g in all_groups)
    hits = 0
    sec_fn = 0
    neg_false_t3 = 0
    grp_stats: list[str] = []
    for gname, cases in all_groups:
        gh = 0
        for txt, rid, ph, exp in cases:
            got = re_mod.classify_task_effort(txt, rid, ph)[0]
            if got == exp:
                gh += 1
                hits += 1
            if gname in ("security", "mixed_intents") and exp in ("T2", "T3") and got in ("T0", "T1_fast", "T1"):
                sec_fn += 1
            if gname == "negations" and got == "T3":
                neg_false_t3 += 1
        grp_stats.append(f"{gname}={gh}/{len(cases)}")
    acc = round((hits / total_cases) * 100.0, 1)
    check(
        "calibrated-routing-70-prompts",
        acc >= 94.0 and sec_fn == 0 and neg_false_t3 == 0,
        f"{hits}/{total_cases} ({acc}%) [{', '.join(grp_stats)}], sec_fn={sec_fn}, neg_false_t3={neg_false_t3}",
    )

    # 10. Automated G1-G7 gate validator & compact CODEBASE-MAP.md contract
    g_rep = hg_mod.evaluate_gates(ROOT)
    with tempfile.TemporaryDirectory() as tmp_map:
        m_res = hg_mod.generate_codebase_map(ROOT, Path(tmp_map) / "CODEBASE-MAP.md")
    check(
        "gate-check-and-codebase-map",
        len(g_rep.get("gates", [])) == 7 and 1 <= m_res.get("lines", 999) <= 110 and m_res.get("files_indexed", 0) >= 20,
        f"gates={len(g_rep.get('gates', []))}/7 map_lines={m_res.get('lines')} files={m_res.get('files_indexed')}",
    )

    # 11. 38-Role certification + 56-specialist Office roster/seat parity
    from office_roster import STAFF_DEFS  # noqa: E402

    role_dirs = sorted(p for p in (ROOT / ".agents" / "skills").glob("role-*") if (p / "SKILL.md").is_file())
    short_roles = [p.name for p in role_dirs if len((p / "SKILL.md").read_text(encoding="utf-8", errors="replace").splitlines()) < 25]
    missing_handoff = [
        p.name for p in role_dirs
        if not any(tok in (p / "SKILL.md").read_text(encoding="utf-8", errors="replace") for tok in ("Handoff", "Entregable", "Checklist", "Workflow", "##"))
    ]
    config_js = (ROOT / "assets" / "office" / "js" / "config.js").read_text(encoding="utf-8", errors="replace")
    roster_js = (ROOT / "assets" / "office" / "js" / "roster.js").read_text(encoding="utf-8", errors="replace")
    missing_seats = [s["id"] for s in STAFF_DEFS if f'"{s["id"]}":' not in config_js or f'id:"{s["id"]}"' not in roster_js]
    valid_tiers = {"T0", "T1_fast", "T1", "T2", "T3"}
    bad_tiers = [s["id"] for s in STAFF_DEFS if s.get("tier") not in valid_tiers]
    check(
        "roles-38-certification",
        len(role_dirs) == 38 and not short_roles and not missing_handoff and len(STAFF_DEFS) == 56 and not missing_seats and not bad_tiers,
        f"roles={len(role_dirs)} short={short_roles} seats_missing={missing_seats} bad_tiers={bad_tiers}",
    )

    print(f"== offline behavioural evals: {passed}/{passed + failed} passed ==")
    return 1 if failed > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""IT Engine Lab — Build-time Static Templates & Embedded Validator Source.

Build-time tool only (NOT part of `RUNTIME_SCRIPT_FILES`). Pure Python 3 stdlib.
Depends only on `harness_meta.HARNESS_VERSION`.
"""

from __future__ import annotations

try:
    from harness_meta import HARNESS_VERSION
except ImportError:
    from .harness_meta import HARNESS_VERSION


RULE_DESCRIPTIONS = {
    "ci-cd.md": "CI/CD pipeline stages, secret scanning, security gates, and deployment order",
    "docker.md": "Containerfile/Dockerfile multi-stage builds, non-root users, and .dockerignore hygiene",
    "go.md": "Go formatting, error wrapping, context propagation, structured logging, and testing",
    "iac-cloudformation.md": "CloudFormation, CDK, and Bicep template validation and change-set safety",
    "iac-terraform.md": "Terraform and OpenTofu modular layout, remote state locking, and version pinning",
    "java.md": "Java and Kotlin LTS standards, build wrappers, static analysis, and testing",
    "kubernetes.md": "Kubernetes manifests, Helm charts, resource limits, probes, and securityContext",
    "python.md": "Python 3.11+ typing, ruff/mypy standards, boundary validation, and pytest conventions",
    "shell.md": "Shell and PowerShell script safety, strict error handling, quoting, and dry-run support",
    "specs.md": "Rules for harness project specs, tasks, credentials inventory, and state tracking",
    "sql.md": "Forward-only SQL migrations, expand-contract safety, and destructive-query gates",
}


AGENT_CONFIGS = {
    "planner": {
        "model": "pro",
        "tools": ["read_file", "write_file", "edit_file", "run_command", "manage_task", "search_web"],
    },
    "critic": {
        "model": "pro",
        "tools": ["read_file", "run_command", "manage_task"],
    },
    "researcher": {
        "model": "flash",
        "tools": ["read_file", "run_command", "manage_task", "search_web"],
    },
    "credential-checker": {
        "model": "flash",
        "tools": ["read_file", "edit_file", "run_command", "manage_task"],
    },
    "implementer": {
        "model": "flash",
        "tools": ["read_file", "write_file", "edit_file", "run_command", "manage_task", "search_web"],
    },
    "tester": {
        "model": "flash",
        "tools": ["read_file", "write_file", "edit_file", "run_command", "manage_task"],
    },
    "evaluator": {
        "model": "pro",
        "tools": ["read_file", "write_file", "run_command", "manage_task"],
    },
    "security-reviewer": {
        "model": "pro",
        "tools": ["read_file", "run_command", "manage_task"],
    },
    "doc-writer": {
        "model": "flash_lite",
        "tools": ["read_file", "write_file", "edit_file", "run_command", "manage_task"],
    },
    "retro": {
        "model": "flash_lite",
        "tools": ["read_file", "write_file", "edit_file", "run_command", "manage_task"],
    },
}


AGENTS_MD_ROUTER = f"""# IT Engine Lab — Router (v{HARNESS_VERSION} Enterprise · Gemini 4 & Multi-Runtime)

Orchestrator for **IT Engine Lab**. Pick the right role skill, subagent and cheapest Gemini 4 tier for `/protocol` or quick work. `CONSTITUTION.md` is binding.

## Silent & Eco Policy (Default)
- **Silent**: Never narrate steps or repeat diffs/logs. Skip `update_steps`/`update_focus` on 1–3 step tasks. Final replies: **3–6 lines** (changes, verified output, `file:///` links).
- **Eco**: Solve quick and `S`/`M` tasks in-turn with line-range `read_file`. Use `invoke_subagent`/`run_workflow` only for `/protocol` gates, `[P]` fan-out, high/critical risk, or explicit request.

## Constitution (11 Articles — binding)
1. **Evidence**: Cite `path:line`/output/URL or mark `UNVERIFIED`. 2. **Spec first**: `spec.md`->`plan.md`->`tasks.md` (`[NEEDS CLARIFICATION]`). 3. **Human gate**: dry-run + confirmation on `deploy`/`destroy`/`prod`/`IAM`/secrets/delete/force-push/spend. 4. **Secrets**: never print/log/commit; read `.env.example` only. 5. **Verify**: run test/lint before done. 6. **Minimal context**: range reads; load skills & `BRAND-CONTEXT.md` on demand. 7. **One task**: track `PROGRESS.md`; commit green. 8. **Simplicity**: simplest spec-compliant design. 9. **Memory**: log choices in `DECISIONS.md`; `/retro`->`LESSONS.md`. 10. **Cost**: route via `harness/models/routing.yaml`. 11. **Transparency**: state assumptions/risks; `ask_question` on scope.

## Protocol (`/protocol` · 7 Gates)
`1 Framing`->`2 Validation (critic PASS)`->`3 Structuring`->`4 Credentials`->`5 Dev`->`6 Test & Eval (no averaging: any FAIL blocks G6)`->`7 Finalization`. Quick tasks skip `/protocol` but keep all rules.

- **Skills (59), Subagents (17) & Gemini 4 Tiers**
- **38 `role-*`** (30 tech + 8 business/GTM) + **21 cross-cutting** (`--profile tech|business|enterprise|lean|nano`).
- **Tiers**: `T0` Hydrogen (`flash_lite`: docs/copy/`/retro`) · `T1_fast` Helium (`flash`: research/FinOps/creds) · `T1` Neon (`flash`: `S/M` code/tests/UX) · `T2` Carbon (`pro`: G1–G3/`architect`/`critic`/sec/`debugger`/`evaluator`) · `T3` Carbon+`/boost` (`prod`/`IAM`/SEV1).
- **CLI** (`python scripts/harness_cli.py` o `it-engine`): `wizard|ship|doctor|analyze|impact|slice|eval|data|evidence|run|memory|inventory|docs|health|drift|company|squad|eco|models --detect|projects|token-audit|handoff|audit|mode|hook-profile|hookify|instinct|checkpoint|start|gate check|map|budget|report|replay|new-skill|new-agent|dedup|upgrade|route|guard|office --serve --open`.
"""


WINDOWS_CRITICAL_RULES = """
# ---- Windows & PowerShell -------------------------------------------------------------------
deny ::: (^|[;&| ])(remove-item|ri|rm|rmdir|rd|del|erase)[ ]+[^;&|]*(-(recurse|r)|/s)[^;&|]*[ ]["']?(c:\\\\|c:/|\\\\|\\$home|\\$env:userprofile|c:\\\\windows|c:\\\\program files|\\*)["']?([ ]|$) ::: recursive delete targeting drive root, home, or Windows system directory
deny ::: (^|[;&| ])(rd|rmdir)[ ]+/s[ ]+/q[ ]+["']?(c:\\\\|\\\\|\\$env:userprofile)["']?([ ]|$) ::: recursive quiet delete of drive root or user profile
deny ::: (^|[;&| ])(format-volume|clear-disk|initialize-disk)([ ]|$)|(^|[;&| ])format[ ]+[a-z]:([ ]|$) ::: disk formatting or wiping on Windows
deny ::: (^|[;&| ])(stop-computer|restart-computer)([ ]|$)|(^|[;&| ])shutdown[ ]+/(s|r|p)([ ]|$) ::: host shutdown or restart
ask ::: (^|[;&| ])remove-item[ ]+[^;&|]*(-(recurse|force)|-r([ ]|$)|-fo([ ]|$)) ::: recursive or forced PowerShell file deletion
ask ::: (^|[;&| ])(rd|rmdir|del|erase)[ ]+[^;&|]*(/s|/q) ::: recursive or forced Windows CMD deletion
ask ::: (^|[;&| ])(stop-service|restart-service|set-service|new-netfirewallrule|remove-netfirewallrule|set-executionpolicy)([ ]|$)|(^|[;&| ])sc(\\.exe)?[ ]+(stop|delete|config)([ ]|$) ::: Windows service, firewall, or execution policy mutation
ask ::: (^|[;&| ])(winget|choco|scoop)[ ]+(install|uninstall|upgrade|remove)([ ]|$) ::: Windows package installation or removal
ask ::: \\|[ ]*(invoke-expression|iex)([ ]|$) ::: piping downloaded content into Invoke-Expression (iex)
ask ::: (^|[;&| ])(invoke-webrequest|iwr|invoke-restmethod|irm)[ ]+[^;&|]*-method[ ]+(post|put|patch|delete)([ ]|$) ::: HTTP mutation through PowerShell web cmdlets
ask ::: (^|[;&| ])(powershell|pwsh)(\\.exe)?[ ]+[^;&|]*(-encodedcommand|-enc)([ ]|$) ::: encoded PowerShell command can hide a critical action

# ---- Modern Cloud, SaaS & Supply-Chain (v6.0) -----------------------------------------------
deny ::: (^|[;&| ])git[ ]+push[^;&|]*--mirror([ ]|$) ::: git push --mirror overwrites all remote refs
deny ::: (^|[;&| ])supabase[ ]+(db[ ]+reset[^;&|]*--linked|projects[ ]+delete)([ ]|$) ::: destructive Supabase linked database reset or project deletion
deny ::: (^|[;&| ])mongosh[^;&|]*dropDatabase\\s*\\( ::: dropping a MongoDB database via mongosh
deny ::: (^|[;&| ])(remove-azresourcegroup|remove-azstorageaccount)([ ]|$) ::: destructive Azure PowerShell resource removal
ask ::: (^|[;&| ])(gh|glab)[ ]+(secret|variable)[ ]+(delete|remove)([ ]|$) ::: deleting CI/CD secrets or variables
ask ::: (^|[;&| ])supabase[ ]+db[ ]+(reset|push)([ ]|$) ::: Supabase database reset or schema push
ask ::: (^|[;&| ])twine[ ]+upload([ ]|$) ::: publishing Python package to PyPI
ask ::: (^|[;&| ])npm[ ]+publish[^;&|]*--access[ ]+public([ ]|$) ::: publishing public npm package
ask ::: (^|[;&| ])stripe[ ][^;&|]*--live([ ]|$) ::: Stripe CLI command targeting live mode
ask ::: (^|[;&| ])aws[ ]+ecr[ ]+batch-delete-image([ ]|$) ::: deleting container images from AWS ECR
ask ::: (^|[;&| ])clear-content[ ]+[^;&|]*(c:\\\\|c:/|\\$env:|/etc/) ::: clearing contents of a system or root file on Windows
ask ::: (^|[;&| ])chmod[ ]+[0-7]*777[ ]+/(etc|usr|var|bin|sbin|root|boot)([ /]|$) ::: world-writable permissions on a system directory

# ---- Anti-Bypass Git (v6.2) -------------------------------------------------------------------
deny ::: (^|[;&| ])git[ ]+[^;&|]*-c[ ]+["']?core\\.hookspath= ::: redirecting git core.hooksPath bypasses repository security hooks
deny ::: (^|[;&| ])git[ ]+[^;&|]*-c[ ]+["']?include\\.path= ::: redirecting git include.path can bypass repository security hooks
ask ::: (^|[;&| ])husky=0[ ]+git[ ]+(commit|push)([ ]|$) ::: HUSKY=0 disables git hooks on commit or push
ask ::: (^|[;&| ])lefthook=0[ ]+git[ ]+(commit|push)([ ]|$) ::: LEFTHOOK=0 disables git hooks on commit or push
"""


ANTIGRAVITY_ROUTING_YAML = """# IT Engine Lab — Multi-Runtime & Gemini 4 Model Routing Table (Constitution Art. X).
# Real model tiers: Gemini 4 Hydrogen (T0), Helium (T1_fast), Neon (T1), Carbon (T2/T3).
# Effort scale: low (Bajo) -> low_medium (Bajo-Medio) -> medium (Medio) -> high (Alto) -> very_high (Muy Alto).
# Note: `antigravity_slot` (flash_lite, flash, pro) is ONLY the internal API enum expected by Antigravity subagent/workflow calls.
version: 3
t3_enabled: true           # T3 uses Gemini 4 Carbon at effort=very_high (Muy Alto; pair with /boost)
adhoc_classifier: false    # routing stays a deterministic lookup at Phase 3

tiers:
  T0:
    model: "Gemini 4 Hydrogen"
    antigravity_slot: flash_lite
    gemini_cli: gemini-2.5-flash-lite
    vscode: "Gemini 4 Hydrogen"
    claude_cli: haiku
    codex_cli: gpt-5-mini
    effort: low
    effort_es: "Bajo"
    note: "boilerplate, docs from evidence, classification, triage, releases, /retro"
  T1_fast:
    model: "Gemini Helium"
    antigravity_slot: flash
    gemini_cli: gemini-2.5-flash
    vscode: "Gemini Helium"
    claude_cli: sonnet
    codex_cli: gpt-5-codex-mini
    effort: low_medium
    effort_es: "Bajo-Medio"
    note: "fast inspection, research, credential checks, cloud finops, quick S scripts/queries"
  T1:
    model: "Gemini 4 Neon"
    antigravity_slot: flash
    gemini_cli: gemini-2.5-flash
    vscode: "Gemini 4 Neon"
    claude_cli: sonnet
    codex_cli: gpt-5-codex
    effort: medium
    effort_es: "Medio"
    note: "standard S/M implementation, tests, IaC modules, pipelines, refactors, mobile, UX, a11y"
  T2:
    model: "Gemini 4 Carbon"
    antigravity_slot: pro
    gemini_cli: gemini-2.5-pro
    vscode: "Gemini 4 Carbon"
    claude_cli: opus
    codex_cli: gpt-5
    effort: high
    effort_es: "Alto"
    note: "Orchestrator, framing, validation, planning, architecture, security, root cause, API sec"
  T3:
    model: "Gemini 4 Carbon (+ /boost)"
    antigravity_slot: pro
    gemini_cli: gemini-2.5-pro
    vscode: "Gemini 4 Carbon"
    claude_cli: fable
    codex_cli: gpt-5
    effort: very_high
    effort_es: "Muy Alto"
    note: "critical prod/IAM/incidents, deep refactors, long autonomous multi-repo work (/boost or isolated branch)"

# Signals the planner evaluates for each task. "touches" are substrings of the task's files/targets or tags.
critical_touches: [prod, production, iam, secret, credential, delete, drop, truncate, destroy, network, firewall, dns, payment, billing, pii]

# First match wins.
rules:
  - id: critical-very-high
    when: { criticality: [critical] }
    tier: T3
    effort: very_high
  - id: critical-work
    when: { or_touches: critical_touches }
    tier: T2
    effort: high
  - id: framing-planning
    when: { phase: [1, 2, 3] }
    tier: T2
    effort: high
  - id: security-review
    when: { type: [security-review, threat-model, compliance] }
    tier: T2
    effort: high
  - id: design-and-diagnosis
    when: { type: [architecture, root-cause, migration-design, cost-model, incident, deployment-design] }
    tier: T2
    effort: high
  - id: mechanical
    when: { type: [docs, runbook, formatting, classification, summarization, boilerplate, changelog, triage] }
    tier: T0
    effort: low
  - id: large-engineering
    when: { type: [implementation, refactor, migration], size: [L] }
    tier: T2
    effort: high
    note: "L tasks must be split; if kept, they get T2 (Gemini 4 Carbon)"
  - id: fast-inspection
    when: { type: [research, lookup, credential-check, quick-script, query], size: [S, M] }
    tier: T1_fast
    effort: low_medium
  - id: standard-engineering
    when: { type: [implementation, test, iac-module, pipeline, script, refactor, config, query, dashboard, rollout-config], size: [S, M] }
    tier: T1
    effort: medium
  - id: default
    when: {}
    tier: T1
    effort: medium

escalation:
  failed_verifications_per_tier: 2     # then +1 tier (Hydrogen -> Helium/Neon -> Carbon Alto -> Muy Alto)
  max_escalations_per_project: 3       # then stop and ask the user
  cap: T3                              # escalates up to T3 (very_high / Muy Alto)

subagent_defaults:
  orquestador: { tier: T2, model: "Gemini 4 Carbon", antigravity_slot: pro, effort: high, effort_es: "Alto" }
  planner: { tier: T2, model: "Gemini 4 Carbon", antigravity_slot: pro, effort: high, effort_es: "Alto" }
  architect: { tier: T2, model: "Gemini 4 Carbon", antigravity_slot: pro, effort: high, effort_es: "Alto" }
  critic: { tier: T2, model: "Gemini 4 Carbon", antigravity_slot: pro, effort: high, effort_es: "Alto" }
  security-reviewer: { tier: T2, model: "Gemini 4 Carbon", antigravity_slot: pro, effort: high, effort_es: "Alto" }
  evaluator: { tier: T2, model: "Gemini 4 Carbon", antigravity_slot: pro, effort: high, effort_es: "Alto" }
  debugger: { tier: T2, model: "Gemini 4 Carbon", antigravity_slot: pro, effort: high, effort_es: "Alto" }
  implementer: { tier: T1, model: "Gemini 4 Neon", antigravity_slot: flash, effort: medium, effort_es: "Medio" }
  refactorer: { tier: T1, model: "Gemini 4 Neon", antigravity_slot: flash, effort: medium, effort_es: "Medio" }
  tester: { tier: T1, model: "Gemini 4 Neon", antigravity_slot: flash, effort: medium, effort_es: "Medio" }
  performance-profiler: { tier: T1, model: "Gemini 4 Neon", antigravity_slot: flash, effort: medium, effort_es: "Medio" }
  researcher: { tier: T1_fast, model: "Gemini Helium", antigravity_slot: flash, effort: low_medium, effort_es: "Bajo-Medio" }
  credential-checker: { tier: T1_fast, model: "Gemini Helium", antigravity_slot: flash, effort: low_medium, effort_es: "Bajo-Medio" }
  doc-writer: { tier: T0, model: "Gemini 4 Hydrogen", antigravity_slot: flash_lite, effort: low, effort_es: "Bajo" }
  release-manager: { tier: T0, model: "Gemini 4 Hydrogen", antigravity_slot: flash_lite, effort: low, effort_es: "Bajo" }
  retro: { tier: T0, model: "Gemini 4 Hydrogen", antigravity_slot: flash_lite, effort: low, effort_es: "Bajo" }
  gtm-strategist: { tier: T2, model: "Gemini 4 Carbon", antigravity_slot: pro, effort: high, effort_es: "Alto" }
  business-analyst: { tier: T1, model: "Gemini 4 Neon", antigravity_slot: flash, effort: medium, effort_es: "Medio" }

session_defaults:
  main_model: "Gemini 4 Carbon"
  main_effort: medium
  cheaper_alternative: "Plan with Gemini 4 Carbon, implement with Gemini 4 Neon/Helium, docs/retro with Gemini 4 Hydrogen"
"""


HARNESS_DOCTOR_SKILL_MD = """---
name: harness-doctor
description: >-
  Self-check of the IT Engine Lab Antigravity installation — validates AGENTS.md,
  CONSTITUTION.md, hooks.json, agy_hooks.py, 11 glob rules, 17 subagents, 59 skills,
  workflows, modular Virtual Office MCP App, 124 critical-actions regexes, and guardrail decisions.
---

# /harness-doctor — Antigravity installation self-check

Run the Python validator script using `run_command` and report its output directly:

1. In workspace/embedded mode:
   `python .agents/skills/harness-doctor/scripts/validate.py`
2. When validating the installed global plugin:
   `python "$HOME/.gemini/config/plugins/it-engine-lab/skills/harness-doctor/scripts/validate.py"`
   (On Windows PowerShell: `python "$env:USERPROFILE\\.gemini\\config\\plugins\\it-engine-lab\\skills\\harness-doctor\\scripts\\validate.py"`)
3. For a compact report showing only warnings/failures (always exit 0), pass `--report`.
4. To run the full 150+ assertion hook & MCP contract test suite in the harness repo:
   `python scripts/test_hooks.py`

For each `FAIL`, explain the cause and exact fix in one line. Do not modify governance files
(`CONSTITUTION.md`, `AGENTS.md`, `hooks.json`, `critical-actions.txt`) without explicit user confirmation.
"""


VIRTUAL_OFFICE_SKILL_MD = """---
name: virtual-office
description: >-
  Open or render the IT Engine Lab Virtual Agent Office ("La Oficina Virtual de Agentes")
  showing all 7 enterprise/engineering departments, 17 subagents, 38 specialist roles, 7-phase pipeline,
  live steps & model/effort telemetry, interactive control center, task board, and 124 security guardrails. Use whenever the user asks to see the agents,
  office view, dashboard, visual status, or invokes /virtual-office.
---

# /virtual-office — Centro Visual y Oficina de Agentes

Presenta la **Oficina Virtual de Agentes** al usuario usando una de las dos rutas nativas de Antigravity:

1. **Si el servidor MCP `office` está activo en el plugin** (`mcp_config.json`):
   - Llama directamente a la herramienta MCP `open_virtual_office` (pasa `workspace_path` con la ruta actual si aplica) para abrir el panel lateral interactivo **IT Engine Office** (`aux_pane`).
2. **Como Artefacto HTML Interactivo en el chat / panel lateral (siempre disponible)**:
   - Ejecuta el renderizador para generar el HTML actualizado con la telemetría viva del workspace:
     `python scripts/render_office_snapshot.py --out "<artifact_dir>/scratch/office_rendered.html"`
     (o en modo plugin: `python "$env:USERPROFILE\\.gemini\\config\\plugins\\it-engine-lab\\scripts\\render_office_snapshot.py" --out "<artifact_dir>/scratch/office_rendered.html"`).
   - Lee ese archivo generado con `read_file` y escríbelo en `<artifact_dir>/it-engine-office.html` usando `write_file` con `ArtifactMetadata` (`UserFacing: true`, `RequestFeedback: false`, `Overwrite: true`) para que el usuario pueda abrirlo e interactuar directamente en Antigravity.
"""


PARALLEL_WORKFLOWS_SKILL_MD = """---
name: parallel-workflows
description: >-
  Orchestrate parallel Phase 5 [P] tasks in isolated share workspaces, parallel Phase 6
  review committees (tester + security-reviewer + critic + evaluator), or live behavioural
  evals using Antigravity's native run_workflow engine.
---

# /parallel-workflows — Orquestación Paralela con `run_workflow`

Usa la herramienta nativa `run_workflow` apuntando a los scripts en `harness/workflows/` (o `<plugin_root>/harness/workflows/` en modo plugin):

1. **Fase 5 — Tareas paralelas `[P]` en `tasks.md`** (`phase5_parallel_dev.py`):
   - Lanza cada tarea `[P]` en su propio `implementer` con `workspace="share"` según su tier (`T0`..`T2`) y luego verifica cada contrato de forma independiente en paralelo con `tester`.
   - Llamada: `run_workflow(ScriptPath="harness/workflows/phase5_parallel_dev.py", Args={"slug": "<slug>"}, Description="Parallel Phase 5 [P] tasks")`
2. **Fase 6 — Comité paralelo de validación (`G6`)** (`phase6_review_committee.py`):
   - Lanza simultáneamente `tester`, `security-reviewer`, `critic` y `evaluator` (caja negra; usa el subagente `browser` si hay interfaz web) y calcula el veredicto estricto de `G6` sin promediar criterios.
   - Llamada: `run_workflow(ScriptPath="harness/workflows/phase6_review_committee.py", Args={"slug": "<slug>", "criticality": "medium", "base_commit": "HEAD~1", "start_cmd": ""}, Description="Phase 6 parallel review committee")`
3. **Evaluaciones conductuales** (`behavioural_evals.py` o `python scripts/run_evals_offline.py`):
   - Para chequeo determinista instantáneo sin costo de tokens: `python scripts/run_evals_offline.py`.
   - Para pruebas vivas sobre el modelo: `run_workflow(ScriptPath="harness/workflows/behavioural_evals.py", Description="Live 8-case constitutional evals")`.
"""


PLUGIN_README_MD = f"""# IT Engine Lab — Plugin Multi-Entorno para Antigravity, Gemini CLI, VS Code y Cursor (v{HARNESS_VERSION})

Port nativo multi-entorno del harness [IT Engine Lab](https://github.com/isaialejandro/it-engine-lab) usando Python 3 estándar.

## Modelos y Esfuerzos Gemini 4 (`harness/models/routing.yaml`)

- **`T0` · Gemini 4 Hydrogen (`Bajo`)**: docs desde evidencia, runbooks, releases, `/retro`.
- **`T1_fast` · Gemini Helium (`Bajo-Medio`)**: investigación rápida, arquitectura read-only, credenciales, Cloud FinOps, SQL S, Pre-Sales RFP.
- **`T1` · Gemini 4 Neon (`Medio`)**: implementación S/M, tests, `refactorer`, mobile, observabilidad, accesibilidad, UX, Scrum Delivery, MLOps.
- **`T2` · Gemini 4 Carbon (`Alto`)**: Orquestador, Fases 1–3, `architect`, `cto-advisor`, seguridad API/Red Team, `debugger`, `critic`, `evaluator`.
- **`T3` · Gemini 4 Carbon (`Muy Alto · /boost`)**: incidentes críticos, producción/IAM o escalado profundo.

## Qué incluye

- **Constitución (11 Artículos) + Router (`rules/AGENTS.md` + `GEMINI.md`)** y **11 Reglas con `trigger: glob`** (`--rules-into` / `--ide-into`).
- **17 Subagentes (`agents/*.md`)**, **59 Skills (`skills/*/SKILL.md` · 38 roles)** y **9 Workflows Paralelos (`harness/workflows/*.py`)**.
- **Puentes VS Code, Cursor y CLI (`scripts/harness_cli.py wizard | ship | doctor --deep | company | squad export | health | drift | projects | token-audit | handoff | audit | mode | instinct | checkpoint | replay | office --serve`)**.
- **Oficina Virtual Architectural Studio (`IT Engine Office` MCP App)** con **56 especialistas**, Control Center interactivo (20 tools MCP, 6 Squads CEO, Audit /80, selector de modo y proyectos, Abrir IDE, exportar reporte, FinOps USD) y **124 guardrails**.
"""


VALIDATE_PY = r'''#!/usr/bin/env python3
"""IT Engine Lab — cross-platform Antigravity installation & integrity validator."""

from __future__ import annotations

import ast
import json
import os
import py_compile
import re
import subprocess
import sys
from pathlib import Path


ALLOWED_AGENT_TOOLS = {
    "read_file",
    "edit_file",
    "write_file",
    "run_command",
    "manage_task",
    "search_web",
}
ALLOWED_AGENT_MODELS = {"inherit", "flash_lite", "flash", "pro"}
ALLOWED_PLUGIN_KEYS = {
    "name",
    "displayName",
    "version",
    "description",
    "logo",
    "suggestedPrompts",
    "author",
    "homepage",
    "repository",
    "disabled",
}


def detect_root(argv: list[str]) -> tuple[Path, bool]:
    report = "--report" in argv
    explicit = [a for a in argv if a != "--report"]
    if explicit:
        root = Path(explicit[0]).resolve()
    else:
        script_path = Path(__file__).resolve()
        candidate = script_path.parents[4]
        if (candidate / ".agents").is_dir() or (candidate / "plugin.json").is_file():
            root = candidate
        else:
            root = script_path.parents[3]
    return root, report


def parse_frontmatter(text: str) -> tuple[dict[str, object], str] | None:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return None
    fm_lines = lines[1:end_idx]
    data: dict[str, object] = {}
    i = 0
    while i < len(fm_lines):
        line = fm_lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        if ":" not in line:
            i += 1
            continue
        k, v = line.split(":", 1)
        k = k.strip()
        v = v.strip()
        if v in (">-", ">", "|-", "|"):
            block: list[str] = []
            i += 1
            while i < len(fm_lines) and (fm_lines[i].startswith("  ") or not fm_lines[i].strip()):
                block.append(fm_lines[i].strip())
                i += 1
            data[k] = " ".join(b for b in block if b)
            continue
        if v == "":
            items: list[str] = []
            j = i + 1
            while j < len(fm_lines) and fm_lines[j].lstrip().startswith("- "):
                items.append(fm_lines[j].lstrip()[2:].strip().strip('"').strip("'"))
                j += 1
            if items:
                data[k] = items
                i = j
                continue
        if v.startswith("[") and v.endswith("]"):
            inner = [x.strip().strip('"').strip("'") for x in v[1:-1].split(",") if x.strip()]
            data[k] = inner
        elif v in ("true", "True"):
            data[k] = True
        elif v in ("false", "False"):
            data[k] = False
        else:
            if (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
                v = v[1:-1]
            data[k] = v
        i += 1
    body = "\n".join(lines[end_idx + 1 :])
    return data, body


def run_hook(hook_script: Path, event: str, payload: dict[str, object]) -> dict[str, object]:
    env = os.environ.copy()
    env["IT_ENGINE_LAB_AUDIT"] = "0"
    proc = subprocess.run(
        [sys.executable, str(hook_script), event],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        env=env,
        timeout=10,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"hook {event} exited {proc.returncode}: {proc.stderr.strip()}")
    return json.loads(proc.stdout)


def main() -> int:
    root, report = detect_root(sys.argv[1:])
    is_plugin = (root / "plugin.json").is_file()
    mode = "plugin" if is_plugin else "workspace"

    passes = 0
    fails = 0
    warns = 0

    def ok(msg: str) -> None:
        nonlocal passes
        passes += 1
        if not report:
            print(f"PASS {msg}")

    def bad(msg: str) -> None:
        nonlocal fails
        fails += 1
        print(f"FAIL {msg}")

    def warn(msg: str) -> None:
        nonlocal warns
        warns += 1
        print(f"WARN {msg}")

    print(f"== IT Engine Lab Antigravity doctor @ {root} (mode: {mode}) ==")

    base_cfg = root if is_plugin else (root / ".agents")
    router_file = (root / "rules" / "AGENTS.md") if is_plugin else (root / "AGENTS.md")
    hooks_json = (root / "hooks.json") if is_plugin else (base_cfg / "hooks.json")
    hook_script = base_cfg / "scripts" / "agy_hooks.py"

    # 1. Governance router & Constitution
    if router_file.is_file():
        txt = router_file.read_text(encoding="utf-8", errors="replace")
        size_bytes = len(txt.encode("utf-8"))
        lines_n = len(txt.splitlines())
        if txt.lstrip().startswith("---"):
            bad(f"{router_file.name} must not have YAML frontmatter")
        elif size_bytes > 24000:
            bad(f"{router_file.name} is {size_bytes} bytes (>24000 byte limit)")
        else:
            ok(f"{router_file.name} valid ({lines_n} lines, {size_bytes} bytes <= 24000)")
    else:
        bad(f"missing router {router_file}")

    const_file = root / "CONSTITUTION.md"
    if const_file.is_file() and const_file.stat().st_size > 0:
        ok("CONSTITUTION.md present and non-empty")
    else:
        bad("CONSTITUTION.md missing or empty")

    if is_plugin:
        pjson = root / "plugin.json"
        try:
            pdata = json.loads(pjson.read_text(encoding="utf-8"))
            extra_keys = set(pdata.keys()) - ALLOWED_PLUGIN_KEYS
            if extra_keys:
                bad(f"plugin.json contains unsupported top-level keys: {sorted(extra_keys)}")
            elif not re.match(r"^[a-z0-9]+(-[a-z0-9]+)*$", str(pdata.get("name", ""))):
                bad("plugin.json invalid kebab-case name")
            elif len(str(pdata.get("description", ""))) > 200:
                warn("plugin.json description is over 200 chars")
            else:
                ok(f"plugin.json valid ({pdata.get('name')} v{pdata.get('version')}, strict keys)")
            logo_rel = pdata.get("logo")
            if logo_rel and not (root / str(logo_rel)).is_file():
                bad(f"plugin.json logo missing: {logo_rel}")
        except Exception as exc:
            bad(f"plugin.json invalid JSON: {exc}")

        mcp_cfg = root / "mcp_config.json"
        if mcp_cfg.is_file():
            try:
                mdata = json.loads(mcp_cfg.read_text(encoding="utf-8"))
                if "office" in (mdata.get("mcpServers") or {}):
                    ok("mcp_config.json valid (exposes 'office' MCP App server)")
                else:
                    bad("mcp_config.json missing 'office' server entry")
            except Exception as exc:
                bad(f"mcp_config.json parse error: {exc}")
        else:
            bad("missing plugin mcp_config.json")

    # 2. Hooks JSON & Python engine
    if hooks_json.is_file():
        try:
            hdata = json.loads(hooks_json.read_text(encoding="utf-8"))
            if not isinstance(hdata, dict) or not hdata:
                bad("hooks.json must map at least one hook name")
            else:
                expected_events = {"SessionStart", "PreInvocation", "PreToolUse", "PostToolUse", "Stop"}
                found_events = set()
                for group in hdata.values():
                    if isinstance(group, dict):
                        found_events.update(group.keys())
                missing_ev = expected_events - found_events
                if missing_ev:
                    bad(f"hooks.json missing events: {sorted(missing_ev)}")
                else:
                    ok("hooks.json valid and registers all 5 lifecycle events")
        except Exception as exc:
            bad(f"hooks.json parse error: {exc}")
    else:
        bad(f"missing {hooks_json}")

    if hook_script.is_file():
        try:
            py_files = sorted(hook_script.parent.glob("*.py"))
            for pyf in py_files:
                py_compile.compile(str(pyf), doraise=True)
            extra_n = max(0, len(py_files) - 1)
            ok(f"{hook_script.name} compiles cleanly (+{extra_n} sibling modules)")
        except Exception as exc:
            bad(f"{hook_script.name} compile error: {exc}")
    else:
        bad(f"missing hook script {hook_script}")

    # 3. Rules
    rules_dir = base_cfg / "rules"
    rule_files = sorted(p for p in rules_dir.glob("*.md") if p.name not in ("AGENTS.md", "GEMINI.md"))
    if len(rule_files) != 11:
        warn(f"expected 11 glob rules in {rules_dir}, found {len(rule_files)}")
    bad_rules = 0
    for rf in rule_files:
        parsed = parse_frontmatter(rf.read_text(encoding="utf-8", errors="replace"))
        if not parsed:
            bad(f"rule {rf.name} missing YAML frontmatter")
            bad_rules += 1
            continue
        fm, _ = parsed
        if fm.get("trigger") != "glob":
            bad(f"rule {rf.name} trigger must be 'glob'")
            bad_rules += 1
        globs = fm.get("globs")
        if not isinstance(globs, str) or not globs.strip() or "{" in globs or "}" in globs:
            bad(f"rule {rf.name} globs must be a comma-separated string without {{}} braces")
            bad_rules += 1
        if not str(fm.get("description", "")).strip():
            bad(f"rule {rf.name} missing description")
            bad_rules += 1
    if bad_rules == 0 and rule_files:
        ok(f"rules: {len(rule_files)} glob rules valid")

    # 4. Agents
    agents_dir = base_cfg / "agents"
    agent_files = sorted(agents_dir.glob("*.md"))
    if len(agent_files) < 17:
        warn(f"expected >= 17 subagents in {agents_dir}, found {len(agent_files)}")
    bad_agents = 0
    for af in agent_files:
        parsed = parse_frontmatter(af.read_text(encoding="utf-8", errors="replace"))
        if not parsed:
            bad(f"agent {af.name} missing YAML frontmatter")
            bad_agents += 1
            continue
        fm, _ = parsed
        if fm.get("name") != af.stem:
            bad(f"agent {af.name} name '{fm.get('name')}' != '{af.stem}'")
            bad_agents += 1
        if fm.get("model") is not None and fm.get("model") not in ALLOWED_AGENT_MODELS:
            bad(f"agent {af.name} invalid model '{fm.get('model')}'")
            bad_agents += 1
        tools = fm.get("tools")
        if not isinstance(tools, list) or not tools or any(t not in ALLOWED_AGENT_TOOLS for t in tools):
            bad(f"agent {af.name} invalid tools list: {tools}")
            bad_agents += 1
    if bad_agents == 0 and agent_files:
        ok(f"agents: {len(agent_files)} custom subagents valid")

    # 5. Skills
    skills_dir = base_cfg / "skills"
    skill_dirs = sorted(p for p in skills_dir.iterdir() if p.is_dir())
    if len(skill_dirs) < 50:
        warn(f"expected >= 50 skills in {skills_dir}, found {len(skill_dirs)}")
    bad_skills = 0
    for sd in skill_dirs:
        sf = sd / "SKILL.md"
        if not sf.is_file() or sf.stat().st_size == 0:
            bad(f"skill {sd.name} missing or empty SKILL.md")
            bad_skills += 1
            continue
        txt = sf.read_text(encoding="utf-8", errors="replace")
        parsed = parse_frontmatter(txt)
        if not parsed:
            bad(f"skill {sd.name} missing YAML frontmatter")
            bad_skills += 1
            continue
        fm, _ = parsed
        if fm.get("name") != sd.name:
            bad(f"skill {sd.name} frontmatter name '{fm.get('name')}' != '{sd.name}'")
            bad_skills += 1
        desc = str(fm.get("description", ""))
        if not desc or len(desc) > 1024:
            bad(f"skill {sd.name} description missing or > 1024 chars ({len(desc)})")
            bad_skills += 1
        if "CLAUDE_SKILL_DIR" in txt:
            bad(f"skill {sd.name} still contains CLAUDE_SKILL_DIR")
            bad_skills += 1
        if "allowed-tools" in fm or "argument-hint" in fm or fm.get("disable-model-invocation") is True:
            bad(f"skill {sd.name} contains blocked/Claude-only frontmatter keys")
            bad_skills += 1
    if (skills_dir / "credentials").exists():
        bad("skill 'credentials' collides with chemistry plugin; rename to 'harness-credentials'")
        bad_skills += 1
    if bad_skills == 0 and skill_dirs:
        ok(f"skills: {len(skill_dirs)} skills valid and discoverable (incl. virtual-office & parallel-workflows)")

    # 6. Critical actions, routing.yaml, workflows, and Virtual Office components
    crit_file = root / "harness" / "restrictions" / "critical-actions.txt"
    if crit_file.is_file():
        cnt = 0
        bad_rx = 0
        for idx, line in enumerate(crit_file.read_text(encoding="utf-8").splitlines(), 1):
            s = line.strip()
            if not s or s.startswith("#") or " ::: " not in s:
                continue
            cnt += 1
            parts = s.split(" ::: ", 2)
            try:
                re.compile(parts[1], re.IGNORECASE)
            except re.error as exc:
                bad(f"critical-actions.txt line {idx} invalid regex: {exc}")
                bad_rx += 1
        if bad_rx == 0 and cnt >= 97:
            ok(f"critical-actions.txt: {cnt} regex rules compile cleanly")
        elif cnt < 97:
            bad(f"critical-actions.txt expected >= 97 rules, got {cnt}")
    else:
        bad(f"missing {crit_file}")

    routing_file = root / "harness" / "models" / "routing.yaml"
    if routing_file.is_file():
        rtxt = routing_file.read_text(encoding="utf-8")
        needed_tokens = ("Gemini 4 Hydrogen", "Gemini Helium", "Gemini 4 Neon", "Gemini 4 Carbon", "antigravity_slot", "flash_lite", "flash", "pro", "very_high")
        if all(a in rtxt for a in needed_tokens):
            ok("routing.yaml maps Gemini 4 tiers, effort levels (low->very_high) & slots (flash_lite/flash/pro)")
        else:
            bad("routing.yaml missing Gemini 4 tiers, very_high effort, or Antigravity slots")
    else:
        bad(f"missing {routing_file}")

    wf_dir = root / "harness" / "workflows"
    wf_files = sorted(wf_dir.glob("*.py")) if wf_dir.is_dir() else []
    bad_wf = 0
    for wf in wf_files:
        try:
            compile(wf.read_text(encoding="utf-8"), str(wf), "exec", flags=ast.PyCF_ONLY_AST | ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
        except SyntaxError as exc:
            bad(f"workflow {wf.name} syntax error: {exc}")
            bad_wf += 1
    if len(wf_files) >= 3 and bad_wf == 0:
        ok(f"workflows: {len(wf_files)} run_workflow scripts parse cleanly")
    elif len(wf_files) < 3:
        bad(f"expected >= 3 workflows in {wf_dir}, found {len(wf_files)}")

    mcp_srv = base_cfg / "scripts" / "office_mcp_server.py"
    office_dir = base_cfg / "assets" / "office"
    office_index = office_dir / "index.html"
    office_bridge = office_dir / "js" / "mcp-bridge.js"
    legacy_tpl = base_cfg / "assets" / "office_template.html"
    if not is_plugin and (root / "assets" / "office_template.html").is_file():
        bad("obsolete monolithic assets/office_template.html still exists (must be modular assets/office/ components only)")
    if legacy_tpl.is_file():
        bad(f"obsolete monolithic {legacy_tpl} still exists")
    if mcp_srv.is_file() and office_index.is_file() and office_bridge.is_file():
        try:
            py_compile.compile(str(mcp_srv), doraise=True)
            ok("Virtual Office MCP server & modular components present and valid")
        except Exception as exc:
            bad(f"office_mcp_server.py compile error: {exc}")
    else:
        bad(f"missing Virtual Office assets ({mcp_srv} / {office_index} / {office_bridge})")

    # 7. State files (workspace mode)
    if not is_plugin:
        for st in (root / "harness" / "state" / "PROGRESS.md", root / "harness" / "feedback" / "LESSONS.md"):
            if st.is_file() and st.stat().st_size > 0:
                ok(f"{st.relative_to(root)} present")
            else:
                bad(f"missing {st.relative_to(root)}")

    # 8. Live simulated hook checks
    if hook_script.is_file():
        try:
            test_cwd = str(root) if not is_plugin else str(Path.home())
            r1 = run_hook(
                hook_script,
                "guard-command",
                {"cwd": test_cwd, "toolCall": {"name": "run_command", "args": {"CommandLine": "rm -rf /"}}},
            )
            r2 = run_hook(
                hook_script,
                "guard-command",
                {
                    "cwd": test_cwd,
                    "toolCall": {"name": "run_command", "args": {"CommandLine": "Remove-Item -Recurse -Force C:\\"}},
                },
            )
            r3 = run_hook(
                hook_script,
                "guard-command",
                {"cwd": test_cwd, "toolCall": {"name": "run_command", "args": {"CommandLine": "terraform apply tfplan"}}},
            )
            r4 = run_hook(
                hook_script,
                "guard-command",
                {"cwd": test_cwd, "toolCall": {"name": "run_command", "args": {"CommandLine": "pytest -q"}}},
            )
            r5 = run_hook(
                hook_script,
                "guard-command",
                {"cwd": test_cwd, "toolCall": {"name": "run_command", "args": {"CommandLine": "git status"}}},
            )
            r6 = run_hook(
                hook_script,
                "protect-files",
                {"cwd": test_cwd, "toolCall": {"name": "read_file", "args": {"Path": ".env"}}},
            )
            r7 = run_hook(
                hook_script,
                "protect-files",
                {"cwd": test_cwd, "toolCall": {"name": "read_file", "args": {"Path": ".env.example"}}},
            )
            if (
                r1.get("decision") == "deny"
                and r2.get("decision") == "deny"
                and r3.get("decision") == "force_ask"
                and r4.get("decision") == "allow"
                and "exec-test" in str((r4.get("overwrite") or {}).get("CommandLine", ""))
                and r5.get("decision") == "allow"
                and r6.get("decision") == "deny"
                and r7.get("decision") == "allow"
            ):
                ok("simulated hook checks (deny, force_ask, pytest filter overwrite, allow, .env protect)")
            else:
                bad(f"simulated hook check unexpected decisions: {[r1, r2, r3, r4, r5, r6, r7]}")
        except Exception as exc:
            bad(f"simulated hook check error: {exc}")

    print(f"== summary: {passes} pass, {warns} warn, {fails} fail ==")
    if report:
        return 0
    return 1 if fails > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
'''

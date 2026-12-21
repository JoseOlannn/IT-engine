#!/usr/bin/env python3
"""Builds the native Antigravity + Multi-IDE/CLI Enterprise harness v6.1.0 in the workspace root and plugin/it-engine-lab/
from the cloned upstream repository at ./it-engine-lab/ and local source modules.
"""

from __future__ import annotations

import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from harness_meta import HARNESS_VERSION, RUNTIME_SCRIPT_FILES  # noqa: E402


WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
UPSTREAM = WORKSPACE_ROOT / "it-engine-lab"
PLUGIN_DIR = WORKSPACE_ROOT / "plugin" / "it-engine-lab"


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
- **38 `role-*`** (30 tech + 8 enterprise/GTM/legal/finance) + **21 cross-cutting** (`--profile tech|business|enterprise|lean|nano`).
- **Tiers**: `T0` Hydrogen (`flash_lite`: docs, copy, `/retro`) · `T1_fast` Helium (`flash`: research, FinOps, credentials) · `T1` Neon (`flash`: `S/M` code, tests, UX) · `T2` Carbon (`pro`: Orchestrator, G1–G3, `architect`, `critic`, security, `debugger`, `evaluator`) · `T3` Carbon+`/boost` (critical/`prod`/`IAM`/SEV1).
- **CLI** (`python scripts/harness_cli.py` o `it-engine`): `wizard|ship|doctor|evidence|run|memory|inventory|docs|health|drift|company|squad|eco|models --detect|projects|token-audit|handoff|audit|mode|hook-profile|hookify|instinct|checkpoint|start|gate check|map|budget|report|replay|new-skill|new-agent|dedup|upgrade|route|guard|office --serve --open`.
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


def expand_brace_pattern(pat: str) -> list[str]:
    m = re.search(r"\{([^}]+)\}", pat)
    if not m:
        return [pat]
    opts = [o.strip() for o in m.group(1).split(",") if o.strip()]
    prefix = pat[: m.start()]
    suffix = pat[m.end() :]
    results: list[str] = []
    for opt in opts:
        results.extend(expand_brace_pattern(f"{prefix}{opt}{suffix}"))
    return results


def convert_rule_file(src: Path, dst: Path) -> None:
    text = src.read_text(encoding="utf-8")
    lines = text.splitlines()
    assert lines[0].strip() == "---", f"Missing frontmatter in {src}"
    end_idx = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    fm_lines = lines[1:end_idx]
    body = "\n".join(lines[end_idx + 1 :]).lstrip("\n")

    raw_paths: list[str] = []
    for line in fm_lines:
        s = line.strip()
        if s.startswith("- "):
            raw_paths.append(s[2:].strip().strip('"').strip("'"))

    expanded: list[str] = []
    for p in raw_paths:
        for ep in expand_brace_pattern(p):
            if not ep.startswith("**/") and not ep.startswith("*"):
                ep = "**/" + ep.lstrip("./")
            if ep not in expanded:
                expanded.append(ep)

    if src.name == "shell.md" and "**/*.ps1" not in expanded:
        expanded.append("**/*.ps1")
        body += (
            "\n- PowerShell (`.ps1`): `Set-StrictMode -Version Latest`, `$ErrorActionPreference = 'Stop'`, "
            "validate with `[System.Management.Automation.Language.Parser]::ParseFile(...)` and PSScriptAnalyzer when installed; "
            "never use `Invoke-Expression` (`iex`) on untrusted input.\n"
        )

    globs_str = ", ".join(expanded)
    desc = RULE_DESCRIPTIONS.get(src.name, f"Coding and operational guidelines from {src.name}")
    out = (
        f"---\n"
        f"trigger: glob\n"
        f'description: "{desc}"\n'
        f'globs: "{globs_str}"\n'
        f"---\n\n"
        f"{body.rstrip()}\n"
    )
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(out, encoding="utf-8", newline="\n")


def adapt_text_for_antigravity(text: str, is_skill: bool = False) -> str:
    replacements = [
        (
            "> Harness root (templates, phase files, `routing.yaml`, guardrail documents): `${CLAUDE_SKILL_DIR}/../../..` — the project itself in workspace/embedded mode, the plugin directory in plugin mode. Project artifacts (`harness/state/`, `harness/specs/projects/`, `harness/feedback/LESSONS.md`) always live in the project; `RETRO-TEMPLATE.md` and the other method files live at the harness root.",
            "> Harness root (templates, phase files, `routing.yaml`, guardrail documents): check `harness/` in the current workspace first; if absent (global plugin mode), read from `~/.gemini/config/plugins/it-engine-lab/harness/`. Project artifacts (`harness/state/`, `harness/specs/projects/`, `harness/feedback/LESSONS.md`) always live in the active project.",
        ),
        (
            "Harness root (phase files, templates, `routing.yaml`, guardrail documents): `${CLAUDE_SKILL_DIR}/../../..`\n— the project itself in workspace/embedded mode, the plugin directory in plugin mode.",
            "Harness root (phase files, templates, `routing.yaml`, guardrail documents): workspace `harness/` or `~/.gemini/config/plugins/it-engine-lab/harness/` in global plugin mode.",
        ),
        ("${CLAUDE_SKILL_DIR}/../../..", "<harness-root>"),
        ("CLAUDE.harness.md", "AGENTS.harness.md"),
        ("CLAUDE.local.md", "AGENTS.local.md"),
        ("CLAUDE.md", "AGENTS.md"),
        (".claude/rules/", ".agents/rules/"),
        (".claude/agents/", ".agents/agents/"),
        (".claude/skills/", ".agents/skills/"),
        (".claude/hooks/", ".agents/scripts/"),
        (".claude/settings.json", ".agents/hooks.json"),
        ("AskUserQuestion", "ask_question"),
        ("`Skill` tool", "`read_file` tool on the skill's `SKILL.md`"),
        ("with the `Skill` tool", "(via `read_file` on its `SKILL.md`)"),
        ("MultiEdit, NotebookEdit", "edit_file"),
        ("`Grep`/`Glob`/`Read`", "`read_file` / `run_command`"),
        ("`Grep`, `Read`", "`run_command`, `read_file`"),
        ("`Read`, `Glob`, `Grep`", "`read_file`, `run_command`"),
        ("`Write` tool", "`write_file` tool"),
        ("`Edit` tool", "`edit_file` tool"),
        ("`Bash`", "`run_command`"),
        ("`Agent` tool", "`invoke_subagent` tool"),
        ("`Agent(subagent_type:", "`invoke_subagent(TypeName:"),
        ("`/credentials`", "`/harness-credentials`"),
        ("/it-engine-lab:credentials", "/harness-credentials"),
        ("/it-engine-lab:", "/"),
        ("(T0 haiku / T1 sonnet / T2 opus / T3 fable)", "(T0 Gemini 4 Hydrogen / T1_fast Helium / T1 Neon / T2-T3 Carbon)"),
        ("`haiku`", "`Gemini 4 Hydrogen` (slot `flash_lite`)"),
        ("`sonnet`", "`Gemini 4 Neon`/`Helium` (slot `flash`)"),
        ("`opus`", "`Gemini 4 Carbon` (slot `pro`)"),
        ("`fable`", "`Gemini 4 Carbon` T3 (slot `pro`)"),
        ("Opus tier", "`Gemini 4 Carbon` (T2) tier"),
        ("opus tier", "`Gemini 4 Carbon` (T2) tier"),
        ("on haiku", "on `Gemini 4 Hydrogen`"),
        ("on opus", "on `Gemini 4 Carbon`"),
        ("/model opusplan", "Antigravity Plan/Execute mode (Carbon plan / Neon execute)"),
        ("CLAUDE_CODE_SUBAGENT_MODEL", "Model parameter on invoke_subagent / routing.yaml"),
    ]
    for old, new in replacements:
        text = text.replace(old, new)

    if is_skill:
        text = text.replace("Arguments: `$ARGUMENTS`.", "Apply this workflow to the arguments or request provided by the user.")
        text = text.replace("Arguments: `$ARGUMENTS`", "Apply this workflow to the arguments or request provided by the user.")
        text = text.replace("Argument: `$ARGUMENTS`", "Target argument provided by the user")
        text = text.replace("Input:\n`$ARGUMENTS`", "Input: the user's request")
        text = text.replace("Input: `$ARGUMENTS`", "Input: the user's request")
        text = text.replace("`$ARGUMENTS`", "the user's request")
    return text


def convert_agent_file(src: Path, dst: Path) -> None:
    name = src.stem
    cfg = AGENT_CONFIGS[name]
    text = src.read_text(encoding="utf-8")
    lines = text.splitlines()
    end_idx = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    fm_lines = lines[1:end_idx]
    body = "\n".join(lines[end_idx + 1 :]).lstrip("\n")

    desc = ""
    for line in fm_lines:
        if line.startswith("description:"):
            desc = line.split(":", 1)[1].strip().strip('"').strip("'")
            break

    desc = adapt_text_for_antigravity(desc)
    body = adapt_text_for_antigravity(body)

    if name == "evaluator":
        body = body.replace(
            "the UI through the\n   Playwright CLI or Playwright Test",
            "live web UI journeys via Antigravity's built-in `browser` subagent (or Playwright CLI/Test)",
        )
        body += (
            "\n\nAntigravity Note: For web frontends, you may also ask the orchestrator to delegate interactive browser "
            "verification to Antigravity's built-in `browser` subagent and inspect its reported state."
        )

    tools_yaml = "\n".join(f"  - {t}" for t in cfg["tools"])
    out = (
        f"---\n"
        f"name: {name}\n"
        f"description: {json.dumps(desc, ensure_ascii=False)}\n"
        f"model: {cfg['model']}\n"
        f"subagent: true\n"
        f"mainAgent: false\n"
        f"tools:\n{tools_yaml}\n"
        f"---\n\n"
        f"{body.rstrip()}\n"
    )
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(out, encoding="utf-8", newline="\n")


def convert_skill_dir(src_dir: Path, dst_dir: Path, target_name: str) -> None:
    if dst_dir.exists():
        shutil.rmtree(dst_dir)
    shutil.copytree(src_dir, dst_dir)

    if target_name == "harness-doctor":
        scripts_dir = dst_dir / "scripts"
        if scripts_dir.exists():
            shutil.rmtree(scripts_dir)
        scripts_dir.mkdir(parents=True, exist_ok=True)
        (scripts_dir / "validate.py").write_text(VALIDATE_PY, encoding="utf-8", newline="\n")
        (dst_dir / "SKILL.md").write_text(HARNESS_DOCTOR_SKILL_MD, encoding="utf-8", newline="\n")
        return

    skill_md = dst_dir / "SKILL.md"
    raw = skill_md.read_text(encoding="utf-8")
    lines = raw.splitlines()
    end_idx = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    fm_lines = lines[1:end_idx]
    body = "\n".join(lines[end_idx + 1 :]).lstrip("\n")

    desc = ""
    for line in fm_lines:
        if line.startswith("description:"):
            desc = line.split(":", 1)[1].strip()
            if (desc.startswith('"') and desc.endswith('"')) or (desc.startswith("'") and desc.endswith("'")):
                desc = desc[1:-1]
            break

    desc = adapt_text_for_antigravity(desc, is_skill=True)
    if len(desc) > 1020:
        desc = desc[:1017].rstrip() + "..."
    body = adapt_text_for_antigravity(body, is_skill=True)
    if target_name == "harness-credentials":
        body = body.replace("# /credentials", "# /harness-credentials")
    if target_name == "protocol":
        body += (
            "\n\n## Reinicio de compuertas (`G1..G7`) y `/protocol reset`\n\n"
            "- Al iniciar un proyecto nuevo con `/protocol` (o cuando `PROGRESS.md` está en `phase: 7 / completed`), "
            "ejecuta siempre `python scripts/harness_cli.py start <slug> \"<brief>\"` (o `python scripts/harness_cli.py reset`) "
            "para reiniciar `phase: 1`, `phase_status: in_progress`, `gates: {G1..G7: pending}` y limpiar `live-activity.json` antes de iniciar `G1`.\n"
            "- Al retroceder con `/protocol <N>`, devuelve `G(N+1)..G7` a `pending` para exigir nueva verificación.\n"
        )
    if target_name == "role-developer":
        body += (
            "\n\n## Esfuerzo Adaptativo por Complejidad (`Bajo -> Muy Alto`)\n\n"
            "- **Bajo (`T0 · flash_lite`)**: typos, docstrings, comentarios, formato o traducciones simples.\n"
            "- **Bajo-Medio (`T1_fast · flash`)**: búsquedas rápidas, consultas SQL S o inspección puntual.\n"
            "- **Medio (`T1 · flash`)**: implementación S/M, bugs normales, endpoints y pruebas unitarias.\n"
            "- **Alto (`T2 · pro`)** / **Muy Alto (`T3 · pro + /boost`)**: diseño arquitectónico, migraciones grandes, seguridad OWASP o cambios en `prod`/`iam`.\n"
        )

    # Omit disable-model-invocation so all skills remain discoverable in Antigravity
    fm_out = [
        "---",
        f"name: {target_name}",
        f"description: {json.dumps(desc, ensure_ascii=False)}",
        "---",
    ]
    skill_md.write_text("\n".join(fm_out) + "\n\n" + body.rstrip() + "\n", encoding="utf-8", newline="\n")

    for ref_md in dst_dir.rglob("*.md"):
        if ref_md == skill_md:
            continue
        rtxt = ref_md.read_text(encoding="utf-8", errors="replace")
        ref_md.write_text(adapt_text_for_antigravity(rtxt, is_skill=False), encoding="utf-8", newline="\n")


def build_harness_tree(dst_harness: Path, preserve_user_state: bool = False) -> None:
    backup_dir: Path | None = None
    preserve_items = (
        "company/BRAND-CONTEXT.md",
        "specs/projects",
        "state/PROGRESS.md",
        "state/DECISIONS.md",
        "state/audit.jsonl",
        "state/live-activity.json",
        "state/last-test-output.log",
        "state/CODEBASE-MAP.md",
        "state/HANDOFF.md",
        "state/active-mode.json",
        "state/hook-profile.json",
        "state/checkpoints.jsonl",
        "feedback/LESSONS.md",
        "feedback/instincts",
    )
    if preserve_user_state and dst_harness.exists():
        tmp_obj = tempfile.TemporaryDirectory()
        backup_dir = Path(tmp_obj.name)
        for rel in preserve_items:
            src_p = dst_harness / rel
            if src_p.exists():
                dst_p = backup_dir / rel
                dst_p.parent.mkdir(parents=True, exist_ok=True)
                if src_p.is_dir():
                    shutil.copytree(src_p, dst_p)
                else:
                    shutil.copy2(src_p, dst_p)
    else:
        tmp_obj = None

    src_harness = (UPSTREAM / "harness") if (UPSTREAM / "harness").is_dir() else (WORKSPACE_ROOT / "harness")
    if src_harness.resolve() != dst_harness.resolve():
        if dst_harness.exists():
            shutil.rmtree(dst_harness)
        shutil.copytree(src_harness, dst_harness)

    # Critical actions + Windows/PowerShell + v6.0 modern cloud/SaaS rules
    crit_path = dst_harness / "restrictions" / "critical-actions.txt"
    crit_txt = crit_path.read_text(encoding="utf-8").rstrip()
    if "# ---- Windows & PowerShell" not in crit_txt:
        crit_path.write_text(crit_txt + "\n" + WINDOWS_CRITICAL_RULES.lstrip("\n"), encoding="utf-8", newline="\n")
    elif "# ---- Modern Cloud, SaaS & Supply-Chain" not in crit_txt:
        v6_block = WINDOWS_CRITICAL_RULES.split("# ---- Modern Cloud, SaaS & Supply-Chain", 1)[1]
        crit_path.write_text(crit_txt + "\n\n# ---- Modern Cloud, SaaS & Supply-Chain" + v6_block, encoding="utf-8", newline="\n")
    elif "# ---- Anti-Bypass Git (v6.2)" not in crit_txt:
        v62_block = WINDOWS_CRITICAL_RULES.split("# ---- Anti-Bypass Git (v6.2)", 1)[1]
        crit_path.write_text(crit_txt + "\n\n# ---- Anti-Bypass Git (v6.2)" + v62_block, encoding="utf-8", newline="\n")

    # Compact operational context profiles (v6.2: dev, review, research)
    ctx_dir = dst_harness / "contexts"
    ctx_dir.mkdir(parents=True, exist_ok=True)
    (ctx_dir / "dev.md").write_text(
        "# Mode: dev\n- Prioriza implementacion directa y commits atomicos.\n- Ejecuta pruebas reales tras cada cambio y evita relajar linters.\n",
        encoding="utf-8",
        newline="\n",
    )
    (ctx_dir / "review.md").write_text(
        "# Mode: review\n- Lee a fondo y prioriza CRITICAL -> HIGH -> MEDIUM -> LOW con path:line.\n- Reporta evidencia verificada; no edites archivos salvo peticion.\n",
        encoding="utf-8",
        newline="\n",
    )
    (ctx_dir / "research.md").write_text(
        "# Mode: research\n- Explora CODEBASE-MAP.md y docs antes de escribir codigo.\n- Documenta hallazgos y aclara ambiguedades primero.\n",
        encoding="utf-8",
        newline="\n",
    )

    # Antigravity routing.yaml
    (dst_harness / "models" / "routing.yaml").write_text(ANTIGRAVITY_ROUTING_YAML, encoding="utf-8", newline="\n")

    # Copy parallel workflow templates
    wf_src = WORKSPACE_ROOT / "scripts" / "workflows_src"
    if wf_src.is_dir():
        shutil.copytree(wf_src, dst_harness / "workflows", dirs_exist_ok=True)

    # Adapt markdown docs in harness/
    for md in dst_harness.rglob("*.md"):
        txt = md.read_text(encoding="utf-8", errors="replace")
        txt = adapt_text_for_antigravity(txt)
        if md.name == "MODEL-ROUTING.md":
            txt = (
                txt.replace("`opusplan`", "`Gemini 4 Carbon` planning + `Gemini 4 Neon/Helium` execution")
                .replace("CLAUDE_CODE_SUBAGENT_MODEL=flash", "Model slot on invoke_subagent or `harness_cli.py route --runtime <cli>`")
            )
        md.write_text(txt, encoding="utf-8", newline="\n")

    for fname in (".unverified", "audit.jsonl", "last-test-output.log", ".pending-lint-errors", "compact-snapshot.md"):
        p = dst_harness / "state" / fname
        if p.exists():
            p.unlink()

    if backup_dir is not None:
        try:
            for rel in preserve_items:
                saved = backup_dir / rel
                if saved.exists():
                    target_p = dst_harness / rel
                    target_p.parent.mkdir(parents=True, exist_ok=True)
                    if saved.is_dir():
                        shutil.copytree(saved, target_p, dirs_exist_ok=True)
                    else:
                        shutil.copy2(saved, target_p)
        finally:
            if tmp_obj is not None:
                tmp_obj.cleanup()


def build_templates(dst_templates: Path) -> None:
    if dst_templates.exists():
        shutil.rmtree(dst_templates)
    shutil.copytree(UPSTREAM / "templates", dst_templates)
    scaff = dst_templates / "project-scaffold"
    old_claude = scaff / "CLAUDE.md"
    if old_claude.is_file():
        txt = old_claude.read_text(encoding="utf-8")
        txt = txt.replace("Claude Code pointer", "Antigravity pointer")
        txt = txt.replace("Claude cannot infer", "the agent cannot infer")
        txt = txt.replace(".claude/", ".agents/").replace("scripts/install.sh", "scripts/install_antigravity.py")
        (scaff / "AGENTS.md").write_text(txt, encoding="utf-8", newline="\n")
        old_claude.unlink()
    for tf in dst_templates.rglob("*"):
        if tf.is_file() and (tf.suffix.lower() in {".md", ".txt", ".yaml", ".yml", ".json", ".py", ".sh", ".example"} or tf.name in {".gitignore", ".env.example"}):
            raw = tf.read_bytes()
            if b"\r\n" in raw:
                tf.write_bytes(raw.replace(b"\r\n", b"\n"))


def sync_workspace_scripts_and_assets() -> None:
    agents_scripts = WORKSPACE_ROOT / ".agents" / "scripts"
    agents_scripts.mkdir(parents=True, exist_ok=True)
    shutil.copy2(WORKSPACE_ROOT / "scripts" / "agy_hooks_src.py", agents_scripts / "agy_hooks.py")
    for name in RUNTIME_SCRIPT_FILES:
        shutil.copy2(WORKSPACE_ROOT / "scripts" / name, agents_scripts / name)

    # Remove obsolete monolithic office_template.html if present; bundle in-memory from assets/office/
    for legacy_tpl in (
        WORKSPACE_ROOT / "assets" / "office_template.html",
        WORKSPACE_ROOT / ".agents" / "assets" / "office_template.html",
    ):
        if legacy_tpl.is_file():
            legacy_tpl.unlink()

    agents_assets = WORKSPACE_ROOT / ".agents" / "assets"
    agents_assets.mkdir(parents=True, exist_ok=True)
    if (WORKSPACE_ROOT / "assets" / "office").is_dir():
        dst_office = agents_assets / "office"
        if dst_office.exists():
            shutil.rmtree(dst_office)
        shutil.copytree(WORKSPACE_ROOT / "assets" / "office", dst_office)


def add_custom_skills(skills_dst: Path) -> None:
    vo_dir = skills_dst / "virtual-office"
    vo_dir.mkdir(parents=True, exist_ok=True)
    (vo_dir / "SKILL.md").write_text(VIRTUAL_OFFICE_SKILL_MD, encoding="utf-8", newline="\n")

    pw_dir = skills_dst / "parallel-workflows"
    pw_dir.mkdir(parents=True, exist_ok=True)
    (pw_dir / "SKILL.md").write_text(PARALLEL_WORKFLOWS_SKILL_MD, encoding="utf-8", newline="\n")


def compact_skill_descriptions(skills_dst: Path, max_len: int = 85) -> tuple[int, int]:
    """Compact every SKILL.md YAML description to <= max_len chars while preserving body & frontmatter."""
    before_bytes = 0
    after_bytes = 0
    for skill_md in sorted(skills_dst.glob("*/SKILL.md")):
        raw = skill_md.read_text(encoding="utf-8", errors="replace")
        lines = raw.splitlines()
        if not lines or lines[0].strip() != "---":
            continue
        end_idx = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
        if end_idx is None:
            continue
        fm_lines = lines[1:end_idx]
        body = "\n".join(lines[end_idx + 1 :])

        new_fm: list[str] = []
        i = 0
        while i < len(fm_lines):
            line = fm_lines[i]
            if line.startswith("description:"):
                val = line.split(":", 1)[1].strip()
                if val in (">-", ">", "|-", "|"):
                    block: list[str] = []
                    i += 1
                    while i < len(fm_lines) and (fm_lines[i].startswith("  ") or not fm_lines[i].strip()):
                        block.append(fm_lines[i].strip())
                        i += 1
                    desc = " ".join(b for b in block if b)
                else:
                    if val.startswith('"') and val.endswith('"'):
                        try:
                            desc = str(json.loads(val))
                        except Exception:
                            desc = val[1:-1]
                    elif val.startswith("'") and val.endswith("'"):
                        desc = val[1:-1]
                    else:
                        desc = val
                    i += 1
                before_bytes += len(desc.encode("utf-8"))
                desc = " ".join(desc.split())
                if len(desc) > max_len:
                    first_s = desc.split(". ", 1)[0].rstrip(".")
                    first_d = desc.split(" — ", 1)[0].strip()
                    if 45 <= len(first_s) <= max_len:
                        desc = first_s + ("." if len(first_s) + 1 <= max_len else "")
                    elif 45 <= len(first_d) <= max_len:
                        desc = first_d
                    else:
                        cut = desc[: max_len - 3].rsplit(" ", 1)[0].rstrip(",;:-")
                        desc = (cut if len(cut) >= 30 else desc[: max_len - 3].rstrip()) + "..."
                after_bytes += len(desc.encode("utf-8"))
                new_fm.append(f"description: {json.dumps(desc, ensure_ascii=False)}")
                continue
            new_fm.append(line)
            i += 1

        out = "\n".join(["---", *new_fm, "---"]) + "\n" + body.rstrip() + "\n"
        skill_md.write_text(out, encoding="utf-8", newline="\n")
    return before_bytes, after_bytes


def compact_agent_descriptions(agents_dst: Path, max_len: int = 75) -> tuple[int, int]:
    """Compact every agent YAML description to <= max_len chars while preserving body & frontmatter."""
    before_bytes = 0
    after_bytes = 0
    for agent_md in sorted(agents_dst.glob("*.md")):
        raw = agent_md.read_text(encoding="utf-8", errors="replace")
        lines = raw.splitlines()
        if not lines or lines[0].strip() != "---":
            continue
        end_idx = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
        if end_idx is None:
            continue
        fm_lines = lines[1:end_idx]
        body = "\n".join(lines[end_idx + 1 :])

        new_fm: list[str] = []
        i = 0
        while i < len(fm_lines):
            line = fm_lines[i]
            if line.startswith("description:"):
                val = line.split(":", 1)[1].strip()
                if val in (">-", ">", "|-", "|"):
                    block: list[str] = []
                    i += 1
                    while i < len(fm_lines) and (fm_lines[i].startswith("  ") or not fm_lines[i].strip()):
                        block.append(fm_lines[i].strip())
                        i += 1
                    desc = " ".join(b for b in block if b)
                else:
                    if val.startswith('"') and val.endswith('"'):
                        try:
                            desc = str(json.loads(val))
                        except Exception:
                            desc = val[1:-1]
                    elif val.startswith("'") and val.endswith("'"):
                        desc = val[1:-1]
                    else:
                        desc = val
                    i += 1
                before_bytes += len(desc.encode("utf-8"))
                desc = " ".join(desc.split())
                if len(desc) > max_len:
                    first_s = desc.split(". ", 1)[0].rstrip(".")
                    first_d = desc.split(" — ", 1)[0].strip()
                    if 45 <= len(first_s) <= max_len:
                        desc = first_s + ("." if len(first_s) + 1 <= max_len else "")
                    elif 45 <= len(first_d) <= max_len:
                        desc = first_d
                    else:
                        cut = desc[: max_len - 3].rsplit(" ", 1)[0].rstrip(",;:-")
                        desc = (cut if len(cut) >= 30 else desc[: max_len - 3].rstrip()) + "..."
                after_bytes += len(desc.encode("utf-8"))
                new_fm.append(f"description: {json.dumps(desc, ensure_ascii=False)}")
                continue
            new_fm.append(line)
            i += 1

        out = "\n".join(["---", *new_fm, "---"]) + "\n" + body.rstrip() + "\n"
        agent_md.write_text(out, encoding="utf-8", newline="\n")
    return before_bytes, after_bytes


def build_inventory_file() -> None:
    entries: list[str] = [
        "AGENTS.md",
        "CONSTITUTION.md",
        ".agents/hooks.json",
        ".agents/scripts/agy_hooks.py",
        *[f".agents/scripts/{fn}" for fn in RUNTIME_SCRIPT_FILES],
        ".agents/assets/office/index.html",
        ".agents/assets/office/js/renderer-details.js",
        ".agents/assets/office/js/ui-finops.js",
        ".agents/assets/office/js/ui-actions.js",
        ".agents/assets/office/js/mcp-bridge.js",
        "harness/models/routing.yaml",
        "harness/restrictions/critical-actions.txt",
        "harness/workflows/phase5_parallel_dev.py",
        "harness/workflows/phase6_review_committee.py",
        "harness/workflows/behavioural_evals.py",
        "harness/workflows/company_proposal_squad.py",
        "harness/workflows/company_incident_squad.py",
        "harness/workflows/company_launch_squad.py",
        "harness/workflows/company_audit_client_squad.py",
        "harness/workflows/company_rfp_squad.py",
        "harness/workflows/company_redteam_squad.py",
    ]
    for rf in sorted((WORKSPACE_ROOT / ".agents" / "rules").glob("*.md")):
        entries.append(f".agents/rules/{rf.name}")
    for af in sorted((WORKSPACE_ROOT / ".agents" / "agents").glob("*.md")):
        entries.append(f".agents/agents/{af.name}")
    for sd in sorted((WORKSPACE_ROOT / ".agents" / "skills").iterdir()):
        if sd.is_dir():
            entries.append(f".agents/skills/{sd.name}/SKILL.md")
    entries.extend(
        [
            "[ws] scripts/install_antigravity.py",
            "[ws] scripts/routing_engine.py",
            "[ws] scripts/harness_cli.py",
            "[ws] scripts/test_hooks.py",
            "[ws] scripts/run_evals_offline.py",
            "[ws] plugin/it-engine-lab/plugin.json",
            "[ws] plugin/it-engine-lab/mcp_config.json",
        ]
    )

    inv_text = "\n".join(entries) + "\n"
    (WORKSPACE_ROOT / "scripts" / "inventory.txt").write_text(inv_text, encoding="utf-8", newline="\n")
    (WORKSPACE_ROOT / ".agents" / "skills" / "harness-doctor" / "scripts" / "inventory.txt").write_text(
        inv_text, encoding="utf-8", newline="\n"
    )


def build_plugin_bundle() -> None:
    if PLUGIN_DIR.exists():
        shutil.rmtree(PLUGIN_DIR)
    PLUGIN_DIR.mkdir(parents=True, exist_ok=True)

    # Strict allowed Antigravity plugin.json top-level fields only
    plugin_json = {
        "name": "it-engine-lab",
        "displayName": "IT Engine Lab",
        "version": HARNESS_VERSION,
        "description": f"Enterprise & engineering multi-runtime harness (v{HARNESS_VERSION} · 56 specialists, 59 skills, 17 subagents, 124 guardrails & 3D Control Center Office).",
        "logo": "assets/logo.svg",
        "suggestedPrompts": [
            "Open the Virtual Agent Office with /virtual-office",
            "Run /harness-doctor to verify the IT Engine Lab guardrails and components",
            "Start a new project spec with /protocol start my-service",
        ],
        "author": {
            "name": "JoseOlannn",
            "url": "https://github.com/JoseOlannn/IT-engine",
        },
        "homepage": "https://github.com/JoseOlannn/IT-engine#readme",
        "repository": "https://github.com/JoseOlannn/IT-engine",
    }
    (PLUGIN_DIR / "plugin.json").write_text(json.dumps(plugin_json, indent=2) + "\n", encoding="utf-8", newline="\n")
    (PLUGIN_DIR / "README.md").write_text(PLUGIN_README_MD, encoding="utf-8", newline="\n")

    mcp_config = {
        "mcpServers": {
            "office": {
                "command": "python",
                "args": ["${PLUGIN_ROOT}/scripts/office_mcp_server.py"],
                "env": {
                    "PLUGIN_ROOT": "${PLUGIN_ROOT}",
                    "PLUGIN_DATA": "${PLUGIN_DATA}",
                },
            }
        }
    }
    (PLUGIN_DIR / "mcp_config.json").write_text(json.dumps(mcp_config, indent=2) + "\n", encoding="utf-8", newline="\n")

    assets_dir = PLUGIN_DIR / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    custom_logo = WORKSPACE_ROOT / "assets" / "logo.svg"
    shutil.copy2(custom_logo if custom_logo.is_file() else (UPSTREAM / ".claude-plugin" / "icon.svg"), assets_dir / "logo.svg")
    if (WORKSPACE_ROOT / "assets" / "office").is_dir():
        shutil.copytree(WORKSPACE_ROOT / "assets" / "office", assets_dir / "office")

    shutil.copy2(WORKSPACE_ROOT / "CONSTITUTION.md", PLUGIN_DIR / "CONSTITUTION.md")
    shutil.copy2(WORKSPACE_ROOT / ".agents" / "hooks.json", PLUGIN_DIR / "hooks.json")

    shutil.copytree(WORKSPACE_ROOT / ".agents" / "scripts", PLUGIN_DIR / "scripts")
    shutil.copy2(WORKSPACE_ROOT / "scripts" / "install_antigravity.py", PLUGIN_DIR / "scripts" / "install_antigravity.py")

    shutil.copytree(WORKSPACE_ROOT / ".agents" / "agents", PLUGIN_DIR / "agents")
    shutil.copytree(WORKSPACE_ROOT / ".agents" / "skills", PLUGIN_DIR / "skills")
    shutil.copytree(WORKSPACE_ROOT / ".agents" / "rules", PLUGIN_DIR / "rules")
    # Always-on router in plugin mode lives at rules/AGENTS.md (no frontmatter)
    shutil.copy2(WORKSPACE_ROOT / "AGENTS.md", PLUGIN_DIR / "rules" / "AGENTS.md")

    # Self-contained harness templates, phases, workflows, restrictions, routing, company context inside plugin
    build_harness_tree(PLUGIN_DIR / "harness")
    comp_src = WORKSPACE_ROOT / "harness" / "company"
    if comp_src.is_dir():
        shutil.copytree(comp_src, PLUGIN_DIR / "harness" / "company", dirs_exist_ok=True)


def build_multi_ide_bridges(root: Path) -> None:
    """Generate native Gemini CLI, VS Code (MCP/Tasks/Copilot), Cursor, and universal CLI configs."""
    gemini_md = (
        f"# IT Engine Lab — Gemini CLI / Multi-IDE (v{HARNESS_VERSION})\n\n"
        "Sigue `CONSTITUTION.md` y `AGENTS.md` (`harness/models/routing.yaml`). Respuesta silenciosa: 3-6 líneas.\n"
        "CLI (`python scripts/harness_cli.py` | `it-engine`): `wizard|ship|doctor|health|drift|projects|token-audit|handoff|audit|mode|instinct|checkpoint|start|gate check|map|budget|report|replay|new-skill|new-agent|dedup|upgrade|route|guard|office --serve --open`\n"
    )
    (root / "GEMINI.md").write_text(gemini_md, encoding="utf-8", newline="\n")

    gemini_dir = root / ".gemini"
    gemini_dir.mkdir(parents=True, exist_ok=True)
    gemini_settings = {
        "mcpServers": {
            "it-engine-office": {
                "command": "python",
                "args": [".agents/scripts/office_mcp_server.py"],
                "env": {"ANTIGRAVITY_WORKSPACE": "."},
            }
        },
        "hooks": {
            "BeforeTool": [
                {
                    "matcher": "run_shell_command",
                    "hooks": [{"type": "command", "command": "python .agents/scripts/agy_hooks.py guard-command"}],
                },
                {
                    "matcher": "read_file|write_file|replace",
                    "hooks": [{"type": "command", "command": "python .agents/scripts/agy_hooks.py protect-files"}],
                },
            ],
            "AfterTool": [
                {
                    "matcher": "*",
                    "hooks": [{"type": "command", "command": "python .agents/scripts/agy_hooks.py audit-and-verify"}],
                }
            ],
        },
    }
    (gemini_dir / "settings.json").write_text(json.dumps(gemini_settings, indent=2) + "\n", encoding="utf-8", newline="\n")

    vscode_dir = root / ".vscode"
    vscode_dir.mkdir(parents=True, exist_ok=True)
    vscode_mcp = {
        "servers": {
            "it-engine-office": {
                "type": "stdio",
                "command": "python",
                "args": [".agents/scripts/office_mcp_server.py"],
            }
        }
    }
    (vscode_dir / "mcp.json").write_text(json.dumps(vscode_mcp, indent=2) + "\n", encoding="utf-8", newline="\n")

    def _vs_task(label: str, args_list: list[str], is_bg: bool = False) -> dict[str, Any]:
        t: dict[str, Any] = {
            "label": label,
            "type": "shell",
            "command": "python3",
            "windows": {"command": "python"},
            "args": args_list,
            "problemMatcher": [],
        }
        if is_bg:
            t["isBackground"] = True
        return t

    vscode_tasks = {
        "version": "2.0.0",
        "tasks": [
            _vs_task("IT Engine: Asistente Interactivo (wizard)", [".agents/scripts/harness_cli.py", "wizard"]),
            _vs_task("IT Engine: Abrir Oficina 3D", [".agents/scripts/harness_cli.py", "office", "--open"]),
            _vs_task("IT Engine: Oficina 3D en Vivo (--serve)", [".agents/scripts/harness_cli.py", "office", "--serve", "--open"], is_bg=True),
            _vs_task("IT Engine: Salud y Modelos en Vivo (health)", [".agents/scripts/harness_cli.py", "health"]),
            _vs_task("IT Engine: Reporte FinOps (cost-report)", [".agents/scripts/harness_cli.py", "cost-report"]),
            _vs_task("IT Engine: Modelos Gemini 4 y Ruteo", [".agents/scripts/harness_cli.py", "models"]),
            _vs_task("IT Engine: Doctor Self-Check", [".agents/skills/harness-doctor/scripts/validate.py"]),
            _vs_task("IT Engine: Estado del Proyecto", [".agents/scripts/harness_cli.py", "status"]),
            _vs_task("IT Engine: Verificar Compuertas G1-G7 (gate check)", [".agents/scripts/harness_cli.py", "gate", "check"]),
            _vs_task("IT Engine: Auditoria de Tokens (token-audit)", [".agents/scripts/harness_cli.py", "token-audit"]),
            _vs_task("IT Engine: Generar Handoff /compact (handoff)", [".agents/scripts/harness_cli.py", "handoff"]),
            _vs_task("IT Engine: Mapa del Codebase (map)", [".agents/scripts/harness_cli.py", "map"]),
            _vs_task("IT Engine: Presupuesto de Sesion (budget)", [".agents/scripts/harness_cli.py", "budget"]),
            _vs_task("IT Engine: Reporte Ejecutivo (report)", [".agents/scripts/harness_cli.py", "report"]),
            _vs_task("IT Engine: Verificar Drift y Sync (drift)", [".agents/scripts/harness_cli.py", "drift"]),
            _vs_task("IT Engine: Listar Proyectos SDD (projects)", [".agents/scripts/harness_cli.py", "projects"]),
            _vs_task("IT Engine: Replay de Sesion y FinOps USD (replay)", [".agents/scripts/harness_cli.py", "replay"]),
            _vs_task("IT Engine: Auditoria Scorecard /80 (audit)", [".agents/scripts/harness_cli.py", "audit"]),
            _vs_task("IT Engine: Instintos Aprendidos (instinct status)", [".agents/scripts/harness_cli.py", "instinct", "status"]),
            _vs_task("IT Engine: Checkpoints Git (checkpoint list)", [".agents/scripts/harness_cli.py", "checkpoint", "list"]),
            _vs_task("IT Engine: Detectar Modelos Reales (models --detect)", [".agents/scripts/harness_cli.py", "models", "--detect"]),
            _vs_task("IT Engine: Plan Ultra-Eco (eco --plan)", [".agents/scripts/harness_cli.py", "eco", "--plan"]),
            _vs_task("IT Engine: Empresa TI (company show)", [".agents/scripts/harness_cli.py", "company", "show"]),
            _vs_task("IT Engine: Squads Multi-Dept (squad list)", [".agents/scripts/harness_cli.py", "squad", "list"]),
        ],
    }
    (vscode_dir / "tasks.json").write_text(json.dumps(vscode_tasks, indent=2) + "\n", encoding="utf-8", newline="\n")

    gh_dir = root / ".github"
    gh_dir.mkdir(parents=True, exist_ok=True)
    copilot_md = (
        f"# IT Engine Lab — VS Code Copilot & Multi-Agent Instructions (v{HARNESS_VERSION})\n\n"
        "Aplica las reglas de `CONSTITUTION.md` y el flujo `spec.md -> plan.md -> tasks.md` (`AGENTS.md`).\n\n"
        "- **Evidencia obligatoria**: cita `path:line` o salida de comando; si no se verificó, marca `UNVERIFIED`.\n"
        "- **Secretos**: nunca leas `.env` ni imprimas credenciales; usa `.env.example`.\n"
        "- **Acciones críticas**: dry-run / plan / diff y confirmación explícita antes de `prod`, `iam`, `delete`, `destroy` o `force-push`.\n"
        "- **Modelos Gemini 4 (`harness/models/routing.yaml`)**: `Gemini 4 Hydrogen` (`T0`), `Gemini Helium` (`T1_fast`), `Gemini 4 Neon` (`T1`), `Gemini 4 Carbon` (`T2/T3`).\n"
    )
    (gh_dir / "copilot-instructions.md").write_text(copilot_md, encoding="utf-8", newline="\n")

    instr_dir = gh_dir / "instructions"
    if instr_dir.exists():
        shutil.rmtree(instr_dir)
    instr_dir.mkdir(parents=True, exist_ok=True)
    cursor_dir = root / ".cursor"
    cursor_dir.mkdir(parents=True, exist_ok=True)
    cursor_mcp = {
        "mcpServers": {
            "it-engine-office": {
                "command": "python",
                "args": [".agents/scripts/office_mcp_server.py"],
            }
        }
    }
    (cursor_dir / "mcp.json").write_text(json.dumps(cursor_mcp, indent=2) + "\n", encoding="utf-8", newline="\n")
    cursor_rules = cursor_dir / "rules"
    if cursor_rules.exists():
        shutil.rmtree(cursor_rules)
    cursor_rules.mkdir(parents=True, exist_ok=True)
    cursor_core = (
        "---\n"
        f"description: IT Engine Lab Core Governance & Gemini 4 Routing (v{HARNESS_VERSION})\n"
        "alwaysApply: true\n"
        "---\n\n"
        f"# IT Engine Lab — Reglas Constitucionales (v{HARNESS_VERSION})\n\n"
        "- Sigue `CONSTITUTION.md` (11 artículos) y `AGENTS.md`: `spec.md -> plan.md -> tasks.md` antes de implementar.\n"
        "- Evidencia obligatoria (`path:line` o comando + salida) o marca `UNVERIFIED`.\n"
        "- Nunca imprimas ni commits secretos; usa `python scripts/harness_cli.py install-git-hooks`.\n"
        "- Enruta tareas por tier Gemini 4: `Hydrogen` (`T0`), `Helium` (`T1_fast`), `Neon` (`T1`), `Carbon` (`T2/T3`).\n"
    )
    (cursor_rules / "it-engine-core.mdc").write_text(cursor_core, encoding="utf-8", newline="\n")
    for rf in sorted((root / ".agents" / "rules").glob("*.md")):
        parsed = parse_rule_frontmatter_for_bridge(rf.read_text(encoding="utf-8"))
        if not parsed:
            continue
        globs, body = parsed
        instr_txt = f"---\napplyTo: \"{globs}\"\n---\n\n{body.strip()}\n"
        (instr_dir / f"{rf.stem}.instructions.md").write_text(instr_txt, encoding="utf-8", newline="\n")
        mdc_txt = (
            "---\n"
            f"description: IT Engine Lab rule ({rf.stem})\n"
            f"globs: {globs}\n"
            "alwaysApply: false\n"
            "---\n\n"
            f"{body.strip()}\n"
        )
        (cursor_rules / f"{rf.stem}.mdc").write_text(mdc_txt, encoding="utf-8", newline="\n")


def parse_rule_frontmatter_for_bridge(text: str) -> tuple[str, str] | None:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    end_idx = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end_idx is None:
        return None
    globs = "**/*"
    for line in lines[1:end_idx]:
        if line.startswith("globs:"):
            globs = line.split(":", 1)[1].strip().strip('"').strip("'")
            break
    body = "\n".join(lines[end_idx + 1 :]).lstrip("\n")
    return globs, body


def main() -> int:
    if not UPSTREAM.is_dir():
        raise SystemExit(f"Upstream clone not found at {UPSTREAM}")

    print("1/7 Writing AGENTS.md router & syncing hook/office/CLI scripts...")
    (WORKSPACE_ROOT / "AGENTS.md").write_text(AGENTS_MD_ROUTER, encoding="utf-8", newline="\n")
    sync_workspace_scripts_and_assets()

    print("2/7 Building workspace harness/ tree + workflows (preserving active project state)...")
    build_harness_tree(WORKSPACE_ROOT / "harness", preserve_user_state=True)

    print("3/7 Converting 11 path-scoped rules -> .agents/rules/...")
    rules_dst = WORKSPACE_ROOT / ".agents" / "rules"
    if rules_dst.exists():
        shutil.rmtree(rules_dst)
    for rf in sorted((UPSTREAM / ".claude" / "rules").glob("*.md")):
        convert_rule_file(rf, rules_dst / rf.name)

    print("4/7 Converting 10 upstream subagents + 7 v4/v5 subagents (17 total) -> .agents/agents/...")
    agents_dst = WORKSPACE_ROOT / ".agents" / "agents"
    if agents_dst.exists():
        shutil.rmtree(agents_dst)
    for af in sorted((UPSTREAM / ".claude" / "agents").glob("*.md")):
        convert_agent_file(af, agents_dst / af.name)

    print("5/7 Converting 27 upstream skills + 27 Antigravity/Enterprise skills (54 total) -> .agents/skills/...")
    skills_dst = WORKSPACE_ROOT / ".agents" / "skills"
    if skills_dst.exists():
        shutil.rmtree(skills_dst)
    for sd in sorted((UPSTREAM / ".claude" / "skills").iterdir()):
        if not sd.is_dir():
            continue
        target_name = "harness-credentials" if sd.name == "credentials" else sd.name
        convert_skill_dir(sd, skills_dst / target_name, target_name)
    add_custom_skills(skills_dst)
    import sys as _sys

    if str(WORKSPACE_ROOT / "scripts") not in _sys.path:
        _sys.path.insert(0, str(WORKSPACE_ROOT / "scripts"))
    from extra_pack_v4 import add_extra_v4_pack
    from enterprise_pack_v5 import add_enterprise_v5_pack
    from company_pack_v7 import add_company_v7_pack

    add_extra_v4_pack(agents_dst, skills_dst)
    add_enterprise_v5_pack(agents_dst, skills_dst, WORKSPACE_ROOT / "harness" / "company")
    add_company_v7_pack(skills_dst)
    before_b, after_b = compact_skill_descriptions(skills_dst)
    ab_before, ab_after = compact_agent_descriptions(agents_dst)
    print(f"   Compacted skill descriptions: {before_b}B -> {after_b}B | agents: {ab_before}B -> {ab_after}B")
    build_inventory_file()

    print("6/7 Building Multi-IDE/CLI bridges (GEMINI.md, .gemini/, .vscode/, .github/, .cursor/)...")
    build_multi_ide_bridges(WORKSPACE_ROOT)

    print("7/7 Building templates/ and plugin/it-engine-lab/...")
    build_templates(WORKSPACE_ROOT / "templates")
    build_plugin_bundle()

    print(f"Done (IT Engine Lab Multi-Runtime v{HARNESS_VERSION}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

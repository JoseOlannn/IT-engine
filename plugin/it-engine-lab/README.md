# IT Engine Lab — Plugin Multi-Entorno para Antigravity, Gemini CLI, VS Code y Cursor (v8.1.1)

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

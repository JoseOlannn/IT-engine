# IT Engine Lab — Plugin Multi-Entorno para Antigravity, Gemini CLI, VS Code y Cursor (v6.3.0)

Port nativo multi-entorno del harness [IT Engine Lab](https://github.com/isaialejandro/it-engine-lab) usando Python 3 estándar.

## Modelos y Esfuerzos Gemini 4 (`harness/models/routing.yaml`)

- **`T0` · Gemini 4 Hydrogen (`Bajo`)**: docs desde evidencia, runbooks, releases, `/retro`.
- **`T1_fast` · Gemini 4 Argon (`Bajo-Medio`)**: investigación rápida, arquitectura read-only, credenciales, Cloud FinOps, SQL S.
- **`T1` · Gemini 4 Neon (`Medio`)**: implementación S/M, tests, `refactorer`, mobile, observabilidad, accesibilidad, UX.
- **`T2` · Gemini 4 Carbon (`Alto`)**: Orquestador, Fases 1–3, `architect`, seguridad API, `debugger`, `critic`, `evaluator`.
- **`T3` · Gemini 4 Carbon (`Muy Alto · /boost`)**: incidentes críticos, producción/IAM o escalado profundo.

## Qué incluye

- **Constitución (11 Artículos) + Router (`rules/AGENTS.md` + `GEMINI.md`)** y **11 Reglas con `trigger: glob`** (`--rules-into` / `--ide-into`).
- **17 Subagentes (`agents/*.md`)**, **54 Skills (`skills/*/SKILL.md`)** y **Workflows Paralelos (`harness/workflows/*.py`)**.
- **Puentes VS Code, Cursor y CLI (`scripts/harness_cli.py wizard | health | drift | projects | token-audit | handoff | audit | mode | instinct | checkpoint | replay | office --serve`)**.
- **Oficina Virtual Architectural Studio (`IT Engine Office` MCP App)** con **51 especialistas**, Control Center interactivo (13 tools MCP, Audit /80, selector de modo y proyectos, Abrir IDE, exportar reporte, FinOps USD) y **124 guardrails**.

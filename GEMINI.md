# IT Engine Lab — Gemini CLI / Multi-IDE Instructions (v4.4.0)

Sigue la Constitución (`CONSTITUTION.md`) y el router principal (`AGENTS.md`).

## Niveles y Esfuerzos Gemini 4 (`harness/models/routing.yaml`)
- `T0` -> **Gemini 4 Hydrogen** (`Bajo` · `gemini-2.5-flash-lite`): docs, releases, `/retro`.
- `T1_fast` -> **Gemini 4 Argon** (`Bajo-Medio` · `gemini-2.5-flash`): inspección, FinOps, SQL S.
- `T1` -> **Gemini 4 Neon** (`Medio` · `gemini-2.5-flash`): implementación S/M, `refactorer`, tests, mobile, UX.
- `T2` -> **Gemini 4 Carbon** (`Alto` · `gemini-2.5-pro`): Orquestador, Fases 1-3, `architect`, seguridad, `debugger`.
- `T3` -> **Gemini 4 Carbon + `/boost`** (`Muy Alto` · `gemini-2.5-pro`): críticos, prod/IAM o incidentes SEV1.

## Herramientas CLI disponibles
- `python scripts/harness_cli.py wizard` — asistente guiado súper fácil para principiantes.
- `python scripts/harness_cli.py models` — tabla completa Gemini 4 y equivalencias multi-CLI.
- `python scripts/harness_cli.py route "<tarea>" --runtime gemini-cli` — modelo recomendado por reglas.
- `python scripts/harness_cli.py guard "<comando>"` — valida contra las 108 reglas críticas.
- `python scripts/harness_cli.py start <slug> "<brief>"` — bootstrap SDD con 0 tokens en `harness/specs/projects/<slug>/`.
- `python scripts/harness_cli.py cost-report` — mix FinOps Gemini 4 y ahorro en test logs.
- `python scripts/harness_cli.py install-git-hooks` — pre-commit bloqueador de secretos.
- `python scripts/harness_cli.py office --serve --open` — Oficina Virtual 3D Pro en navegador.

# Tasks — protocol-ux-effort-v43

- [x] **T1** `M` — Reinicio `G1..G7` en `_update_progress_frontmatter`, `cmd_reset`, `/protocol` y hook `PreInvocation`
  - `role`: `role-developer` | `tier`: `T1 (Gemini 4 Neon · Medio)`
  - `files`: `scripts/harness_cli.py`, `scripts/build_antigravity_harness.py`, `scripts/agy_hooks_src.py`
  - `done`: `start` y `reset` ponen `phase: 1`, `G1..G7: pending` y limpian `live-activity.json` `steps: []`
  - `accept`: `PROGRESS.md` muestra `gates: {G1: pending, ..., G7: pending}` tras `start`/`reset`
  - `verify`: `python scripts/harness_cli.py start protocol-ux-effort-v43 "test"`

- [x] **T2** `M` — Clasificador adaptativo `classify_task_effort` (`Bajo -> Muy Alto`) en hooks, CLI y `routing.yaml`
  - `role`: `role-developer` | `tier`: `T2 (Gemini 4 Carbon · Alto)`
  - `files`: `scripts/agy_hooks_src.py`, `scripts/harness_cli.py`, `harness/models/routing.yaml`
  - `done`: Un mismo rol (`/role-developer`) sube o baja entre `T0..T3` según la tarea
  - `accept`: `harness_cli.py route` e hook `PreInvocation` emiten el nivel exacto para los 5 tiers
  - `verify`: `python scripts/harness_cli.py route "corrige typo en readme"`

- [x] **T3** `M` — Oficina Virtual Anti-Saturación (`/role-ux-ui` A+B+C) en 16 módulos `< 220` líneas
  - `role`: `role-ux-ui` | `tier`: `T1 (Gemini 4 Neon · Medio)`
  - `files`: `assets/office/*`, `scripts/render_office_snapshot.py`, `scripts/office_mcp_server.py`
  - `done`: Modo `Enfoque` (etiquetas bajo demanda), `Auto-Sala`, vista dual `Estudio 3D / Flujo 2D`, barra minimalista
  - `accept`: 16 archivos `< 220` líneas, 0 emojis, `node --check` verde
  - `verify`: `python scripts/render_office_snapshot.py --workspace . --compact --out office_check.html`

- [x] **T4** `S` — Pruebas automatizadas v4.3.0 en `scripts/test_hooks.py` (`tester` · `flash`)
  - `role`: `tester` | `tier`: `T1 (Gemini 4 Neon · Medio)`
  - `files`: `scripts/test_hooks.py`
  - `done`: Tests para `reset` `G1..G7`, 5 niveles adaptativos sobre `/role-developer`, 16 archivos `< 220` líneas y A+B+C UI
  - `accept`: `python scripts/install_antigravity.py --test` pasa con 0 fallos
  - `verify`: `python scripts/install_antigravity.py --test`

- [x] **T5** `S` — Documentación v4.3.0 en `README.md` y `docs/` (`doc-writer` · `flash_lite`)
  - `role`: `doc-writer` | `tier`: `T0 (Gemini 4 Hydrogen · Bajo)`
  - `files`: `README.md`, `docs/GUIA-RAPIDA.md`, `docs/OFICINA-VIRTUAL.md`, `docs/CATALOGO-AGENTES.md`, `docs/ARQUITECTURA-Y-CUSTOMIZACION.md`
  - `done`: Docs explican `/protocol reset`, vista limpia `Enfoque / Todos`, `Auto-Sala`, `Flujo 2D` y esfuerzo adaptativo por tarea
  - `accept`: Coherencia verificada contra el código v4.3.0
  - `verify`: `python scripts/install_antigravity.py --check`

- [x] **T6** `S` — Revisión `critic` (`pro`), cierre G6/G7 y entrega final
  - `role`: `critic` | `tier`: `T2 (Gemini 4 Carbon · Alto)`
  - `files`: `harness/specs/projects/protocol-ux-effort-v43/test-plan.md`, `harness/state/PROGRESS.md`
  - `done`: `critic` PASS, `G1..G7` cerradas, build e instalador global sincronizados
  - `accept`: `--check` (14 pass), `--test` (0 fail), `run_evals_offline.py` (8/8), `critic` PASS
  - `verify`: `python scripts/install_antigravity.py --check; python scripts/install_antigravity.py --test; python scripts/run_evals_offline.py`

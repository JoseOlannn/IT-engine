# Tasks — studio-polish-clean-v44 (v4.4.0)

- [x] **T1** `M` — Crear `scripts/routing_engine.py` y resolver sincronización Live (`plugin_data`, `mcp-bridge.js`, persistencia de esfuerzo por turno) y paridad `model:` en subagentes/workflows
  - `role`: `role-backend-api` | `tier`: `T1 (Gemini 4 Neon · flash)`
  - `files`: `scripts/routing_engine.py`, `scripts/agy_hooks_src.py`, `scripts/office_data.py`, `scripts/render_office_snapshot.py`, `scripts/harness_cli.py`, `scripts/office_mcp_server.py`, `scripts/build_antigravity_harness.py`, `scripts/workflows_src/phase6_review_committee.py`
  - `done`: `routing_engine.py` unifica ruteo y resolvedores `plugin_data`/`plugin-data`; todos los 15 `.agents/agents/*.md` declaran `model:`; `eval_model = "pro"`; esfuerzo de turno persiste hasta `stop-gate`; versión `4.4.0`.
  - `accept`: Ninguna regresión en hooks ni en aislamiento temporal de tests.
  - `verify`: `python scripts/install_antigravity.py --check`

- [x] **T2** `M` — Mejora visual Architectural Studio (`renderer-details.js`, posturas en `renderer-agents.js`, `mcp-bridge.js` dinámico, UI editorial `100vh`)
  - `role`: `role-ux-ui` | `tier`: `T1 (Gemini 4 Neon · flash)`
  - `files`: `assets/office/js/renderer-details.js`, `assets/office/js/renderer-world.js`, `assets/office/js/renderer-agents.js`, `assets/office/js/mcp-bridge.js`, `assets/office/js/ui-panels.js`, `assets/office/js/ui-flow.js`, `assets/office/styles/base.css`, `assets/office/styles/panels.css`, `assets/office/components/topbar.html`, `assets/office/index.html`
  - `done`: 17 archivos modulares `< 220` líneas y 0 emojis; `mcp-bridge.js` llama `office_get_state` sin pin de `workspace_path`; luz arquitectónica, muebles detallados, posturas sentado/de pie y flujo 2D con handoff y copia rápida de reset.
  - `accept`: Todos los archivos JS válidos en Node/browser y sin errores de sintaxis.
  - `verify`: `python scripts/render_office_snapshot.py --compact --out "C:\Users\jose.olan\.gemini\antigravity\brain\fd9e9244-d63c-4dc3-88a6-97e3853eb2af\it-engine-office.html"`

- [x] **T3** `S` — Inicializar repositorio Git (`main`), `.gitignore`, `.github/workflows/ci.yml` e instalar pre-commit secret guard
  - `role`: `role-devops` | `tier`: `T1 (Gemini 4 Neon · flash)`
  - `files`: `.gitignore`, `.github/workflows/ci.yml`, `.git/hooks/pre-commit`
  - `done`: `.git` activo en `main`, secretos excluidos en `.gitignore`, workflow CI configurado y hook `pre-commit` instalado via `harness_cli.py install-git-hooks`.
  - `accept`: `git status` limpio de archivos temporales y `.env` protegido.
  - `verify`: `python scripts/install_antigravity.py --check`

- [x] **T4** `M` — Expandir batería de tests v4.4.0 y validar build + plugin + evals (`tester`)
  - `role`: `tester` | `tier`: `T1 (Gemini 4 Neon · flash)`
  - `files`: `scripts/test_hooks.py`
  - `done`: Tests de v4.4.0 añadidos (17 módulos `<220`, `routing_engine.py`, `read_newest_active_workspace`, persistencia de esfuerzo, `model:` en 15 agentes, `eval_model = "pro"`, CI/gitignore, banner `v4.4`).
  - `accept`: Suite completa en verde (`0 failed`, `14 pass`, `8/8` evals).
  - `verify`: `python scripts/install_antigravity.py --test`

- [x] **T5** `S` — Actualizar documentación en español a v4.4.0 (`doc-writer`)
  - `role`: `doc-writer` | `tier`: `T0 (Gemini 4 Hydrogen · flash_lite)`
  - `files`: `README.md`, `docs/GUIA-RAPIDA.md`, `docs/OFICINA-VIRTUAL.md`, `docs/CATALOGO-AGENTES.md`, `docs/ARQUITECTURA-Y-CUSTOMIZACION.md`
  - `done`: Documentación actualizada con 17 módulos, `routing_engine.py`, solución Live MCP (`plugin_data`) y flujo Git/CI.
  - `accept`: Enlaces válidos y cifras coherentes con el código real.
  - `verify`: `python scripts/install_antigravity.py --check`

- [x] **T6** `M` — Verificación interactiva en Chrome real (`browser`) y auditoría adversarial (`critic`)
  - `role`: `critic` | `tier`: `T2 (Gemini 4 Carbon · pro)`
  - `files`: `harness/specs/projects/studio-polish-clean-v44/*`, `walkthrough.md`
  - `done`: Verificación sintáctica/unitaria (`212 passed`, `node --check`, `14 pass`, `8/8`) completada; verificación interactiva Chrome DevTools marcada honestamente `UNVERIFIED` (`DevToolsActivePort` ausente por remote-debugging deshabilitado en Chrome); `critic` emite `VERDICT: PASS`; `PROGRESS.md` cerrado en `G7` y commit local realizado en `main`.
  - `accept`: Cero bloqueos y evidencia verificada tras la última edición.
  - `verify`: `python scripts/run_evals_offline.py`

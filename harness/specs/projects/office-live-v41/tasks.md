# Tasks — office-live-v41

- [x] **T1** `M` — Telemetría viva, modelos reales y protección anti-cuelgues en hooks y routing
  - `role`: `role-developer` | `tier`: `T1 (Gemini 4 Neon)`
  - `files`: `scripts/agy_hooks_src.py`, `harness/models/routing.yaml`, `scripts/build_antigravity_harness.py`, `.agents/hooks.json`
  - `done`: `live-activity.json`, `active-workspace.json`, `emit()` UTF-8 (`ensure_ascii=True`), `read_stdin_json()` UTF-8, `track-activity`, `exec-test --timeout` (124) y fast-path plugin implementados
  - `accept`: Hooks registran modelo real (sin inventar slots en `inherit`), paso actual y no bloquean comandos/snapshots
  - `verify`: `python scripts/install_antigravity.py --test`

- [x] **T2** `M` — Colector `office_data.py`, bundler en memoria, servidor MCP `4.1.0` y CLI `v4.1.0`
  - `role`: `role-backend-api` | `tier`: `T1 (Gemini 4 Neon)`
  - `files`: `scripts/office_data.py`, `scripts/render_office_snapshot.py`, `scripts/office_mcp_server.py`, `scripts/harness_cli.py`, `scripts/install_antigravity.py`
  - `done`: Ensamblado 100% desde componentes, resolución de `active-workspace.json`, métricas reales de modelos (`real_model_runs`) y loop MCP seguro
  - `accept`: `render_office_snapshot.py` genera HTML válido sin `assets/office_template.html`
  - `verify`: `python scripts/harness_cli.py status; python scripts/harness_cli.py cost-report`

- [x] **T3** `M` — Refactor modular en 15 componentes (`assets/office/`) 100% producción sin Demo ni `Vida ON/OFF`
  - `role`: `role-ux-ui` | `tier`: `T1 (Gemini 4 Neon)`
  - `files`: `assets/office/index.html`, `assets/office/components/*`, `assets/office/styles/*`, `assets/office/js/*`
  - `done`: 15 componentes `<220` líneas, handshake SEP-1865 + polling 2s, vida autónoma permanente con handoffs `caller -> callee`, eliminación total de `office_template.html`
  - `accept`: JS pasa `node --check`; sin `simulateAgentWork`/`toggleLife`/`[Demo]`
  - `verify`: `python scripts/render_office_snapshot.py --workspace . --compact --out office_check.html`

- [x] **T4** `S` — Suite de pruebas automatizadas en `scripts/test_hooks.py` (delegado a `tester` · `flash`)
  - `role`: `tester` | `tier`: `T1 (Gemini 4 Neon)`
  - `files`: `scripts/test_hooks.py`
  - `done`: Tests cubren 15 componentes, ausencia de `office_template.html`, SEP-1865, `emit()` UTF-8, `live-activity.json`, `active-workspace.json`, `exec-test --timeout 1` (124) y modelos reales
  - `accept`: `python scripts/install_antigravity.py --test` con 0 fallos
  - `verify`: `python scripts/install_antigravity.py --test`

- [x] **T5** `S` — Documentación v4.1 en `README.md` y `docs/` (delegado a `doc-writer` · `flash_lite`)
  - `role`: `doc-writer` | `tier`: `T0 (Gemini 4 Hydrogen)`
  - `files`: `README.md`, `docs/OFICINA-VIRTUAL.md`, `docs/GUIA-RAPIDA.md`, `docs/ARQUITECTURA-Y-CUSTOMIZACION.md`
  - `done`: Documentación actualizada con arquitectura modular, telemetría en vivo, modelos reales y anti-cuelgues
  - `accept`: Coherencia 100% con v4.1 y enlaces válidos
  - `verify`: `python scripts/install_antigravity.py --check`

- [x] **T6** `S` — Revisión adversarial (`critic` · `pro`), corrección de hallazgos, build final y cierre G5–G7
  - `role`: `critic` | `tier`: `T2 (Gemini 4 Carbon)`
  - `files`: `harness/state/PROGRESS.md`, `harness/state/DECISIONS.md`, `harness/feedback/LESSONS.md`
  - `done`: Hallazgos de `critic` corregidos, build + plugin global sincronizados y todos los checks en verde
  - `accept`: `--check`, `--test`, `run_evals_offline.py` y `cost-report` con exit code 0
  - `verify`: `python scripts/install_antigravity.py --check; python scripts/install_antigravity.py --test; python scripts/run_evals_offline.py`

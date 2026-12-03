# Tasks — studio-design-effort-v42

- [x] **T1** `M` — Niveles de esfuerzo `Bajo → Muy Alto`, 3 subagentes y 6 skills nuevas
  - `role`: `role-developer` | `tier`: `T1 (Gemini 4 Neon · Medio)`
  - `files`: `scripts/extra_pack_v4.py`, `harness/models/routing.yaml`, `scripts/build_antigravity_harness.py`, `scripts/run_evals_offline.py`, `scripts/agy_hooks_src.py`
  - `done`: 15 subagentes, 43 skills, `very_high / Muy Alto` en `routing.yaml` y `effort`/`effort_es` en hooks
  - `accept`: `validate.py` y `run_evals_offline.py` aprueban 15 subagentes y 43 skills
  - `verify`: `python scripts/install_antigravity.py --check; python scripts/run_evals_offline.py`

- [x] **T2** `M` — Colector `office_data.py`, servidor MCP `4.2.0` y CLI para 42 especialistas y esfuerzos
  - `role`: `role-backend-api` | `tier`: `T1 (Gemini 4 Neon · Medio)`
  - `files`: `scripts/office_data.py`, `scripts/office_mcp_server.py`, `scripts/harness_cli.py`
  - `done`: 42 `STAFF_DEFS` con esfuerzos y paleta sobria sin emojis; `route` y `models` muestran `Bajo → Muy Alto`
  - `accept`: `harness_cli route --criticality critical` devuelve `T3 / very_high (Muy Alto)`
  - `verify`: `python scripts/harness_cli.py models; python scripts/harness_cli.py route "audit prod iam" --criticality critical`

- [x] **T3** `M` — Rediseño *Architectural Studio* (anti-IA, cero emojis) en los 15 componentes de `assets/office/`
  - `role`: `role-ux-ui` | `tier`: `T1 (Gemini 4 Neon · Medio)`
  - `files`: `assets/office/index.html`, `assets/office/components/*`, `assets/office/styles/*`, `assets/office/js/*`
  - `done`: 15 archivos `<220` líneas, paleta Zinc/Stone + Forest Teal (`#0f766e`), cero emojis en UI/canvas, 42 `SEAT_SPOTS` sin solape (`dist >= 1.15`), badge `Modelo · Esfuerzo`
  - `accept`: Bundler + `node --check` en 0 errores y 0 emojis detectados
  - `verify`: `python scripts/render_office_snapshot.py --workspace . --compact --out office_studio_check.html`

- [x] **T4** `S` — Suite de pruebas v4.2 en `scripts/test_hooks.py` (`tester` · `flash`)
  - `role`: `tester` | `tier`: `T1 (Gemini 4 Neon · Medio)`
  - `files`: `scripts/test_hooks.py`
  - `done`: Aserciones para 42 especialistas, 15 subagentes, 43 skills, `very_high / Muy Alto`, cero emojis y distancia `>= 1.1` entre los 42 `SEAT_SPOTS`
  - `accept`: `python scripts/install_antigravity.py --test` con 0 fallos
  - `verify`: `python scripts/install_antigravity.py --test`

- [x] **T5** `S` — Documentación v4.2 en `README.md` y `docs/` (`doc-writer` · `flash_lite`)
  - `role`: `doc-writer` | `tier`: `T0 (Gemini 4 Hydrogen · Bajo)`
  - `files`: `README.md`, `docs/CATALOGO-AGENTES.md`, `docs/OFICINA-VIRTUAL.md`, `docs/GUIA-RAPIDA.md`, `docs/ARQUITECTURA-Y-CUSTOMIZACION.md`
  - `done`: Docs reflejan 42 especialistas, 15 subagentes, 43 skills, esfuerzos `Bajo → Muy Alto` y estudio Architectural Studio
  - `accept`: Coherencia 100% con código v4.2
  - `verify`: `python scripts/install_antigravity.py --check`

- [x] **T6** `S` — Revisión adversarial (`critic` · `pro`), cierre G5–G7 y verificación total
  - `role`: `critic` | `tier`: `T2 (Gemini 4 Carbon · Alto)`
  - `files`: `harness/state/PROGRESS.md`, `harness/state/DECISIONS.md`, `harness/feedback/LESSONS.md`
  - `done`: Critic PASS, build + plugin global sincronizados, G5–G7 cerradas
  - `accept`: `--check`, `--test` (incluye validación `node --check` sobre HTML renderizado) y `run_evals_offline.py` en verde sin hallazgos bloqueantes del `critic`
  - `verify`: `python scripts/install_antigravity.py --check; python scripts/install_antigravity.py --test; python scripts/run_evals_offline.py`

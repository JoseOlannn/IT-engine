# Tasks — IT Engine Lab v4.0.0 (`harness-v4-evolution`)

- [x] **T1** `S` — Preservar estado de proyectos en `build_harness_tree` y crear artefactos SDD v4.0
  - `role`: `role-software-engineer` | `tier`: `T2 (Gemini 4 Carbon)`
  - `files`: `scripts/build_antigravity_harness.py`, `harness/specs/projects/harness-v4-evolution/*`
  - `verify`: `python scripts/install_antigravity.py --check`

- [x] **T2** `M` — Crear `scripts/extra_pack_v4.py` (8 skills + 2 subagentes), integrar en builder/hooks/evals
  - `role`: `role-developer` | `tier`: `T1 (Gemini 4 Neon)`
  - `files`: `scripts/extra_pack_v4.py`, `scripts/build_antigravity_harness.py`, `scripts/agy_hooks_src.py`, `scripts/run_evals_offline.py`
  - `verify`: `python scripts/run_evals_offline.py`

- [x] **T3** `S` — Unificar `harness_cli.py start` a `harness/specs/projects/` y añadir `wizard`
  - `role`: `role-developer` | `tier`: `T1 (Gemini 4 Neon)`
  - `files`: `scripts/harness_cli.py`
  - `verify`: `python scripts/harness_cli.py wizard --show-menu`

- [x] **T4** `M` — Mejorar Oficina Virtual 3D a v4.0 Pro (33 especialistas, estética Estudio Pro + Neon, cámara suave)
  - `role`: `role-ux-ui` | `tier`: `T1 (Gemini 4 Neon)`
  - `files`: `scripts/office_data.py`, `assets/office/*`
  - `verify`: `python scripts/render_office_snapshot.py --workspace . --out office_rendered.html`

- [x] **T5** `S` — Crear documentación estructurada en `docs/` y actualizar `README.md`
  - `role`: `doc-writer` | `tier`: `T0 (Gemini 4 Hydrogen)`
  - `files`: `docs/GUIA-RAPIDA.md`, `docs/CATALOGO-AGENTES.md`, `docs/OFICINA-VIRTUAL.md`, `docs/ARQUITECTURA-Y-CUSTOMIZACION.md`, `README.md`
  - `verify`: `python scripts/install_antigravity.py --test`

- [x] **T6** `S` — Expandir tests v4.0, reconstruir, sincronizar artefacto y cerrar G7
  - `role`: `tester` | `tier`: `T1 (Gemini 4 Neon)`
  - `files`: `scripts/test_hooks.py`, `harness/state/PROGRESS.md`, `harness/feedback/LESSONS.md`
  - `verify`: `python scripts/install_antigravity.py --test`

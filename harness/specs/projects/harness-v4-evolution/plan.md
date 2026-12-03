# Plan Técnico — IT Engine Lab v4.0.0 (`harness-v4-evolution`)

## 1. Arquitectura & Módulos

- **Módulo de expansión (`scripts/extra_pack_v4.py`)**: define `EXTRA_SKILLS_V4` (8 skills: 7 `role-*` + `quickstart`) y `EXTRA_AGENTS_V4` (2 subagentes: `debugger`, `performance-profiler`) con validación estricta de frontmatter y herramientas permitidas en Antigravity.
- **Constructor (`scripts/build_antigravity_harness.py`)**:
  - `build_harness_tree(dst_harness, preserve_user_state=True)` respalda y restaura `specs/projects/`, `PROGRESS.md`, `DECISIONS.md` y `LESSONS.md`.
  - Router `AGENTS.md` actualizado a `v4.0.0` manteniendo `<= 24,000` bytes.
- **Hooks & Telemetría (`scripts/agy_hooks_src.py`, `scripts/office_data.py`)**:
  - Detección extendida para los 33 especialistas, `ACTIVITY_FEED`, y conteo real por rol/herramienta.
- **CLI Unificado (`scripts/harness_cli.py`)**:
  - `start <slug> <brief>` escribe en `harness/specs/projects/<slug>/` y actualiza `project:` + `slug:` en `PROGRESS.md`.
  - `wizard [--show-menu]` guía paso a paso en español.
- **Oficina Virtual 3D v4.0 (`assets/office/`)**:
  - 6 módulos (`< 350` líneas cada uno) con 33 escritorios/estaciones sin solapamiento, nuevo hub **AI & Automation**, mobiliario Studio Pro + partículas Neon, 5 accesorios nuevos y cámara suave con filtros de sala.
- **Documentación (`docs/` + `README.md`)**:
  - `docs/GUIA-RAPIDA.md`, `docs/CATALOGO-AGENTES.md`, `docs/OFICINA-VIRTUAL.md`, `docs/ARQUITECTURA-Y-CUSTOMIZACION.md`.

## 2. Asignación de Tiers Gemini 4

- Planeación, arquitectura, security & debugging profundo: `Gemini 4 Carbon` (`T2`).
- Implementación UI/Backend/QA/AI/Automation/DBA & Profiling: `Gemini 4 Neon` (`T1`) / `Argon` (`T1_fast`).
- Documentación `docs/` & `/retro`: `Gemini 4 Hydrogen` (`T0`).

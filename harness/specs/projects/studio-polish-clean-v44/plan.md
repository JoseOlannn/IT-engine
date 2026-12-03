# Plan Técnico — studio-polish-clean-v44 (v4.4.0)

## Arquitectura y Stack
- **Motor compartido (`scripts/routing_engine.py`)**: Python 3 stdlib sin dependencias externas; importado por `agy_hooks_src.py`, `harness_cli.py`, `render_office_snapshot.py` y `office_data.py` (sincronizado en `.agents/scripts/` y `plugin/it-engine-lab/scripts/`).
- **Oficina Virtual Modular (`assets/office/`)**: 17 módulos (`index.html`, 3 componentes HTML, 2 hojas CSS, 11 JS incluyendo `js/renderer-details.js`) ensamblados en memoria por `render_office_snapshot.py` y servidos en vivo por `office_mcp_server.py` (SEP-1865) o `harness_cli.py office --serve`.
- **Gobernanza y CI**: Repositorio Git local en rama `main`, `.gitignore` seguro, pre-commit `it_engine_pre_commit.py` y pipeline `.github/workflows/ci.yml`.

## Orden de Entrega
1. `scripts/routing_engine.py` + corrección de sincronización (`agy_hooks_src.py`, `office_data.py`, `render_office_snapshot.py`, `harness_cli.py`, `office_mcp_server.py`, `build_antigravity_harness.py`, `phase6_review_committee.py`).
2. Mejora visual Architectural Studio (`assets/office/` — 17 módulos `< 220` líneas, 0 emojis) + `mcp-bridge.js` sin pin `workspace_path`.
3. Inicialización Git + `.gitignore` + `.github/workflows/ci.yml` + `install-git-hooks` + rebuild completo.
4. Pruebas (`tester`, `flash`), documentación (`doc-writer`, `flash_lite`), verificación interactiva Chrome (`browser`), auditoría (`critic`, `pro`), cierre `G6/G7` y commit local limpio.

## Enrutamiento Gemini 4 (`harness/models/routing.yaml`)
- Orquestación / Spec / Plan / Critic (`G2`, `G3`, `G6`): `Gemini 4 Carbon` (`T2`, `pro`)
- Implementación / Tests / Browser QA (`T1`..`T5`): `Gemini 4 Neon` (`T1`, `flash`)
- Documentación y artefactos de cierre (`T6`): `Gemini 4 Hydrogen` (`T0`, `flash_lite`)

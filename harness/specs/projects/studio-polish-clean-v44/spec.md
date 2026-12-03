# Spec — studio-polish-clean-v44 (IT Engine Lab v4.4.0)

- **Fecha**: 2026-12-03
- **Estado**: Validado (Fase 2 PASS · Implementación en curso)
- **Criticidad**: `medium`

## Objetivo y Alcance
Resolver de raíz los fallos de sincronización en vivo entre los hooks del workspace y la Oficina Virtual MCP (`plugin_data` vs `plugin-data`, anclaje de `workspace_path`, y persistencia del esfuerzo adaptativo por turno), elevar el oficio visual del Architectural Studio sin saturación, unificar el motor de ruteo adaptativo (`scripts/routing_engine.py`), inicializar Git local con guard de pre-commit y CI, y validar la UI interactivamente en navegador real.

## Requerimientos Funcionales
- [x] **RF1 — Sincronización real en vivo (`plugin_data` + `mcp-bridge.js`)**: Unificar escritura/lectura de `active-workspace.json` entre `plugin_data` (underscore, ruta real de Antigravity) y `plugin-data` (legacy) preservando aislamiento en tests; eliminar el pin `workspace_path` en `mcp-bridge.js` y seguir el workspace más reciente en cada poll (`1500 ms`).
- [x] **RF2 — Persistencia del esfuerzo adaptativo por turno**: Conservar `prompt_tier`/`prompt_effort`/`prompt_effort_es`/`prompt_model`/`prompt_slot` durante llamadas subsecuentes con `inherit` en el mismo turno (permitiendo escalado de especialista superior como `T3`) hasta que `stop-gate` devuelva el estado a `idle`.
- [x] **RF3 — Motor único `scripts/routing_engine.py` y paridad de agentes/workflows**: Centralizar `classify_task_effort`, `classify_work`, `TIER_TABLE`, `CRITICAL_TOUCHES` y resolvedores de `plugin_data`; emitir `model:` explícito en todos los 15 subagentes (`.agents/agents/*.md`) y alinear `phase6_review_committee.py` (`eval_model = "pro"`).
- [x] **RF4 — Architectural Studio Craft (17 módulos `< 220` líneas, 0 emojis)**: Extraer `assets/office/js/renderer-details.js` (ventanas con haces de luz, escritorios con patas/sillas/sombras, alfombras, plantas en capas, halos cálidos), posturas sentado/de pie + barra de progreso en `renderer-agents.js`, alto responsivo `100vh` y banner de handoff + botón de copia reset en `ui-flow.js`.
- [x] **RF5 — Git local + Pre-Commit Secret Guard + GitHub Actions CI + QA Browser**: Inicializar `.git` (`main`), `.gitignore`, `.github/workflows/ci.yml`, hook `pre-commit` y verificar visualmente en Chrome real via subagente `browser`.

## Criterios de Aceptación
- [x] `python scripts/install_antigravity.py --check` devuelve `14 pass, 0 warn, 0 fail`.
- [x] `python scripts/install_antigravity.py --test` pasa al 100% (`212 passed, 0 failed`, incluyendo `node --check` sobre JS embebido y MCP stdio).
- [x] `python scripts/run_evals_offline.py` pasa `8/8`.
- [x] Todos los 17 archivos bajo `assets/office/` tienen `< 220` líneas y `0` emojis.
- [ ] **UNVERIFIED (Bloqueo de entorno host)**: Verificación visual interactiva con subagente `browser` sobre `http://127.0.0.1:8765/` (`chrome_devtools` no pudo conectar por falta de `DevToolsActivePort` — `chrome://inspect/#remote-debugging` deshabilitado en el equipo).

## Revisión Fase 2 y Auditoría G6
- Sin `[NEEDS CLARIFICATION]` pendientes; requerimientos, rutas de archivos y comandos de verificación completamente acotados según aprobación del usuario.
- `run_evals_offline.py` aislado en `tempfile.TemporaryDirectory()` para idempotencia continua (`8/8`).
- `chrome_devtools` marcado `UNVERIFIED` de forma explícita por ausencia de `DevToolsActivePort` en el entorno del host.

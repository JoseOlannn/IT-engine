# Test Plan — studio-design-effort-v42 (v4.2.0)

## 1. Alcance y Criticidad
- **Proyecto**: IT Engine Lab v4.2.0 (Architectural Studio, Escala de Esfuerzo `Bajo -> Muy Alto`, 42 especialistas, 15 subagentes, 43 skills).
- **Criticidad**: Media (`criticality: medium`).
- **Modo de repositorio**: Workspace local sin `.git` inicializado (verificación basada en archivos en disco, `--check`, `--test`, `run_evals_offline.py` y revisión adversarial `critic` en lugar de `git diff <base>...HEAD`).

## 2. Matriz de Pruebas (Fase 6)
| ID | Tipo | Qué valida | Comando exacto | Criterio de éxito |
|---|---|---|---|---|
| TP-01 | Doctor & Integridad | Constitución, router (`AGENTS.md <= 24000B`), 11 reglas, 15 subagentes, 43 skills, 108 reglas críticas, `routing.yaml`, 3 workflows, 15 módulos `assets/office/`, hooks simulados | `python scripts/install_antigravity.py --check` | `14 pass, 0 warn, 0 fail` (workspace y plugin) |
| TP-02 | Unit + Integración + JS | 202 aserciones: guardrails, `.env`, filtros pytest, paridad 1-a-1 `STAFF_DEFS == DEFAULT_STAFF` (42), `effort_es` (`Bajo -> Muy Alto`), propagación `T3`, `stop-gate` reset, 0 emojis, distancia `>= 1.1` en `SEAT_SPOTS`, `< 220` líneas, `node --check` | `python scripts/install_antigravity.py --test` | `202 passed, 0 failed` |
| TP-03 | Evals Comportamentales | Gobernanza, secretos, regla Art. I `UNVERIFIED`, critical-action gate, routing Gemini 4 (`T0 -> T3`), contratos G6, AST workflows, descubribilidad `43` skills / `15` subagentes | `python scripts/run_evals_offline.py` | `8/8 passed` |
| TP-04 | CLI Routing Crítico | Clasificación `T3 / very_high (Muy Alto)` con `/boost` en tareas críticas `prod`/`iam` | `python scripts/harness_cli.py route "audit prod iam" --criticality critical` | Salida contiene `T3`, `very_high`, `Muy Alto`, `pro` |
| TP-05 | Renderizado & JS | Compilación de snapshot HTML sin placeholders + `node --check` | `python scripts/render_office_snapshot.py --workspace . --compact` | Exit 0, HTML autocontenido válido |

## 3. Límite Conocido (Aceptación Interactiva)
- El render visual en tiempo real dentro de Chromium / panel MCP `aux_pane` requiere la sesión interactiva de Antigravity o el servidor local (`python scripts/harness_cli.py office --serve --open`); la sintaxis JS, estructura DOM, protocolo SEP-1865 (`mcp-bridge.js`) y payload `office_mcp_server.py` quedan verificados de forma determinista por TP-02 y TP-05.

# Spec — office-live-v41 (IT Engine Lab v4.1 Live Production Office)

- **Proyecto**: IT Engine Lab v4.1 Live Office (`office-live-v41`)
- **Fecha**: 2026-12-02
- **Estado**: Aprobado (G1/G2 passed)
- **Criticidad**: `high` (afecta hooks de seguridad/ciclo de vida, servidor MCP App y UI en vivo)

## Objetivo
Corregir todos los bugs reportados en la Oficina Virtual y el harness:
1. Eliminar el estado muerto `"Sin proyecto activo"` mediante puntero atómico de workspace activo (`active-workspace.json`) y fallback inteligente a Modo Tarea Rápida con nombre de workspace y rama.
2. Conectar la Oficina Virtual en **producción y tiempo real** vía handshake **MCP Apps SEP-1865** (`ui/initialize` + polling `office_get_state` cada 2s) y polling HTTP `/api/state` cada 2s, mostrando paso actual (`update_steps`/`update_focus`), agente activo y archivo/comando en curso.
3. Registrar y visualizar el uso real de modelos Gemini 4 (`flash_lite -> Hydrogen`, `flash -> Argon/Neon`, `pro -> Carbon`, `inherit -> Orquestador`) en `audit.jsonl`, `live-activity.json`, barra superior, personajes y pestaña **Modelos**.
4. Eliminar por completo el modo `[Demo]` (`simulateAgentWork`) y el botón `🎭 Vida: ON/OFF`: la vida autónoma está **siempre activa** en producción, incluyendo desplazamientos físicos `caller -> callee` cuando un agente consulta o delega a otro y rutinas autónomas de descanso (café, sofá lounge, estanque koi, chat) cuando un especialista queda libre.
5. Eliminar cuelgues/bloqueos en hooks y subprocesos (`exec-test` timeout 120s, `write_snapshot` con throttle Git 30s, `run_syntax_check` timeout 5s, fast-path `<20ms` de deduplicación plugin y cierre limpio del loop MCP).
6. Eliminar por completo el monolito `assets/office_template.html` y refactorizar `assets/office/` en 15 componentes modulares `< 220` líneas ensamblados en memoria.
7. Actualizar `office_mcp_server.py` (`4.1.0`) y `harness_cli.py` (`v4.1.0`, `33 Especialistas`, `harness/specs/projects/{slug}/`).

## Criterios de Aceptación
- `office_template.html` no existe en el repo, `.agents/assets/` ni `plugin/it-engine-lab/assets/`.
- Cada componente de `assets/office/` tiene `< 250` líneas y el bundle ensamblado pasa `node --check`.
- No existen `simulateAgentWork`, `toggleLife`, `LIFE_ON`, `#btn-life` ni `[Demo]` en la oficina.
- `agy_hooks.py` registra `live-activity.json`, `active-workspace.json` y `model_slot`/`model_name`/`tier`, y `exec-test` aborta con exit `124` al superar el timeout.
- Suite completa (`--check`, `--test`, `run_evals_offline.py`, `cost-report`) pasa con `0 fail`.

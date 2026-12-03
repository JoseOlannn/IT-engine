# Plan Técnico — office-live-v41

## Arquitectura de Telemetría y Ensamblado
- **Hooks (`scripts/agy_hooks_src.py`, `.agents/hooks.json`)**: fast-path de deduplicación en `<20ms`, puntero atómico `active-workspace.json` en `PLUGIN_DATA`, estado instantáneo `harness/state/live-activity.json` en `PreInvocation`/`PreToolUse (track-activity)`/`PostToolUse`/`Stop`, mapeo determinista de modelo Gemini 4 en `audit.jsonl`, `timeout=120s` en `exec-test`, `timeout=5s` en linters y throttle Git cada `>=30s` en `write_snapshot`.
- **Colector y Servidor (`scripts/office_data.py`, `scripts/office_mcp_server.py`, `scripts/render_office_snapshot.py`, `scripts/harness_cli.py`)**: lectura de `active-workspace.json` en `find_roots()`, lectura de `live-activity.json` + caché TTL 15s de `git log`, conteo real `finops.real_model_runs` por modelo ejecutado, ensamblado en memoria de los 15 componentes de `assets/office/` sin `office_template.html`, versión `4.1.0` y cierre limpio en MCP `EOF`.
- **Oficina Modular (`assets/office/`)**: 15 archivos (`<220` líneas c/u) repartidos en `index.html`, `components/{topbar,stage,inspector}.html`, `styles/{base,panels}.css`, `js/{config,roster,state,mcp-bridge,life,renderer-world,renderer-agents,ui-panels,main}.js`.

## Enrutamiento Multi-Modelo (Fases 5–7)
- `T2` (`pro`, Gemini 4 Carbon): Orquestador y subagente `critic` para revisión adversarial.
- `T1` (`flash`, Gemini 4 Neon/Argon): subagente `tester` para expandir `scripts/test_hooks.py`.
- `T0` (`flash_lite`, Gemini 4 Hydrogen): subagente `doc-writer` para actualizar `README.md` y `docs/`.

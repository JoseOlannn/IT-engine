# Arquitectura, Multi-IDE y Cómo Extender el Harness (`v4.6.0`)

## Estructura del Repositorio y Componentes Clave

- **`AGENTS.md` / `GEMINI.md` / `CONSTITUTION.md`** — reglas siempre activas (11 Artículos), router y tabla de roles.
- **`harness/models/routing.yaml` y `scripts/routing_engine.py`** — motor único y unificado de enrutamiento adaptativo multi-runtime y niveles de esfuerzo Gemini 4 (`Bajo` → `Muy Alto`), gestionando sincronización y persistencia por turno.
- **`scripts/agy_hooks_src.py`** — guardrails (`108` reglas deny/ask), filtro de tests, auditoría en vivo (`audit.jsonl` con rotación automática a 500 eventos y deduplicación de `event: "route"` en ventana de 30s).
- **`scripts/office_data.py`, `scripts/render_office_snapshot.py`, `scripts/office_mcp_server.py`** — soporte de datos (`health`, `finops` sobre ventana móvil de 80 eventos) y servidor MCP de la Oficina Virtual con sincronización `plugin_data` / `active-workspace.json`.
- **`scripts/harness_cli.py`** — CLI multi-entorno con diagnóstico en vivo, plantillas de arranque y reinicio real de protocolos (`wizard`, `health [--json]`, `start [--template default|api|web|data|iac]`, `reset [--idle]`, `cost-report`, `install-git-hooks`, `models`, `route`, `guard`, `status`, `office`).
- **`assets/office/`** — código fuente modular de la Oficina Virtual (Architectural Studio) en **18 módulos** (`<220` líneas c/u, cero emojis, logo SVG propio en topbar y Flujo 2D, rotación 360° real, zoom `+`/`-`, `WASD` rotado y módulo `ui-finops.js`).
- **Control de Versiones y CI**: Repositorio Git en rama `main`, hook `pre-commit` de protección de secretos y pipeline de CI en `.github/workflows/ci.yml`.

---

## Llevar el harness a otros repositorios y editores

```powershell
# Inyecta puentes Multi-IDE + scripts hermanos y Oficina Virtual autocontenida
python scripts/install_antigravity.py --ide-into "C:\ruta\a\tu\repo"

# Copia el harness autónomo completo dentro de otro repo
python scripts/install_antigravity.py --into "C:\ruta\a\tu\repo"

# Instala bloqueo pre-commit y configuración de Git en otro repo
python scripts/harness_cli.py install-git-hooks --workspace "C:\ruta\a\tu\repo"
```

---

## Características clave de v4.6.0 (Oficina 3D Pro, `--ide-into` Completo & Plantillas)

1. **Oficina Virtual 360° Real con Logo Propio y `ui-finops.js`:** Emblema SVG de IT Engine Lab integrado, controles zoom `-`/`+` y rotación `Rot -45`/`+45`/`0 deg`, muro norte segmentado, `WASD` adaptado al ángulo de cámara y pestaña FinOps con cambios recientes `T0..T3`.
2. **Salud Viva y Preservación de Telemetría (`harness_cli.py health`):** Consulta en tiempo real el latido de hooks, sincronización `plugin_data`/`plugin-data`, transiciones `event: "route"` deduplicadas y despachos por modelo. Además, `build_antigravity_harness.py` (`preserve_user_state=True`) conserva `audit.jsonl`, `live-activity.json` y `last-test-output.log` entre reconstrucciones, mientras `validate.py` corre simulaciones con `IT_ENGINE_LAB_AUDIT=0`.
3. **Portabilidad Real en `--ide-into`:** Copia todos los scripts hermanos y `assets/office/` al repositorio destino para que `harness_cli.py health` y `office --serve` funcionen sin errores de importación.
4. **Plantillas SDD en `start --template` y Rotación Automática de Logs:** Permite iniciar proyectos `api`, `web`, `data` o `iac` con requisitos y tareas iniciales listos, mientras `audit.jsonl` se recorta automáticamente al superar 128 KB / 550 líneas manteniendo los 500 eventos más recientes.
5. **Motor Único de Ruteo (`scripts/routing_engine.py`):** Centraliza la clasificación de esfuerzo, tablas de tiers y declaración explícita de `model:` en los 15 subagentes (`eval_model = "pro"`).
6. **Reinicio real de protocolos (`python scripts/harness_cli.py reset` / `start`):** Restablece el proyecto actual a Fase 1 con todas las compuertas `G1..G7` en estado `pending`.
7. **Esfuerzo Adaptativo por Complejidad (`Bajo → Muy Alto`):** Ajuste automático del conocimiento Gemini 4 (`T0 Hydrogen` a `T3 Carbon + /boost`) según cada tarea en `routing.yaml`.
8. **Protecciones del Sistema:** Bloqueo pre-commit de secretos, CI automático, timeout de 120s en `exec-test`, throttle de Git de 30s en snapshots y cierre limpio en MCP.

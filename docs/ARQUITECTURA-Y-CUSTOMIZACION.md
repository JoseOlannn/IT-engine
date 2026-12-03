# Arquitectura, Multi-IDE y Cómo Extender el Harness (`v4.5.0`)

## Estructura del repositorio y Componentes Clave

- **`AGENTS.md` / `GEMINI.md` / `CONSTITUTION.md`** — reglas siempre activas (11 Artículos), router y tabla de roles.
- **`harness/models/routing.yaml` y `scripts/routing_engine.py`** — motor único y unificado de enrutamiento adaptativo multi-runtime y niveles de esfuerzo Gemini 4 (`Bajo` → `Muy Alto`), gestionando sincronización y persistencia por turno.
- **`scripts/agy_hooks_src.py`** — guardrails (`108` reglas deny/ask), filtro de tests y auditoría en vivo (`audit.jsonl`, incluyendo eventos `event: "route"` por cada cambio de prompt).
- **`scripts/office_data.py`, `scripts/render_office_snapshot.py`, `scripts/office_mcp_server.py`** — soporte de datos (`health`, `finops` sobre ventana móvil de 80 eventos en `audit.jsonl`) y servidor MCP de la Oficina Virtual con sincronización robusta `plugin_data` / `active-workspace.json`.
- **`scripts/harness_cli.py`** — CLI multi-entorno con diagnóstico en vivo y reinicio real de protocolos (`wizard`, `health [--json]`, `start`, `reset`, `cost-report`, `install-git-hooks`, `models`, `route`, `guard`, `status`, `office`).
- **`assets/office/`** — código fuente modular de la Oficina Virtual (Architectural Studio) en **17 módulos** (`<220` líneas c/u, sin emojis, paleta Neutros Stone/Zinc + Forest Teal, incluyendo `renderer-details.js` para luces, escritorios con patas y alfombras, y `renderer-agents.js` con posturas y barras de progreso), ensamblados en memoria, con **Modo Enfoque**, **Auto-Sala** y **Vista Dual 3D/2D**.
- **Control de Versiones y CI**: Repositorio Git local (`main`), hook `pre-commit` de protección de secretos y pipeline de CI en `.github/workflows/ci.yml`.

---

## Llevar el harness a otros repositorios y editores

```powershell
# Inyecta puentes para VS Code (MCP + Tasks + Copilot), Cursor (.cursor/mcp.json + 12 .mdc) y Gemini CLI
python scripts/install_antigravity.py --ide-into "C:\ruta\a\tu\repo"

# Copia el harness autónomo completo dentro de otro repo
python scripts/install_antigravity.py --into "C:\ruta\a\tu\repo"

# Instala bloqueo pre-commit y configuración de Git en otro repo
python scripts/harness_cli.py install-git-hooks --workspace "C:\ruta\a\tu\repo"
```

---

## Características clave de v4.5.0 (Oficina 3D Real, Salud Viva & Ruteo Unificado)
1. **Oficina Virtual 360° Real y Plano Limpio:** `pushPrism()` realiza culling dinámico en los 4 cuadrantes (`Rot -45`/`Rot +45`/`0 deg` y `Q`/`E`), con el Patio Jardín completamente libre de escritorios y sillas.
2. **Salud Viva y Preservación de Telemetría (`harness_cli.py health`):** Consulta en tiempo real el latido de hooks, sincronización `plugin_data`/`plugin-data`, transiciones `T0..T3` (`event: "route"`) y despachos por modelo. Además, `build_antigravity_harness.py` (`preserve_user_state=True`) conserva `audit.jsonl`, `live-activity.json` y `last-test-output.log` entre reconstrucciones, mientras `validate.py` corre simulaciones con `IT_ENGINE_LAB_AUDIT=0`.
2. **Sincronización en Vivo Robusta (`plugin_data` + `mcp-bridge.js`):** Lectura/escritura unificada de `active-workspace.json` con polling cada 1.5s sin bloqueo de workspace y persistencia de esfuerzo adaptativo por turno.
3. **Reinicio real de protocolos (`python scripts/harness_cli.py reset` / `start`):** Restablece el proyecto actual a Fase 1 con todas las compuertas `G1..G7` en estado `pending` y limpia la actividad en vivo.
4. **Oficina Virtual Limpia sin Saturación (17 módulos `< 220` líneas):**
   - **Módulo `renderer-details.js`:** Ventanas con haces de luz diurna, escritorios con patas y sillas ergonómicas, alfombras y plantas en capas.
   - **Modo Enfoque por defecto:** Oculta las 42 etiquetas fijas, mostrando etiquetas únicamente en agentes activos o en hover, y atenuando los inactivos (botón **`Enfoque / Todos (42)`**).
   - **Auto-Sala:** Centra automáticamente la cámara en el agente activo.
   - **Vista Dual `Estudio 3D / Flujo 2D` (`ui-flow.js`):** Alterna entre la vista espacial 3D y un diagrama de flujo 2D limpio con el pipeline `G1 → G7`.
5. **Esfuerzo Adaptativo por Complejidad (`Bajo → Muy Alto`):** Ajuste automático del modelo y conocimiento Gemini 4 (`T0 Hydrogen` a `T3 Carbon + /boost`) según la naturaleza exacta de la tarea en `routing.yaml`.
6. **Modos en Vivo Múltiples:** Panel MCP en vivo en Antigravity (`EN VIVO`), servidor local en navegador (`--serve --open`) y artefacto estático en chat.
7. **Protecciones del Sistema:** Bloqueo pre-commit de secretos, CI robusto, timeout de 120s en `exec-test`, throttle de Git de 30s en snapshots y cierre limpio en MCP.

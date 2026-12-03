# Oficina Virtual — Architectural Studio (`v5.0.0 Enterprise`)

Visualiza en tiempo real a los **51 especialistas del equipo** en **7 departamentos** (incluyendo el ala **Growth, Marketing y Negocio**), su colaboración física autónoma y los niveles de esfuerzo de Gemini 4.

---

## Modos de Uso y Visualización

Puedes utilizar la Oficina Virtual de 3 formas distintas según tus necesidades:

1. **Panel MCP en Vivo (en Antigravity):**
   - Escribe `/virtual-office` en el chat o haz clic en **`EN VIVO`** en el panel lateral de Antigravity.
   - Sincroniza al instante mediante el protocolo MCP y `plugin_data` / `active-workspace.json`. El puente `mcp-bridge.js` consulta `office_get_state` cada **1.5 segundos** sin bloqueo de workspace, permitiendo lectura concurrente limpia y persistencia del esfuerzo adaptativo por turno (`inherit`).
2. **Servidor Local en Navegador:**
   - Ejecuta en tu terminal:
     ```powershell
     python scripts/harness_cli.py office --serve --open
     ```
   - Abre un servidor HTTP local con polling cada 1.5s para ver el estudio en tiempo real en tu navegador web.
3. **Artefacto Estático en el Chat (`it-engine-office.html`):**
   - Una foto fija interactiva del estado del estudio en el instante exacto en que se generó el artefacto.

---

## Características de Architectural Studio (`v5.0.0`)

1. **Rediseño Anti-IA / Anti-Slop y Logo Propio Integrado (18 módulos `< 220` líneas bajo `assets/office/`):** Paleta arquitectónica calmada en Neutros Stone/Zinc con un único acento **Forest Teal** (`#0f766e` en modo día / `#2dd4bf` en modo noche), emblema SVG propio incrustado en barra superior y Flujo 2D, y **cero emojis** en toda la interfaz.
2. **Rotación 3D Real 360°, Zoom `+`/`-` y Teclado Rotado:** `pushPrism()` calcula las 4 caras laterales con *back-face culling* según `CAM.angle` sobre un muro norte segmentado en 3 tramos; incluye botones **`Rot -45` / `Rot +45` / `0 deg`**, zoom **`-` / `+`**, `Q`/`E` y paneo `WASD`/flechas rotado al ángulo actual de cámara. El **Patio Jardín** queda completamente despejado (mesa de Archivo reubicada al corredor exterior y barra de Café separada de racks).
3. **Salud Viva y Pestaña FinOps Modular (`ui-finops.js` y `STATE.health`):** Muestra el último pulso de hooks (`ACTIVO` / `EN ESPERA`), despachos reales por slot y los últimos cambios de esfuerzo (`T0..T3` sobre ventana móvil de los últimos 80 eventos de `audit.jsonl`).
4. **Módulo Detallado `renderer-details.js`:** Renderiza ventanas con haces de luz diurna conscientes del ángulo de cámara, escritorios con patas estilizadas y sillas ergonómicas, alfombras de área, plantas en capas con macetas y halos cálidos en las salas.
5. **Posturas en `renderer-agents.js` y Animaciones:** Soporte para estados sentado y de pie con tecleo animado y barra de progreso en agentes activos.
6. **Modo Enfoque por Defecto:** Oculta las 51 etiquetas fijas del mapa para evitar saturación visual; muestra etiquetas únicamente en agentes activos o en hover, y atenúa los inactivos con el botón **`Enfoque`** (más botón dedicado **`Negocio & GTM`** en `#room-bar`).
7. **Auto-Sala:** Centra automáticamente la cámara en la sala del agente activo (se libera en cuanto mueves el mapa manualmente).
8. **Vista Dual `Estudio 3D / Flujo 2D` (`ui-flow.js`):** Alterna entre la vista tridimensional del estudio y un flujo 2D limpio con el pipeline de fases `G1 -> G7`, estado de hooks, medidor de esfuerzo y tarjetas de especialistas activos.
9. **Vida Autónoma y Colaboración Física:** Cuando un agente consulta o delega a otro (`caller -> callee`), camina físicamente hacia su compañero con un haz animado; los agentes libres descansan en el sofá lounge, toman café o pasean por el estudio.
10. **Protecciones del Sistema:** Concurrencia segura, rotación automática de `audit.jsonl` (límite de 500 líneas) y cierre limpio en MCP.

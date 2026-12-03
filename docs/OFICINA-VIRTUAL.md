# Oficina Virtual — Architectural Studio (`v4.5.0`)

Visualiza en tiempo real a los **42 especialistas del equipo**, en qué sala trabajan, qué archivo o skill acaban de ejecutar, su colaboración física autónoma y los niveles de esfuerzo de Gemini 4.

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

## Características de Architectural Studio (`v4.5.0`)

1. **Rediseño Anti-IA / Anti-Slop & Oficina Limpia sin Saturación (17 módulos bajo `assets/office/`):** Paleta arquitectónica calmada en Neutros Stone/Zinc con un único acento **Forest Teal** (`#0f766e` en modo día / `#2dd4bf` en modo noche), tipografía limpia y **cero emojis** en toda la interfaz.
2. **Rotación 3D Real 360° y Plano sin Colisiones (`renderer-world.js`, `renderer-details.js`, `main.js`):** `pushPrism()` calcula las 4 caras laterales con *back-face culling* según `CAM.angle` e interpolación suave `CAM.targetAngle`, con botones **`Rot -45` / `Rot +45` / `0 deg`** (o `Q`/`E`). El **Patio Jardín** queda completamente despejado (mesa de Archivo reubicada al corredor exterior y barra de Café separada de racks).
3. **Tarjeta de Salud Viva (`STATE.health`) en Resumen:** Muestra el último pulso de hooks (`ACTIVO` / `EN ESPERA`), despachos reales de subagentes y clasificación de rutas `T0..T3` (sobre ventana móvil de los últimos 80 eventos de `audit.jsonl`).
4. **Módulo Detallado `renderer-details.js`:** Renderiza ventanas con haces de luz diurna conscientes del ángulo de cámara, escritorios con patas estilizadas y sillas ergonómicas, alfombras de área, plantas en capas con macetas y halos cálidos en las salas.
3. **Posturas en `renderer-agents.js` y Animaciones:** Soporte para estados sentado y de pie con typing animado, además de una barra de progreso integrada.
4. **Modo Enfoque por Defecto:** Oculta las 42 etiquetas fijas del mapa para evitar saturación visual; muestra etiquetas únicamente en agentes activos o en hover, y atenúa los inactivos. Incluye un botón superior **`Enfoque / Todos (42)`** para alternar el modo.
5. **Auto-Sala:** Centra automáticamente la cámara en la sala del agente que se encuentre trabajando activamente (se libera en cuanto mueves el mapa manualmente).
6. **Vista Dual `Estudio 3D / Flujo 2D` (`ui-flow.js`):** Alterna entre la vista tridimensional del estudio y un flujo 2D limpio con el pipeline de fases `G1 → G7`, medidor de esfuerzo adaptativo y tarjetas simplificadas de los agentes activos y relevantes.
7. **Barra Superior Simplificada y Handoff:** Incluye botón cíclico de iluminación (`Dia / Tarde / Noche`), selector de vista, estado de conexión MCP, banner de handoff y botón de copia reset.
8. **Vida Autónoma y Colaboración Física:** Cuando un agente consulta o delega a otro (`caller -> callee`), camina físicamente hacia su compañero con un haz animado. Los agentes libres descansan en el sofá lounge, toman café o pasean por el estudio.
9. **Visibilidad de Niveles de Esfuerzo Adaptativo Gemini 4:** Muestra con precisión el esfuerzo adaptativo según complejidad (`Bajo` · `Bajo-Medio` · `Medio` · `Alto` · `Muy Alto`) y slot (`Hydrogen`, `Argon`, `Neon`, `Carbon`) enrutado por `scripts/routing_engine.py`.
10. **Protecciones del Sistema:** Concurrencia segura, caché optimizada y cierre limpio en MCP.

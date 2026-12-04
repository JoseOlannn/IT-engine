# Oficina Virtual — Architectural Studio (`v5.5.0 Enterprise`)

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

## Características de Architectural Studio (`v5.5`)

1. **Estética Warm Editorial Craft (`Lumire`) 100% Unificada (18 módulos `< 220` líneas bajo `assets/office/` + `assets/logo.svg` + `assets/banner.svg`):** Paleta crema editorial (`#F6F4EE` / `#FFFDF8`), tinta espresso (`#3B2818`), verde botánico (`#5A9446`), azul cerúleo (`#5B9CE6`) y acento dorado (`#F6CE55`), mobiliario/suelo de laboratorio armonizado y **cero emojis** en toda la interfaz.
2. **Minimapa / Radar 2D Interactivo (`drawMiniMap`) + Atajos de Teclado:** Esquina superior derecha del canvas con las 7 salas, agentes activos y viewport clicable (**click-to-pan**). Atajos rápidos: `1`–`7` (enfocar sala), `Espacio` (alternar Enfoque), `F` (Estudio 3D / Flujo 2D), `/` (abrir buscador de Staff) y clic en eventos de **Actividad** (`previewFeedItem`) para resaltar al agente en el mapa.
2. **Plano Arquitectónico Real, Sillas 1-a-1 y Pasillos sin Colisiones:** `deskSlotX()` alinea a los 51 especialistas detrás de su escritorio con silla, respaldo, monitor y teclado; `planPath()` + `exitToCorridor()` enrutan por puertas y pasillos rodeando el Patio Jardín sin atravesar muros. El dock `#cam-dock` inferior izquierdo reúne **Rot -45 / 0 deg / Rot +45** y zoom **`-` / `+`** junto con paneo `WASD` rotado.
3. **Salud Viva, FinOps (`ui-finops.js`) y Botón `Verificar G1-G7`:** Muestra el último pulso de hooks (`ACTIVO` / `EN ESPERA`), despachos reales por slot, cambios recientes de esfuerzo (`T0..T3`) y el botón **`Verificar G1-G7`** conectado a `office_run_gate_check` (`/api/gates`).
4. **Módulo Detallado `renderer-details.js`:** Renderiza ventanas con haces de luz diurna conscientes del ángulo de cámara, escritorios con sillas individuales y teclados, alfombras de área, plantas con macetas y mesa de juntas.
5. **Posturas Sentadas/De Pie (`renderer-agents.js`):** Piernas flexionadas sobre la silla, brazos tecleando de forma continua hacia el teclado, mirada al monitor y caminata orientada al desplazamiento.
6. **Modo Enfoque por Defecto:** Oculta las 51 etiquetas fijas del mapa para evitar saturación visual; muestra etiquetas únicamente en agentes activos o en hover, y atenúa los inactivos con el botón **`Enfoque`** (más botón dedicado **`Negocio & GTM`** en `#room-bar`).
7. **Auto-Sala:** Centra automáticamente la cámara en la sala del agente activo (se libera en cuanto mueves el mapa manualmente).
8. **Vista Dual `Estudio 3D / Flujo 2D` (`ui-flow.js`):** Alterna entre la vista tridimensional del estudio y un flujo 2D limpio con el pipeline de fases `G1 -> G7`, estado de hooks, medidor de esfuerzo y tarjetas de especialistas activos.
9. **Vida Autónoma y Colaboración Física:** Cuando un agente consulta o delega a otro (`caller -> callee`), camina físicamente hacia su compañero con un haz animado; los agentes libres descansan en el sofá lounge, toman café o pasean por el estudio.
10. **Protecciones del Sistema:** Concurrencia segura, rotación automática de `audit.jsonl` (límite de 500 líneas) y cierre limpio en MCP.

# Oficina Virtual — Architectural Studio Control Center (`v8.2.0 Enterprise`)

Visualiza en tiempo real a los **56 especialistas del equipo** en **7 departamentos** (incluyendo el ala **Growth, Marketing y Negocio**), 6 Squads CEO (`proposal`, `launch`, `incident`, `audit-client`, `rfp`, `redteam`) y los niveles de esfuerzo de Gemini 4.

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

## Características de Architectural Studio Control Center (`v7.2`)

1. **Estética Warm Editorial Craft (`Lumire`) 100% Unificada (19 módulos `< 220` líneas bajo `assets/office/` + `assets/logo.svg` + `assets/banner.svg`):** Pabellón simétrico con columnas esquineras, ventanas Norte + Oeste, paleta crema editorial (`#F6F4EE` / `#FFFDF8`), tinta espresso (`#3B2818`), verde botánico (`#5A9446`), azul cerúleo (`#5B9CE6`) y acento dorado (`#F6CE55`), y **cero emojis** en toda la interfaz.
2. **Pantallas, Monitores y TV en 3D Real (`renderer-details.js` · `drawProjectedScreen3D` / `drawWallTv3D`):** Proyección afín (`ctx.transform`) acoplada físicamente a cada monitor y al televisor de sala de juntas con *back-face culling* 360°, peanas 3D y contenido animado sin desplazamientos al rotar la cámara.
3. **Control Center Interactivo (`ui-actions.js` + `ui-finops.js` + `state.js` · 4 dispatchers MCP compactos / 20 handlers internos + HTTP API):** Accesos rápidos **`Doctor`** y **`Handoff`**, **CEO · Squads Empresa TI** (6 squads incluyendo `RFP` y `Red Team` + edición de `BRAND-CONTEXT.md`), **Modelo Real y Cache (Antigravity / Local)** (`office_detect_runtimes` + `GET /api/runtimes`), **Auto-seguimiento multi-workspace Antigravity** (con descubrimiento SHA-256), **Selector de Proyectos SDD por botones 1-clic** (`office_switch_project`), texto libremente seleccionable en Inspector (`#ins-body`), panel **Control completo** (`auto|dev|review|research`, perfiles Hooks `minimal|standard|strict`, Checkpoints Git, Instintos `+0.1`/alta rápida y botón **`Audit /80`**), layout responsive `<= 780px` (`qa_office_playwright.py`), botón **`Abrir IDE`**, **`Exportar Reporte`** 1-clic, **ahorro FinOps USD**, **Auditar Tokens**, **Simulador dry-run de Guardrails (124 reglas)**, **`Copiar prompt`** + **`Enviar al chat`** y **Tablero Kanban SDD**.
2. **Minimapa / Radar 2D Interactivo (`drawMiniMap`) + Atajos de Teclado:** Esquina superior derecha del canvas con las 7 salas, agentes activos y viewport clicable (**click-to-pan**). Atajos rápidos: `1`–`7` (enfocar sala), `Espacio` (alternar Enfoque), `F` (Estudio 3D / Flujo 2D), `/` (abrir buscador de Staff) y clic en eventos de **Actividad** (`previewFeedItem`) para resaltar al agente en el mapa.
2. **Plano Arquitectónico Real, Sillas 1-a-1 y Pasillos sin Colisiones:** `deskSlotX()` alinea a los 56 especialistas detrás de su escritorio con silla, respaldo, monitor y teclado; `planPath()` + `exitToCorridor()` enrutan por puertas y pasillos rodeando el Patio Jardín sin atravesar muros. El dock `#cam-dock` inferior izquierdo reúne **Rot -45 / 0 deg / Rot +45** y zoom **`-` / `+`** junto con paneo `WASD` rotado.
3. **Salud Viva, FinOps (`ui-finops.js`) y Botón `Verificar G1-G7`:** Muestra el último pulso de hooks (`ACTIVO` / `EN ESPERA`), despachos reales por slot, cambios recientes de esfuerzo (`T0..T3`) y el botón **`Verificar G1-G7`** conectado a `office_run_gate_check` (`/api/gates`).
4. **Módulo Detallado `renderer-details.js`:** Renderiza ventanas con haces de luz diurna conscientes del ángulo de cámara, escritorios con sillas individuales y teclados, alfombras de área, plantas con macetas y mesa de juntas.
5. **Posturas Sentadas/De Pie (`renderer-agents.js`):** Piernas flexionadas sobre la silla, brazos tecleando de forma continua hacia el teclado, mirada al monitor y caminata orientada al desplazamiento.
6. **Modo Enfoque por Defecto:** Oculta las 56 etiquetas fijas del mapa para evitar saturación visual; muestra etiquetas únicamente en agentes activos o en hover, y atenúa los inactivos con el botón **`Enfoque`** (más botón dedicado **`Negocio & GTM`** en `#room-bar`).
7. **Auto-Sala:** Centra automáticamente la cámara en la sala del agente activo (se libera en cuanto mueves el mapa manualmente).
8. **Vista Dual `Estudio 3D / Flujo 2D` (`ui-flow.js`):** Alterna entre la vista tridimensional del estudio y un flujo 2D limpio con el pipeline de fases `G1 -> G7`, estado de hooks, medidor de esfuerzo y tarjetas de especialistas activos.
9. **Vida Autónoma y Colaboración Física:** Cuando un agente consulta o delega a otro (`caller -> callee`), camina físicamente hacia su compañero con un haz animado; los agentes libres descansan en el sofá lounge, toman café o pasean por el estudio.
10. **Protecciones del Sistema:** Concurrencia segura, rotación automática de `audit.jsonl` (límite de 500 líneas), caché `_UI_CACHE` anti-borrado en refrescos de 1.5s y cierre limpio en MCP.

---

## Matriz UX/UI: Qué es Interactivo (En Vivo) vs Qué es Visual / Decorativo

| Elemento / Zona | Tipo | Qué hace exactamente |
|---|---|---|
| **`Doctor` / `Handoff`** (topbar), **Selector de Proyecto**, **`Abrir IDE`**, y **`Ejecutar Doctor` / `Verificar G1-G7` / `PROGRESS`** (En Vivo) | **Interactivo real (MCP + `--serve`)** | Ejecuta `validate.py`, `evaluate_gates`, cambia proyecto SDD activo (`office_switch_project`), abre archivos en el IDE (`toggle-aux-pane`), genera `HANDOFF.md` y lee artefactos whitelisted en vivo |
| **`Auditar Tokens` / `Generar Handoff` / `Exportar Reporte` / `Audit /80` / `Modo`** (pestaña Modelos) | **Interactivo real (MCP + `--serve`)** | Mide tokens y ahorro FinOps USD, cambia modo operativo (`auto/dev/review/research` vía `office_set_mode`), calcula scorecard `/80` (`office_run_audit`) y exporta `PROJECT-REPORT.md` en 1 clic |
| **`Copiar prompt`** (pestaña Equipo) y **`Copiar`** (Handoff / Reset CLI) | **Interactivo real (OS Clipboard)** | Escribe directo al portapapeles nativo (Win32 `CF_UNICODETEXT` / `pbcopy` / `xclip`) vía `office_copy_text` o `/api/copy` + fallback seleccionable |
| **`Enviar al chat`** (pestaña Equipo) | **Interactivo real (MCP Antigravity)** | Envía el prompt del especialista seleccionado directo al chat activo mediante SEP-1865 `ui/message` |
| **Buscador de Equipo (`/`), filtros de fase `G1..G7`, clic en personaje o evento de Actividad** | **Interactivo local (siempre)** | Filtra en tiempo real sin perder foco (`renderStaffList()`), enfoca cámara al agente y muestra historial real |
| **Simulador de Guardrails** (pestaña Guardrail) | **Interactivo real + fallback local** | Evalúa cualquier comando en dry-run contra las 124 reglas (`DENY` / `FORCE_ASK` / `ALLOW`) sin ejecutarlo |
| **Salas (`1`–`7`), Minimapa RADAR, cámara (`Q`/`E`/`0`/`+`/`-`/drag/`WASD`), `Dia/Tarde/Noche`, `Enfoque`, `Auto-Sala`, `Flujo 2D`, `Panel`** | **Interactivo visual (siempre)** | Controlan la vista 3D/2D, iluminación, enfoque de agentes activos y navegación por teclado/ratón |
| **Badge `EN VIVO MCP` / `EN VIVO HTTP`** | **Interactivo (clic fuerza sync)** | Muestra transporte activo (`mcp` / `http` / `snapshot`) y hora de última sincronización cada `1.5s` |
| **Mobiliario 3D, plantas, ventanas con haces de luz, racks, sofá, café y paseo autónomo cuando no hay tarea activa** | **Decorativo / Ambiental** | Da contexto visual a las 7 salas; cuando entra una tarea real (`audit.jsonl`/`live-activity.json`), los agentes involucrados se animan y caminan en colaboración (`caller -> callee`) |
| **Snapshot estático (`.html` abierto sin `--serve` ni MCP)** | **Solo lectura local** | Mantiene 3D, búsqueda, cámara, temas, Flujo 2D y simulador local de guardrails; las acciones de servidor (`Doctor`, `Token Audit`, `Leer artefacto`) muestran aviso para abrir `--serve` o el panel MCP |

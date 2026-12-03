# IT Engine Lab v4.4.0 — Architectural Studio & Unified Routing (Antigravity, VS Code, Cursor y CLI)

> **En 30 segundos:** Es un equipo completo de **42 especialistas** (Orquestador + 15 subagentes + 26 roles en **43 skills**) listos dentro de tu chat de **Google Antigravity** — con **Oficina Virtual Architectural Studio en Vivo (17 módulos bajo `assets/office/`, incluyendo `renderer-details.js` con luces, escritorios con patas/sillas/alfombras/plantas, cero emojis, Modo Enfoque, Auto-Sala y Vista Dual 3D/2D)**, control preciso de niveles de esfuerzo y conocimiento con **Gemini 4** (`Bajo` / `Bajo-Medio` / `Medio` / `Alto` / `Muy Alto`) enrutados unificadamente por `scripts/routing_engine.py`, **reinicio real de protocolos (`G1..G7`)**, y **108 guardrails** de seguridad.

---

## Cómo empezar en 3 pasos (súper fácil)

1. **Abre tu carpeta** in Antigravity (`Open Folder`). *(El plugin global ya funciona en cualquier proyecto).*
2. **Escribe en el chat lo que quieres** (sin aprender comandos complejos):
   - `/quickstart` → te guía en 30 segundos qué usar.
   - `/protocol start mi-app "Quiero una web de reservas"` → trabaja todo el equipo en 7 fases ordenadas (`G1..G7`). Si necesitas reiniciar por completo el proyecto: `python scripts/harness_cli.py reset`.
   - `Usa /role-ux-ui para mejorar pantallas` · `/role-frontend` · `/role-backend-api` · `/role-qa-automation` · `/role-ai-engineer` · `/role-mobile` · `/role-cloud-finops` · o lanza subagentes como `architect`, `debugger`, `refactorer`.
3. **Mira qué hace cada agente en la Oficina Virtual**: escribe `/virtual-office` en el chat (panel MCP en vivo con `EN VIVO`, polling de `active-workspace.json` vía `mcp-bridge.js` cada 1.5s sin bloqueo de workspace) o corre `python scripts/harness_cli.py office --serve --open` en navegador.

---

## Documentación Estructurada (`docs/`)

- **[Guía Rápida (2 min)](docs/GUIA-RAPIDA.md)** — pasos claros y frases listas para copiar y pegar.
- **[Catálogo de 42 Especialistas y 43 Skills](docs/CATALOGO-AGENTES.md)** — quién hace qué, esfuerzo adaptativo y niveles Gemini 4 (`eval_model = "pro"`).
- **[Oficina Virtual Architectural Studio](docs/OFICINA-VIRTUAL.md)** — diseño anti-IA (cero emojis), 17 módulos limpios (`<220` líneas c/u con `renderer-details.js`), Modo Enfoque, Auto-Sala y Vista Dual.
- **[Arquitectura, Multi-IDE y Extensión](docs/ARQUITECTURA-Y-CUSTOMIZACION.md)** — `scripts/routing_engine.py`, Git local con pre-commit secret guard, CI en `.github/workflows/ci.yml`, y soporte Multi-IDE.

---

## Comandos principales (terminal o VS Code Tasks)

```powershell
# Menú interactivo en español para principiantes
python scripts/harness_cli.py wizard

# Oficina Virtual en vivo en el navegador (Modo Enfoque, Auto-Sala y Vista Dual)
python scripts/harness_cli.py office --serve --open

# Bootstrap 0-tokens en harness/specs/projects/<slug>/ + PROGRESS.md (reinicia G1..G7)
python scripts/harness_cli.py start mi-app "API de facturación"

# Reiniciar proyecto actual a Fase 1 (G1..G7 pendientes y live-activity limpia)
python scripts/harness_cli.py reset

# Inicializar Git local, pre-commit secret guard e instalar puentes
python scripts/harness_cli.py install-git-hooks
python scripts/install_antigravity.py --ide-into "C:\ruta\a\tu\repo"

# Reporte FinOps y verificación completa
python scripts/harness_cli.py cost-report
python scripts/install_antigravity.py --check
python scripts/install_antigravity.py --test
```

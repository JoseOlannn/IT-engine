# Arquitectura, Multi-IDE y Cómo Extender el Harness (`v5.0.0 Enterprise`)

## Estructura del Repositorio y Componentes Clave

- **`AGENTS.md` / `GEMINI.md` / `CONSTITUTION.md`** — reglas siempre activas (11 Artículos), router y tabla de roles.
- **`harness/models/routing.yaml` y `scripts/routing_engine.py`** — motor único y unificado de enrutamiento adaptativo multi-runtime y niveles de esfuerzo Gemini 4 (`Bajo` → `Muy Alto`), gestionando sincronización y persistencia por turno.
- **`scripts/agy_hooks_src.py`** — guardrails (`108` reglas deny/ask), filtro de tests, auditoría en vivo (`audit.jsonl` con rotación automática a 500 eventos y deduplicación de `event: "route"` en ventana de 30s).
- **`scripts/office_data.py`, `scripts/office_roster.py`, `scripts/render_office_snapshot.py`, `scripts/office_mcp_server.py`** — datos de telemetría, catálogo de 51 especialistas y servidor MCP (`open_virtual_office`, `office_get_state`, `office_run_doctor`, `office_run_gate_check`).
- **`scripts/harness_gates.py`** — validador automático `gate check` (`G1..G7`), generador de `CODEBASE-MAP.md` (`map`), análisis `budget` + alerta `/compact`, `dedup`, `sync-issues` (`--dry-run`) y `upgrade` por perfil.
- **`scripts/enterprise_pack_v5.py` y `harness/company/BRAND-CONTEXT.md`** — pack empresarial con 7 roles de negocio/marketing, 2 subagentes (`gtm-strategist`, `business-analyst`) y contexto reutilizable de marca.
- **`scripts/harness_cli.py`** — CLI multi-entorno (`wizard`, `health [--json]`, `start [--template ...]`, `reset [--idle]`, `gate check`, `map`, `budget`, `dedup`, `sync-issues`, `upgrade`, `cost-report`, `install-git-hooks`, `models`, `route`, `guard`, `status`, `office`).
- **`scripts/install_antigravity.py`** — soporta `--profile lean|tech|business|enterprise` y `--no-duplicate` junto a `--into` / `--ide-into` para evitar doble carga con el plugin global.
- **`assets/office/`** — código fuente modular de la Oficina Virtual (**18 módulos** `<220` líneas c/u, cero emojis, paleta **Warm Editorial Craft**, logo SVG propio, rotación 360° real, sillas 1-a-1 y `planPath()` por pasillos).
- **Control de Versiones y CI**: Repositorio Git en rama `main`, hook `pre-commit` de protección de secretos y matriz CI **`ubuntu-latest` + `windows-latest`** (`.github/workflows/ci.yml`).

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

## Características clave de v5.0.0 Enterprise (`--profile`, Pack Negocio & Estudio 3D)

1. **Oficina Virtual 360° Real con Logo Propio y `ui-finops.js`:** Emblema SVG de IT Engine Lab integrado, controles zoom `-`/`+` y rotación `Rot -45`/`+45`/`0 deg`, muro norte segmentado, `WASD` adaptado al ángulo de cámara y pestaña FinOps con cambios recientes `T0..T3`.
2. **Salud Viva y Preservación de Telemetría (`harness_cli.py health`):** Consulta en tiempo real el latido de hooks, sincronización `plugin_data`/`plugin-data`, transiciones `event: "route"` deduplicadas y despachos por modelo. Además, `build_antigravity_harness.py` (`preserve_user_state=True`) conserva `audit.jsonl`, `live-activity.json` y `last-test-output.log` entre reconstrucciones, mientras `validate.py` corre simulaciones con `IT_ENGINE_LAB_AUDIT=0`.
3. **Portabilidad Real en `--ide-into`:** Copia todos los scripts hermanos y `assets/office/` al repositorio destino para que `harness_cli.py health` y `office --serve` funcionen sin errores de importación.
4. **Plantillas SDD en `start --template` y Rotación Automática de Logs:** Permite iniciar proyectos `saas`, `gtm-launch`, `enterprise-app`, `api`, `web`, `data` o `iac` con requisitos y tareas iniciales listos, mientras `audit.jsonl` se recorta automáticamente al superar 128 KB / 550 líneas manteniendo los 500 eventos más recientes.
5. **Motor Único de Ruteo (`scripts/routing_engine.py`):** Centraliza la clasificación de esfuerzo, tablas de tiers y declaración explícita de `model:` en los 17 subagentes (`eval_model = "pro"`).
6. **Reinicio real de protocolos (`python scripts/harness_cli.py reset` / `start`):** Restablece el proyecto actual a Fase 1 con todas las compuertas `G1..G7` en estado `pending`.
7. **Esfuerzo Adaptativo por Complejidad (`Bajo → Muy Alto`):** Ajuste automático del conocimiento Gemini 4 (`T0 Hydrogen` a `T3 Carbon + /boost`) según cada tarea en `routing.yaml`.
8. **Protecciones del Sistema:** Bloqueo pre-commit de secretos, CI automático, timeout de 120s en `exec-test`, throttle de Git de 30s en snapshots y cierre limpio en MCP.

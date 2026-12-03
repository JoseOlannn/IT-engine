<div align="center">

<a href="https://github.com/JoseOlannn/IT-engine">
  <img src="assets/banner.svg" alt="IT Engine Lab v4.5.0 — Architectural Studio" width="100%" />
</a>

<br /><br />

[![Release](https://img.shields.io/badge/version-v4.5.0-0f766e?style=for-the-badge)](https://github.com/JoseOlannn/IT-engine)
[![CI](https://img.shields.io/github/actions/workflow/status/JoseOlannn/IT-engine/ci.yml?branch=main&style=for-the-badge&label=CI)](https://github.com/JoseOlannn/IT-engine/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-18181b?style=for-the-badge)](LICENSE)
[![Python 3.11+ Stdlib](https://img.shields.io/badge/python-3.11%2B%20stdlib-334155?style=for-the-badge)](#requisitos-e-instalación)
[![Specialists](https://img.shields.io/badge/especialistas-42-0f766e?style=for-the-badge)](#equipos-y-42-especialistas)
[![Guardrails](https://img.shields.io/badge/guardrails-108-7f1d1d?style=for-the-badge)](#seguridad-constitución-y-ci)

<p>
  <strong>Sistema integral de ingeniería guiado por especificación (SDD), gobernanza constitucional, enrutamiento adaptativo Gemini 4 y Oficina Virtual Architectural Studio 3D/2D en vivo.</strong>
</p>

<p>
  <a href="#inicio-rápido-en-3-pasos">Inicio Rápido</a> ·
  <a href="#requisitos-e-instalación">Instalación</a> ·
  <a href="#protocolo-de-7-fases-protocol">Protocolo 7 Fases</a> ·
  <a href="#enrutamiento-adaptativo-gemini-4">Esfuerzo Gemini 4</a> ·
  <a href="#oficina-virtual-architectural-studio">Oficina Virtual</a> ·
  <a href="#seguridad-constitución-y-ci">Seguridad y CI</a> ·
  <a href="#licencia">Licencia</a>
</p>

</div>

---

## Qué es IT Engine Lab

**IT Engine Lab** es un **harness multi-entorno** (cero dependencias externas de Python: **100% biblioteca estándar**) diseñado para orquestar desarrollo de software, datos, cloud, infraestructura, seguridad y documentación desde un único flujo determinista:

- **42 especialistas activos** organizados en **6 departamentos** (Orquestador + **15 subagentes** reales + **26 roles** en **43 skills**).
- **Motor único de esfuerzo y ruteo (`scripts/routing_engine.py`)** que escala el nivel de conocimiento **Gemini 4** de **Bajo (`T0`)** a **Muy Alto (`T3 · /boost`)** según la complejidad real de cada tarea.
- **Oficina Virtual Architectural Studio en Vivo** (`17` módulos HTML/CSS/JS limpios, `< 220` líneas c/u, cero emojis) conectada por **MCP App (SEP-1865)** o servidor HTTP local (`--serve`).
- **108 reglas de guardrail + 11 Artículos Constitucionales + Pre-Commit Secret Guard + GitHub Actions CI**.
- **Compatible con múltiples IDEs y CLIs**: Google Antigravity IDE/App, Gemini CLI, VS Code, Cursor y cualquier terminal.

<div align="center">
  <img src="assets/logo.svg" alt="IT Engine Lab Emblem" width="84" />
</div>

---

## Inicio Rápido en 3 pasos

1. **Abre tu carpeta en Antigravity** *(o instala el plugin global con `install_antigravity.py --install-plugin`)*.
2. **Pide lo que necesitas en lenguaje natural**:
   - **Proyecto nuevo completo (7 fases):** `/protocol start mi-app "API de pagos con FastAPI y tests"`
   - **Guía interactiva en 30s:** `/quickstart`
   - **Especialista directo:** `/role-ux-ui mejora esta vista`, `/role-backend-api diseña el endpoint`, `/role-developer corrige este bug`
   - **Subagentes puntuales:** `architect`, `debugger`, `refactorer`, `critic`, `security-reviewer`, `evaluator`.
3. **Observa la ejecución en tiempo real:** escribe `/virtual-office` para abrir el panel MCP **`IT Engine Office`** (pulsa **`EN VIVO`** para sincronizar al instante) o ejecuta:

```powershell
python scripts/harness_cli.py office --serve --open
```

---

## Requisitos e Instalación

| Requisito | Versión / Detalle | Obligatorio |
|---|---|---|
| **Python** | `3.11+` (100% stdlib, sin `pip install` ni venv requerido) | Sí |
| **Git** | Para pre-commit secret guard, historial y `install-git-hooks` | Recomendado |
| **Node.js** | Para validación sintáctica `node --check` del JS embebido | Opcional (tests/CI) |

### Clonar e instalar el plugin y hooks

```powershell
# 1. Clonar el repositorio
git clone git@github.com:JoseOlannn/IT-engine.git
cd IT-engine

# 2. Instalar el plugin global en Antigravity (~/.gemini/config/plugins/it-engine-lab)
python scripts/install_antigravity.py --install-plugin

# 3. Activar bloqueo automático de secretos antes de cada commit
python scripts/harness_cli.py install-git-hooks

# 4. Verificar salud completa, tests y evaluaciones offline
python scripts/install_antigravity.py --check
python scripts/install_antigravity.py --test
python scripts/run_evals_offline.py
```

### Llevar el harness a cualquier otro repositorio

```powershell
# Solo las 11 reglas glob + CONSTITUTION.md
python scripts/install_antigravity.py --rules-into "C:\ruta\a\tu\proyecto"

# Puentes completos (Antigravity + VS Code + Cursor + Gemini CLI)
python scripts/install_antigravity.py --ide-into "C:\ruta\a\tu\proyecto"
```

---

## Protocolo de 7 Fases (`/protocol`)

Todo proyecto estructurado avanza secuencialmente por compuertas auditables en `harness/specs/projects/<slug>/` y `harness/state/PROGRESS.md`:

```mermaid
flowchart LR
  G1["F1 Framing<br/>spec.md"] --> G2["F2 Validación<br/>critic · G2"]
  G2 --> G3["F3 Estructura<br/>plan.md + tasks.md · G3"]
  G3 --> G4["F4 Credenciales<br/>solo lectura · G4"]
  G4 --> G5["F5 Desarrollo<br/>1 tarea = 1 commit · G5"]
  G5 --> G6["F6 Test y Eval<br/>comité paralelo · G6"]
  G6 --> G7["F7 Cierre<br/>runbook + /retro · G7"]
```

- **Reinicio limpio automático (`G1..G7`):** ejecuta `/protocol start <slug> "<brief>"` o `python scripts/harness_cli.py reset` para devolver las compuertas a `pending` y limpiar los pasos en vivo antes de empezar una nueva iniciativa.
- **Tareas rápidas:** correcciones triviales de una línea omiten el protocolo completo manteniendo intactas las reglas de seguridad, secretos y verificación (`Art. III–V`).

---

## Enrutamiento Adaptativo Gemini 4

El módulo unificado [`scripts/routing_engine.py`](scripts/routing_engine.py) evalúa el riesgo, fase y complejidad de cada solicitud con precedencia estricta (`T3 > T2 > Fases 1-3 > T0 > T1_fast > T1`) y **persiste el nivel del turno** a través de ediciones y comandos hasta `stop-gate`:

| Tier | Modelo Google / UI | Esfuerzo | Slot API (`invoke_subagent`) | Gemini CLI / Claude / Codex | Cuándo se activa |
|---|---|---|---|---|---|
| `T0` | **Gemini 4 Hydrogen** | **Bajo** (`low`) | `flash_lite` | `gemini-2.5-flash-lite` · `haiku` · `gpt-5-mini` | Docs desde evidencia, typos, formato, runbooks, `/retro` |
| `T1_fast` | **Gemini 4 Argon** | **Bajo-Medio** (`low_medium`) | `flash` | `gemini-2.5-flash` · `sonnet` · `gpt-5-codex-mini` | Búsquedas rápidas, SQL S, credenciales read-only, FinOps |
| `T1` | **Gemini 4 Neon** | **Medio** (`medium`) | `flash` | `gemini-2.5-flash` · `sonnet` · `gpt-5-codex` | Implementación S/M, bugs estándar, UI/UX, tests, mobile |
| `T2` | **Gemini 4 Carbon** | **Alto** (`high`) | `pro` | `gemini-2.5-pro` · `opus` · `gpt-5` | Orquestador, Fases 1–3, `architect`, seguridad, `debugger`, `critic`, `evaluator` |
| `T3` | **Gemini 4 Carbon + `/boost`** | **Muy Alto** (`very_high`) | `pro` | `gemini-2.5-pro` · `fable` · `gpt-5` | `prod`, `iam`, `delete`, incidentes `SEV1`, rollback o escalado tras 2 fallos |

---

## Equipos y 42 Especialistas

| Departamento | Subagentes (`agents/*.md`) | Roles especializados (`skills/role-*/SKILL.md`) |
|---|---|---|
| **1. Dirección y SDD** | `orquestador`, `planner`, `architect`, `critic` | `role-solutions-architect`, `role-project-manager`, `role-product-owner` |
| **2. Estudio Producto, UX y Datos** | `researcher` | `role-ux-ui`, `role-frontend`, `role-accessibility`, `role-mobile`, `role-data-engineer`, `role-data-analyst`, `role-data-scientist` |
| **3. Hub AI, Automatización y FinOps** | — | `role-ai-engineer`, `role-automation`, `role-dba`, `role-cloud-finops` |
| **4. Construcción y Calidad** | `implementer`, `refactorer`, `tester`, `debugger`, `performance-profiler`, `evaluator` | `role-software-engineer`, `role-developer`, `role-backend-api`, `role-qa-automation` |
| **5. Búnker DevSecOps, Cloud y SRE** | `security-reviewer`, `credential-checker` | `role-devsecops`, `role-api-security`, `role-devops`, `role-sre`, `role-observability`, `role-incident-commander`, `role-sysops`, `role-sysadmin` |
| **6. Archivo de Runbooks y Retro** | `doc-writer`, `release-manager`, `retro` | — |

Consulta el detalle de herramientas, modelos y prompts en [`docs/CATALOGO-AGENTES.md`](docs/CATALOGO-AGENTES.md).

---

## Oficina Virtual Architectural Studio

Diseñada sin ruido visual (**paleta Stone/Zinc + acento Forest Teal**, cero emojis) y modularizada en **17 archivos** bajo `assets/office/` (todos `< 220` líneas):

- **Sincronización real multi-ruta (`plugin_data` + `plugin-data`)**: hooks y servidor MCP leen/escriben ambos punteros `active-workspace.json` de Antigravity, mientras `mcp-bridge.js` consulta `office_get_state` cada `1.5s` sin bloquearse en un workspace previo.
- **Estudio Isométrico 3D con Rotación 360° Real (`renderer-world.js`, `renderer-details.js`, `renderer-agents.js`)**: `pushPrism` con *back-face culling* en los 4 cuadrantes y botones **`Rot -45` / `Rot +45` / `0 deg`** (o teclas `Q`/`E`), plano limpio con **Patio Jardín totalmente despejado** (Archivo movido al pasillo exterior y Café separado de racks), ventanas con haces de luz, sillas ergonómicas, barra de progreso y rayos de handoff (`caller -> callee`).
- **Salud Viva y Cambios de Modelo (`STATE.health` y `harness_cli.py health`)**: muestra en el panel Resumen y en terminal el último pulso de hooks, sincronización de punteros, conteo de rutas (`T0..T3` sobre ventana móvil de 80 eventos en `audit.jsonl`) y despachos reales por subagente.
- **Modo Enfoque + Auto-Sala + Vista Flujo 2D**: resalta al equipo activo ocultando etiquetas ociosas (`Todos (42)` opcional), enfoca la sala activa automáticamente (se libera al arrastrar el mapa) y alterna con **Flujo 2D** (`G1..G7`, matriz de esfuerzo, handoff y botón `Copiar reset CLI`).

Guía completa de la interfaz en [`docs/OFICINA-VIRTUAL.md`](docs/OFICINA-VIRTUAL.md).

---

## Seguridad, Constitución y CI

- **11 Artículos Constitucionales ([`CONSTITUTION.md`](CONSTITUTION.md))**: evidencia obligatoria (`UNVERIFIED` si no se verificó), especificación antes de código, compuerta humana en acciones destructivas/producción y cero secretos en prompts o commits.
- **108 Guardrails ([`harness/restrictions/critical-actions.txt`](harness/restrictions/critical-actions.txt))**: interceptan comandos peligrosos (`deny` / `force_ask`) en Antigravity, Gemini CLI y Claude Code; protegen `.env` e interceptan secretos antes de `git commit`.
- **Pipeline continuo ([`.github/workflows/ci.yml`](.github/workflows/ci.yml))**: ejecuta automáticamente `--check`, `--test` y `run_evals_offline.py` en cada `push` y `pull_request` sobre `main`.

---

## Referencia CLI (`scripts/harness_cli.py`)

```powershell
python scripts/harness_cli.py wizard                          # Asistente guiado en español
python scripts/harness_cli.py health [--json]                 # Salud viva: hooks, punteros MCP y cambios T0..T3
python scripts/harness_cli.py office --serve --open           # Oficina Virtual 3D/2D en vivo
python scripts/harness_cli.py models                          # Tabla Gemini 4 y equivalencias multi-CLI
python scripts/harness_cli.py route "auditar iam en prod"     # Calcular tier/modelo recomendado
python scripts/harness_cli.py guard "terraform destroy"       # Evaluar comando vs 108 guardrails
python scripts/harness_cli.py start mi-api "Servicio REST"    # Bootstrap SDD 0-tokens (reinicia G1..G7)
python scripts/harness_cli.py reset [--idle]                  # Reiniciar gates o volver a standby
python scripts/harness_cli.py cost-report                     # Mix FinOps y ahorro en logs de test
python scripts/harness_cli.py install-git-hooks               # Instalar pre-commit bloqueador de secretos
```

---

## Estructura del Repositorio

```text
├── .agents/                    # Configuración nativa Antigravity (15 agentes, 43 skills, 11 reglas, hooks)
├── .cursor/ · .gemini/ · .vscode/ · .github/   # Puentes Multi-IDE, MCP y workflow CI
├── assets/
│   ├── logo.svg                # Emblema Architectural Studio (usado también en plugin.json)
│   ├── banner.svg              # Banner hero del repositorio
│   └── office/                 # Oficina Virtual modular (17 archivos < 220 líneas, 0 emojis)
├── docs/                       # Guías detalladas en español
│   ├── GUIA-RAPIDA.md
│   ├── CATALOGO-AGENTES.md
│   ├── OFICINA-VIRTUAL.md
│   └── ARQUITECTURA-Y-CUSTOMIZACION.md
├── harness/                    # Protocolo SDD, routing.yaml, guardrails, workflows y estado
├── plugin/it-engine-lab/       # Paquete autocontenido distribuible para Antigravity Plugin Manager
├── scripts/
│   ├── routing_engine.py       # Motor único de esfuerzo Gemini 4 y resolvedor plugin_data
│   ├── agy_hooks_src.py        # Motor de lifecycle hooks (UTF-8 seguro)
│   ├── office_mcp_server.py    # Servidor MCP App SEP-1865 (stdio JSON-RPC)
│   ├── office_data.py          # Colector de telemetría viva y métricas FinOps
│   ├── render_office_snapshot.py # Compilador en memoria de los 17 módulos
│   ├── harness_cli.py          # CLI universal + servidor HTTP --serve
│   ├── build_antigravity_harness.py # Constructor workspace + plugin + multi-IDE
│   ├── install_antigravity.py  # Doctor (--check), batería (--test) e instalador
│   ├── run_evals_offline.py    # 8 evaluaciones constitucionales offline
│   └── test_hooks.py           # Suite de pruebas unitarias e integración
├── AGENTS.md                   # Router principal (< 24 KB)
├── CONSTITUTION.md             # 11 Artículos Constitucionales vinculantes
├── GEMINI.md                   # Instrucciones para Gemini CLI
├── LICENSE                     # Licencia MIT (JoseOlannn)
└── README.md                   # Este documento
```

---

## Documentación Detallada (`docs/`)

| Documento | Contenido |
|---|---|
| [`docs/GUIA-RAPIDA.md`](docs/GUIA-RAPIDA.md) | Puesta en marcha en 2 minutos y prompts listos para copiar y pegar |
| [`docs/CATALOGO-AGENTES.md`](docs/CATALOGO-AGENTES.md) | Detalle de los 42 especialistas, 15 subagentes, 43 skills y matriz Gemini 4 |
| [`docs/OFICINA-VIRTUAL.md`](docs/OFICINA-VIRTUAL.md) | Arquitectura de los 17 módulos, sincronización en vivo y modos 3D/2D |
| [`docs/ARQUITECTURA-Y-CUSTOMIZACION.md`](docs/ARQUITECTURA-Y-CUSTOMIZACION.md) | Extensión de reglas, skills, `routing_engine.py`, Git hooks y CI |

---

## Licencia

Distribuido bajo licencia **[MIT](LICENSE)** — Copyright © 2026 **JoseOlannn**.  
Basado en el proyecto upstream **IT Engine Lab** (MIT License, Copyright © 2026 Isaí Alejandro).

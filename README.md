<div align="center">

<a href="https://github.com/JoseOlannn/IT-engine">
  <img src="assets/banner.svg" alt="IT Engine Lab v8.3.0 — Warm Editorial Craft Studio" width="100%" />
</a>

<br /><br />

[![Release](https://img.shields.io/badge/version-v8.3.0-5A9446?style=for-the-badge)](https://github.com/JoseOlannn/IT-engine)
[![CI](https://img.shields.io/github/actions/workflow/status/JoseOlannn/IT-engine/ci.yml?branch=main&style=for-the-badge&label=CI)](https://github.com/JoseOlannn/IT-engine/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-18181b?style=for-the-badge)](LICENSE)
[![Python 3.11+ Stdlib](https://img.shields.io/badge/python-3.11%2B%20stdlib-334155?style=for-the-badge)](#requisitos-e-instalación)
[![Specialists](https://img.shields.io/badge/especialistas-56-0f766e?style=for-the-badge)](#equipos-y-56-especialistas)
[![Guardrails](https://img.shields.io/badge/guardrails-124-7f1d1d?style=for-the-badge)](#seguridad-constitución-y-ci)

<p>
  <strong>Harness empresarial y de ingeniería guiado por especificación (SDD), gobernanza constitucional, perfiles <code>tech|business|enterprise</code>, Gemini 4 adaptativo y Oficina Virtual Architectural Studio 3D/2D en vivo.</strong>
</p>

<p>
  <a href="#inicio-rápido-en-3-pasos">Inicio Rápido</a> ·
  <a href="#compatibilidad-multi-ide">Multi-IDE</a> ·
  <a href="#requisitos-e-instalación">Instalación</a> ·
  <a href="#protocolo-de-7-fases-protocol">Protocolo 7 Fases</a> ·
  <a href="#enrutamiento-adaptativo-gemini-4">Esfuerzo y Modelos</a> ·
  <a href="#oficina-virtual-architectural-studio">Oficina Virtual</a> ·
  <a href="#cómo-comprobar-que-funciona-y-cambia-de-modelos">Diagnóstico Vivo</a> ·
  <a href="#resolución-de-problemas-faq">FAQ</a> ·
  <a href="#licencia">Licencia</a>
</p>

</div>

---

## Tabla de Contenidos

1. [Qué es IT Engine Lab](#qué-es-it-engine-lab)
2. [Inicio Rápido en 3 pasos](#inicio-rápido-en-3-pasos)
3. [Compatibilidad Multi-IDE](#compatibilidad-multi-ide)
4. [Requisitos e Instalación](#requisitos-e-instalación)
5. [Protocolo de 7 Fases (`/protocol`)](#protocolo-de-7-fases-protocol)
6. [Enrutamiento Adaptativo Gemini 4](#enrutamiento-adaptativo-gemini-4)
7. [Equipos y 56 Especialistas](#equipos-y-56-especialistas)
8. [Oficina Virtual Architectural Studio](#oficina-virtual-architectural-studio)
9. [Cómo Comprobar que Funciona y Cambia de Modelos](#cómo-comprobar-que-funciona-y-cambia-de-modelos)
10. [Optimización de Tokens y Benchmark Real](#optimización-de-tokens-y-benchmark-real)
11. [Seguridad, Constitución y CI](#seguridad-constitución-y-ci)
12. [Referencia CLI y Plantillas `start --template`](#referencia-cli-scriptsharness_clipy)
13. [Cómo Extender el Harness y Changelog](#cómo-extender-el-harness)
14. [Estructura del Repositorio y Documentación](#estructura-del-repositorio)
15. [Resolución de Problemas (FAQ)](#resolución-de-problemas-faq)
16. [Licencia](#licencia)

---

## Qué es IT Engine Lab

**IT Engine Lab** es un **harness multi-entorno** (cero dependencias externas de Python: **100% biblioteca estándar**) diseñado para planificar, diseñar, implementar, probar, asegurar y documentar proyectos de ingeniería de forma determinista y trazable:

- **56 especialistas activos** en **7 departamentos** (Orquestador + **17 subagentes** reales + **38 roles** en **59 skills** y **11 reglas glob**), cubriendo desde arquitectura cloud/DevSecOps y CTO/Pre-Sales/Red Team/MLOps hasta **Marketing PM, Growth/SEO, Copywriting, Sales RevOps, Customer Success, Legal Tech y Finanzas**.
- **Perfiles por uso (`--profile lean|tech|business|enterprise` + `.harness-profile.json` personalizado por repo) y Contexto de Marca ([`harness/company/BRAND-CONTEXT.md`](harness/company/BRAND-CONTEXT.md))**: instala solo ingeniería (`tech`), negocio/GTM (`business`), ultra-ligero (`lean`), empresa (`enterprise`) o un perfil custom con ahorro de tokens real.
- **Motor único de esfuerzo y ruteo ([`scripts/routing_engine.py`](scripts/routing_engine.py))** (**`70/70` · `100%` calibrado**) que clasifica tareas desde **Bajo (`T0`)** hasta **Muy Alto (`T3 · /boost`)**, registrando transiciones `event: "route"`, estimando ahorro **FinOps USD** (`replay`) y persistiendo el esfuerzo durante todo el turno hasta `stop-gate`.
- **Oficina Virtual Architectural Studio Control Center en Vivo** (**19 módulos** HTML/CSS/JS limpios, `< 220` líneas c/u, cero emojis, emblema SVG propio integrado, rotación 360° real, **Control v8.2: `Audit /80`, squads CEO + PDF 1-clic, `aria-live` y selector de modo `auto|dev|review|research`**, **selector de proyectos SDD**, **Abrir IDE**, **Exportar Reporte 1-clic**, **ahorro FinOps USD**, **Doctor**, **Token Audit**, **Handoff**, **simulador de Guardrails**, **lector de artefactos**, **copiado nativo al portapapeles del SO**, **Enviar al chat** y **tablero Kanban SDD**) conectada mediante **4 dispatchers MCP compactos (20 handlers internos, SEP-1865)** o servidor HTTP local (`--serve`).
- **Gobernanza, Aprendizaje Continuo y Defensa Anti-Sabotaje**: **11 Artículos Constitucionales**, **124 guardrails** (`deny` / `force_ask`), protección de configs de linters (`PROTECTED_LINTER_CONFIGS`), anti-bypass Git consciente de comillas (`--no-verify` / `core.hooksPath`), perfiles de hooks (`minimal|standard|strict`) + reglas locales `.agents/hookify/*.md`, instintos atómicos v2 ([`scripts/harness_instincts.py`](scripts/harness_instincts.py)), Scorecard determinista `/80` ([`scripts/harness_audit.py`](scripts/harness_audit.py)), motor unificado de secretos ([`scripts/harness_secrets.py`](scripts/harness_secrets.py)), verificación SHA-256 (`drift --fix`), CLI instalable (`pyproject.toml` -> `it-engine`) y CI + Releases automáticos.

<div align="center">
  <img src="assets/logo.svg" alt="IT Engine Lab Emblem" width="84" />
</div>

---

## Inicio Rápido en 3 pasos

1. **Abre tu carpeta en Antigravity** *(o instala el plugin global con `python scripts/install_antigravity.py --install-plugin`)*.
2. **Elige cómo trabajar según tu necesidad:**
   - **Proyecto completo guiado (7 fases):** `/protocol start mi-app "API de facturación con PostgreSQL"`
   - **Con plantilla de arranque (0 tokens):** `python scripts/harness_cli.py start billing-api --template saas "Plataforma SaaS B2B"` *(soporta `default`, `saas`, `gtm-launch`, `enterprise-app`, `api`, `web`, `data`, `iac`)*
   - **Asistente paso a paso en 30s:** `/quickstart`
   - **Especialista directo:** `/role-marketing-pm plan GTM`, `/role-ux-ui mejora esta vista`, `/role-backend-api diseña endpoints`, `/role-legal-compliance revisa privacidad`
   - **Subagentes especializados:** `architect`, `gtm-strategist`, `business-analyst`, `debugger`, `critic`, `security-reviewer`, `evaluator`.
3. **Supervisa todo en vivo:** escribe `/virtual-office` para abrir el panel **`IT Engine Office`** en Antigravity o ejecuta:

```powershell
python scripts/harness_cli.py office --serve --open
```

### Guía Práctica de Uso por Escenario

| Escenario | Qué escribir o ejecutar | Costo relativo |
|---|---|---|
| **Cambio rápido del día a día (`S`/`M`)** | Pide el cambio directo o usa `/role-developer`, `/role-ux-ui` o `/role-copywriter-brand` *(sin `/plan` ni `/protocol`)* | **Bajo** (Modo Silencioso + Eco) |
| **Proyecto o release completo (7 fases)** | `python scripts/harness_cli.py start <slug> --template saas` + `/protocol start <slug> "<brief>"` | **Medio–Alto** (usa `pro` y compuertas `G1..G7`) |
| **Campaña GTM / Marketing / Negocio** | Completa `harness/company/BRAND-CONTEXT.md`, instala con `--profile business` y usa `/role-marketing-pm`, `/role-growth-seo`, `gtm-strategist` | **Bajo–Medio** (contexto solo de negocio) |
| **Auditoría de seguridad, legal o arquitectura** | `Usa /role-api-security ...`, `Usa /role-legal-compliance ...` o `Lanza architect` / `critic` | **Alto** (`T2 Carbon / pro` focalizado) |

### Comparativa de Perfiles para `--into` / `--ide-into`

| Perfil (`--profile`) | Skills incluidas | Subagentes incluidos | Incluye `BRAND-CONTEXT.md` | Cuándo elegirlo |
|---|---|---|---|---|
| `--profile nano` *(mínimo estático)* | `3` (micro router `AGENTS.md`) | `3` | No | Repos mínimos donde cada token estático cuenta |
| `--profile lean` *(ultra ligero)* | `10` (esenciales dev/QA/PM) | `6` | No | MVPs, repos pequeños y máximo ahorro de contexto estático |
| `--profile tech` | `51` (solo ingeniería/cloud) | `15` | No | Microservicios, APIs, infra Terraform/K8s, scripts técnicos |
| `--profile business` | `22` (negocio + GTM + SDD) | `7` (`gtm-strategist`, `business-analyst`, etc.) | Sí | Equipos de marketing, SEO, ventas B2B, soporte y finanzas |
| `--profile enterprise` *(defecto)* | `59` (todos) | `17` (todos) | Sí | Startups, SaaS y productos completos de punta a punta |

---

## Compatibilidad Multi-IDE

| Entorno | Integración Incluida | Archivo / Puente Principal | Comando de Sincronización |
|---|---|---|---|
| **Google Antigravity IDE / App** | Hooks nativos, 17 subagentes, 59 skills, 11 reglas glob y MCP App | `.agents/` · `AGENTS.md` · `plugin/it-engine-lab/` | `python scripts/install_antigravity.py --install-plugin` |
| **VS Code (Copilot & MCP)** | Servidor MCP `it-engine-office`, 8 tareas integradas e instrucciones glob | `.vscode/mcp.json` · `.vscode/tasks.json` · `.github/` | `python scripts/install_antigravity.py --ide-into "<repo>"` |
| **Cursor** | Regla core permanente + 11 reglas `.mdc` por extensión + MCP | `.cursor/mcp.json` · `.cursor/rules/*.mdc` | `python scripts/install_antigravity.py --ide-into "<repo>"` |
| **Gemini CLI** | Instrucciones en español y hooks `BeforeTool`/`AfterTool` | `GEMINI.md` · `.gemini/settings.json` | `python scripts/install_antigravity.py --ide-into "<repo>"` |
| **Terminal (Windows / Linux / macOS)** | CLI puro Python 3 stdlib sin dependencias externas | `scripts/harness_cli.py` | `python scripts/harness_cli.py wizard` |

---

## Requisitos e Instalación

| Requisito | Versión / Detalle | Obligatorio |
|---|---|---|
| **Python** | `3.11+` (100% stdlib, sin `pip install` ni entorno virtual requerido) | Sí |
| **Git** | Para historial, rama `main` y hook `pre-commit` anti-secretos | Recomendado |
| **Node.js** | Para validación sintáctica `node --check` del JS embebido | Opcional (tests/CI) |

### Instalación completa desde GitHub

```powershell
# 1. Clonar el repositorio
git clone git@github.com:JoseOlannn/IT-engine.git
cd IT-engine

# 2. Instalar el plugin global en Antigravity (~/.gemini/config/plugins/it-engine-lab)
python scripts/install_antigravity.py --install-plugin

# 3. Activar bloqueo automático de secretos antes de cada commit
python scripts/harness_cli.py install-git-hooks

# 4. Verificar salud completa, tests, evaluaciones y estado en vivo
python scripts/install_antigravity.py --check
python scripts/install_antigravity.py --test
python scripts/run_evals_offline.py
python scripts/harness_cli.py health
```

### Instalar en otro repositorio existente

```powershell
# Opción A: solo las 11 reglas glob + CONSTITUTION.md
python scripts/install_antigravity.py --rules-into "C:\ruta\a\tu\proyecto"

# Opción B: puentes completos Multi-IDE + CLI + Oficina Virtual autocontenida
python scripts/install_antigravity.py --ide-into "C:\ruta\a\tu\proyecto" --profile enterprise

# Opción C: copiar el harness SDD autónomo (lean | tech | business | enterprise)
python scripts/install_antigravity.py --into "C:\ruta\a\tu\proyecto" --profile lean --no-duplicate

# Gobernanza PM, presupuesto, mapa compacto y mantenimiento (v5.1-v5.3)
python scripts/harness_cli.py gate check          # Valida G1..G7 con evidencia real
python scripts/harness_cli.py map                 # Genera harness/state/CODEBASE-MAP.md
python scripts/harness_cli.py budget              # Analiza consumo T0..T3 y sugiere /compact
python scripts/harness_cli.py dedup --target "C:\ruta\a\tu\proyecto" --apply
python scripts/harness_cli.py sync-issues         # Dry-run de tasks.md -> GitHub Issues (--apply)
python scripts/harness_cli.py upgrade "C:\ruta\a\tu\proyecto"   # Actualiza preservando specs/estado
```

> `--ide-into` copia automáticamente `harness_cli.py`, `routing_engine.py`, `office_data.py`, `render_office_snapshot.py`, `office_mcp_server.py`, `agy_hooks.py`, `assets/office/`, `harness/restrictions/critical-actions.txt`, `harness/models/routing.yaml` y `.agents/skills/harness-doctor/scripts/validate.py` al repo destino para que funcione en modo autocontenido (usa `python .agents/scripts/harness_cli.py ...` desde ese repo).

---

## Protocolo de 7 Fases (`/protocol`)

Todo proyecto estructurado avanza secuencialmente por compuertas auditables en `harness/specs/projects/<slug>/` y `harness/state/PROGRESS.md`:

```mermaid
flowchart LR
  G1["F1 Framing<br/>spec.md · G1"] --> G2["F2 Validación<br/>critic · G2"]
  G2 --> G3["F3 Estructura<br/>plan.md + tasks.md · G3"]
  G3 --> G4["F4 Credenciales<br/>read-only · G4"]
  G4 --> G5["F5 Desarrollo<br/>1 tarea = 1 commit · G5"]
  G5 --> G6["F6 Test y Eval<br/>comité paralelo · G6"]
  G6 --> G7["F7 Cierre<br/>runbook + /retro · G7"]
```

- **Reinicio limpio automático (`G1..G7`):** usa `/protocol start <slug> "<brief>"` o `python scripts/harness_cli.py reset` para devolver todas las compuertas a `pending` y limpiar los pasos en vivo antes de una nueva iniciativa (conserva `--resume` para retomar un proyecto existente sin perder compuertas).
- **Tareas rápidas:** correcciones puntuales de bajo riesgo omiten el protocolo de 7 fases manteniendo las reglas de seguridad, secretos y verificación (`Art. III–V`).

---

## Enrutamiento Adaptativo Gemini 4

El módulo unificado [`scripts/routing_engine.py`](scripts/routing_engine.py) evalúa el riesgo, fase y complejidad de cada solicitud con precedencia estricta (`T3 > T2 > Fases 1-3 > T0 > T1_fast > T1`) y **persiste el esfuerzo del turno** entre llamadas con `inherit` hasta `stop-gate`:

| Tier | Modelo Google / UI | Esfuerzo | Slot API (`invoke_subagent`) | Gemini CLI / Claude / Codex | Cuándo se activa |
|---|---|---|---|---|---|
| `T0` | **Gemini 4 Hydrogen** | **Bajo** (`low`) | `flash_lite` | `gemini-2.5-flash-lite` · `haiku` · `gpt-5-mini` | Docs desde evidencia, typos, formato, runbooks, `/retro` |
| `T1_fast` | **Gemini Helium** *(alias legado `argon`)* | **Bajo-Medio** (`low_medium`) | `flash` | `gemini-2.5-flash` · `sonnet` · `gpt-5-codex-mini` | Búsquedas rápidas, SQL S, credenciales read-only, FinOps |
| `T1` | **Gemini 4 Neon** | **Medio** (`medium`) | `flash` | `gemini-2.5-flash` · `sonnet` · `gpt-5-codex` | Implementación S/M, bugs estándar, UI/UX, tests, mobile |
| `T2` | **Gemini 4 Carbon** | **Alto** (`high`) | `pro` | `gemini-2.5-pro` · `opus` · `gpt-5` | Orquestador, Fases 1–3, `architect`, seguridad, `debugger`, `critic`, `evaluator` |
| `T3` | **Gemini 4 Carbon + `/boost`** | **Muy Alto** (`very_high`) | `pro` | `gemini-2.5-pro` · `fable` · `gpt-5` | `prod`, `iam`, `delete`, incidentes `SEV1`, rollback o escalado tras 2 fallos |

> **Transparencia operativa:** En el chat principal, Antigravity usa el modelo elegido en el selector inferior del IDE mientras `PreInvocation` clasifica cada turno (`event: "route"`) y guía el nivel de razonamiento; el **cambio físico de modelo** ocurre al despachar subagentes con `invoke_subagent(..., Model="flash_lite" | "flash" | "pro")`.

---

## Equipos y 56 Especialistas

| Departamento | Subagentes (`agents/*.md`) | Roles especializados (`skills/role-*/SKILL.md`) |
|---|---|---|
| **1. Dirección y SDD** | `orquestador`, `planner`, `architect`, `critic` | `role-solutions-architect`, `role-project-manager`, `role-product-owner` |
| **2. Estudio Producto, UX y Datos** | `researcher` | `role-ux-ui`, `role-frontend`, `role-accessibility`, `role-mobile`, `role-data-engineer`, `role-data-analyst`, `role-data-scientist` |
| **3. Hub AI, Automatización y FinOps** | — | `role-ai-engineer`, `role-automation`, `role-dba`, `role-cloud-finops` |
| **4. Growth, Marketing y Negocio (`v5.0`)** | `gtm-strategist`, `business-analyst` | `role-marketing-pm`, `role-growth-seo`, `role-copywriter-brand`, `role-sales-revops`, `role-customer-success`, `role-legal-compliance`, `role-finance-bizops` |
| **5. Construcción y Calidad** | `implementer`, `refactorer`, `tester`, `debugger`, `performance-profiler`, `evaluator` | `role-software-engineer`, `role-developer`, `role-backend-api`, `role-qa-automation` |
| **6. Búnker DevSecOps, Cloud y SRE** | `security-reviewer`, `credential-checker` | `role-devsecops`, `role-api-security`, `role-devops`, `role-sre`, `role-observability`, `role-incident-commander`, `role-sysops`, `role-sysadmin` |
| **7. Archivo de Runbooks y Retro** | `doc-writer`, `release-manager`, `retro` | — |

Detalle completo de herramientas, prompts y matrices en [`docs/CATALOGO-AGENTES.md`](docs/CATALOGO-AGENTES.md).

---

## Oficina Virtual Architectural Studio

Interfaz limpia sin saturación visual (**paleta Warm Editorial Craft / Lumire**, cero emojis) dividida en **19 módulos** bajo `assets/office/` (cada archivo estrictamente `< 220` líneas):

- **Identidad propia y barra superior responsiva**: emblema SVG de IT Engine Lab integrado en [`topbar.html`](assets/office/components/topbar.html) con accesos rápidos **`Doctor`** y **`Handoff`**, y en el encabezado de Flujo 2D ([`ui-flow.js`](assets/office/js/ui-flow.js)).
- **Estudio Isométrico 3D con Rotación 360° Real + Minimapa RADAR**: `pushPrism()` realiza *back-face culling* en los 4 cuadrantes, minimapa click-to-pan sin solapamiento con `#room-bar`/`#live-banner`, controles **`Rot -45` / `Rot +45` / `0 deg`**, zoom **`-` / `+`**, atajos `1`–`7`, `Q`/`E`, `0`, `+`/`-`, `Espacio`, `F`, `/` y `Esc`.
- **Control Center Interactivo (`ui-actions.js`)**: **Ejecutar Doctor**, **Verificar G1-G7**, **Auditar Tokens**, **Generar/Copiar `HANDOFF.md`**, **Simulador dry-run de Guardrails (124 reglas)**, **visor de artefactos read-only**, **Tablero Kanban SDD** y botones **`Copiar prompt`** (portapapeles nativo OS vía `office_copy_text` / `/api/copy`) + **`Enviar al chat`** (SEP-1865 `ui/message`), con caché `_UI_CACHE` inmune al polling de `1.5s`.
- **Sincronización Live MCP (`plugin_data` + `plugin-data`)**: `mcp-bridge.js` detecta correctamente iframes MCP (`isStandaloneHttp()`), conecta vía `ui/initialize` y consulta `office_get_state` cada `1.5s` sin perder el foco al escribir.

Manual completo de controles en [`docs/OFICINA-VIRTUAL.md`](docs/OFICINA-VIRTUAL.md).

---

## Cómo Comprobar que Funciona y Cambia de Modelos

Ejecuta en cualquier terminal dentro del workspace:

```powershell
python scripts/harness_cli.py health
```

Ejemplo de salida real observada:

```text
# IT Engine Lab v5.0 — Salud Viva y Cambio de Modelos @ C:\...\herness antigravity
- Proyecto: enterprise-v5-pack (Fase 7/7)
- Pulso Hooks: ACTIVO (último evento: 2026-12-03T05:17:38Z, hace 12s)
- Turno/Esfuerzo activo: role-developer · Gemini 4 Carbon · Alto (T2)
- Punteros Live MCP (active-workspace.json):
  - [OK] ...\plugin_data\it-engine-lab\active-workspace.json -> C:\...\herness antigravity
  - [OK] ...\plugin-data\it-engine-lab\active-workspace.json -> C:\...\herness antigravity
- Clasificaciones de esfuerzo por prompt: T0(Bajo)=1 · T1f(Bajo-Medio)=0 · T1(Medio)=1 · T2(Alto)=3 · T3(Muy Alto)=0
- Despachos reales por slot: Hydrogen[flash_lite]=1 · Argon[flash]=0 · Neon[flash]=1 · Carbon[pro]=1 · Orquestador[inherit]=45
- Guardrails: 2 deny / 1 force_ask
```

---

## Optimización de Tokens y Benchmark Real

Para maximizar la eficiencia sin eliminar ninguna capacidad (los **17 subagentes, 59 skills**, 11 reglas, **124 guardrails** y 5 hooks siguen activos), el harness aplica **Modo Silencioso**, **router comprimido**, **compactación de descripciones (`<= 85` chars)**, **auto-handoff** y **Política Eco de subagentes**.

Medición histórica reportada contra el baseline pre-optimización (`git:97427ec`, ~4 bytes/token con saltos LF normalizados; conservar como referencia histórica hasta re-ejecutar benchmark):

| Métrica | Antes (`97427ec`) | Ahora (`v6.2.0`) | Ahorro Medido |
|---|---:|---:|---:|
| `AGENTS.md` (inyectado por turno) | 9,286 B (~2,322 tok) | 2,471 B (~618 tok) | **-73.4%** (-1,704 tok) |
| `GEMINI.md` (inyectado por turno) | 1,588 B (~397 tok) | 404 B (~101 tok) | **-74.6%** (-296 tok) |
| 54 descripciones de skills (`SKILL.md`) | 13,657 B (~3,415 tok) | 4,269 B (~1,068 tok) | **-68.7%** (-2,347 tok) |
| **Total contexto estático / turno** | **24,531 B (~6,133 tok)** | **7,144 B (~1,786 tok)** | **-70.9%** (-4,347 tok) |
| **Sesión de 20 turnos** | ~122,660 tok | ~35,720 tok | **-70.9%** (-86,940 tok) |
| Pausando plugin duplicado (vs doble carga) | ~11,869 tok/turno | ~1,786 tok/turno | **-85.0%** (-10,083 tok) |
| Filtro `exec-test` (155 pruebas en vivo) | 11,645 B (~2,912 tok) | 3,128 B (~782 tok) | **-73.1%** (-2,130 tok) |

> A este ahorro base fijo (**`-70.9%`** en entrada por turno y **`-73.1%`** en salida de pruebas, con ahorro real medido en Windows PowerShell de `~4,135` tokens por corrida completa) se suma el ahorro variable por **Modo Silencioso**, `--pause-plugin` y perfiles `--profile lean|tech|business`.

Cómo reproducirlo y guía práctica de ahorro:

### Cómo Usar el Harness Sin Quemar Cuota (Guía Anti-Desperdicio)

El ahorro estático (**`-70.9%`**) baja el costo fijo de entrada, pero **la mayor parte del consumo de cuota en una sesión larga viene de 4 multiplicadores**. Evítalos así:

1. **Abre un chat nuevo por tarea (o usa `/compact` cada `10–15` turnos):** en cualquier modelo LLM, cada llamada a herramientas reenvía todo el historial del chat; un cambio en un chat corto gasta una fracción mínima frente a una sesión larga acumulada.
2. **Desactiva plugins externos sin uso en *Plugins Manager*:** si estás programando o trabajando marketing, apaga temporalmente plugins pesados de otros dominios (p. ej. ciencia/biología/Android), ya que inyectan sus skills en cada turno y dentro de cada subagente.
3. **Evita doble carga Workspace + Plugin global dentro de este repo:** cuando editas *este mismo repositorio* (que ya tiene `.agents/`), puedes pausar el plugin global con `python scripts/install_antigravity.py --pause-plugin` (evita cargar `118` skills duplicadas: `59`×2) y reactivarlo con `--resume-plugin` para tus demás proyectos. Ejecuta `python scripts/harness_cli.py health` para verificar `[AVISO Tokens]` (`duplicate_plugin_active`).
4. **Reserva `/plan`, `/protocol` y `critic` (`pro`) para hitos reales:** para correcciones puntuales y tareas `S`/`M`, pide el cambio directo para que trabaje el **Modo Silencioso** (`3–6` líneas, sin narración intermedia) y la **Política Eco** (sin abrir subagentes redundantes).

Comandos clave de diagnóstico:

- **Medir ahorro actual:** `python scripts/benchmark_tokens.py` (o `--json` para CI).
- **Ver salud viva y doble carga:** `python scripts/harness_cli.py health`.

---

## Seguridad, Constitución y CI

- **11 Artículos Constitucionales ([`CONSTITUTION.md`](CONSTITUTION.md))**: evidencia obligatoria (`UNVERIFIED` cuando falta comprobación), especificación antes de implementación, compuerta humana en acciones destructivas o producción y cero secretos en chat o commits.
- **124 Guardrails ([`harness/restrictions/critical-actions.txt`](harness/restrictions/critical-actions.txt)) + Anti-Sabotaje**: interceptan comandos destructivos/sensibles (`deny` / `force_ask`), cubren cloud/SaaS modernos (`supabase`, `gh secret delete`, `git push --mirror`, `stripe --live`, `twine`, `npm publish --access public`, `Remove-Az*`), protegen configuraciones de linters existentes (`PROTECTED_LINTER_CONFIGS`), bloquean bypass Git (`--no-verify` / `core.hooksPath` / `HUSKY=0`) con análisis consciente de comillas, bloquean `.env`/llaves y validan sintaxis/debug residual al cierre.
- **Pipeline Continuo y Releases ([`.github/workflows/ci.yml`](.github/workflows/ci.yml) · [`.github/workflows/release.yml`](.github/workflows/release.yml))**: ejecuta automáticamente `--check`, `--test` (suite paralela + E2E Node.js + HTTP Control Center + geometría) y `run_evals_offline.py` (`11/11`, **`70/70` prompts calibrados**) en matriz Linux + Windows, y empaqueta GitHub Releases en tags `v*`.

---

## Referencia CLI (`scripts/harness_cli.py`)

```powershell
python scripts/harness_cli.py wizard                               # Asistente interactivo en español
python scripts/harness_cli.py health [--json]                      # Pulso hooks, punteros MCP y cambios T0..T3
python scripts/harness_cli.py office --serve --open                # Oficina Virtual 3D/2D en vivo
python scripts/harness_cli.py models                               # Tabla Gemini 4 y equivalencias multi-CLI
python scripts/harness_cli.py route "auditar iam en prod"          # Calcular tier y modelo recomendado
python scripts/harness_cli.py guard "terraform destroy"            # Evaluar comando vs 124 guardrails
python scripts/harness_cli.py audit [--root DIR] [--json]          # Scorecard determinista /80 + top 3 acciones
python scripts/harness_cli.py mode [auto|dev|review|research]      # Cambiar contexto operativo compacto
python scripts/harness_cli.py hook-profile [minimal|standard|strict] # Rigor de hooks por entorno
python scripts/harness_cli.py hookify list | add <slug> ...        # Reglas declarativas locales .agents/hookify/
python scripts/harness_cli.py instinct status | add | promote | evolve # Aprendizaje continuo atómico (0.3-0.9)
python scripts/harness_cli.py checkpoint create|verify|list <name> # Puntos de control Git con diff y delta G1-G7
python scripts/harness_cli.py drift [--fix] [--json]               # Auditar/reparar sync SHA-256 (repo/.agents/plugin/global)
python scripts/harness_cli.py projects [--switch <slug>]           # Listar o cambiar proyecto SDD activo
python scripts/harness_cli.py start api-pagos --template saas      # Bootstrap SDD/GTM (default|saas|gtm-launch|enterprise-app|api|web|data|iac)
python scripts/harness_cli.py reset [--idle]                       # Reiniciar compuertas G1..G7 o volver a espera
python scripts/harness_cli.py token-audit [--json]                 # Auditoría exacta de tokens/turno (workspace + plugins)
python scripts/harness_cli.py handoff [--out HANDOFF.md]           # Snapshot <=35 líneas (~250 tok) para /compact o chat limpio
python scripts/harness_cli.py gate check [--strict] [--json]        # Verificar evidencia automática G1..G7
python scripts/harness_cli.py map [--out PATH]                     # Generar índice compacto CODEBASE-MAP.md
python scripts/harness_cli.py budget [--json]                      # Presupuesto FinOps y alerta /compact
python scripts/harness_cli.py report [--out PROJECT-REPORT.md]     # Reporte ejecutivo 1 página (G1-G7 + FinOps)
python scripts/harness_cli.py replay [--limit 25] [--json]         # Línea de tiempo de sesión y ahorro FinOps USD
python scripts/harness_cli.py new-skill <nombre>                   # Crear skill validado contra validate.py
python scripts/harness_cli.py new-agent <nombre> [--tier T1]       # Crear subagente validado contra validate.py
python scripts/harness_cli.py dedup [--target DIR] [--apply]       # Deduplicar .agents/ en repos destino
python scripts/harness_cli.py sync-issues [--apply]                # Sincronizar tareas pendientes a GitHub Issues
python scripts/harness_cli.py upgrade <repo> [--apply]             # Actualizar harness preservando specs y estado
python scripts/harness_cli.py cost-report [--json]                 # Reporte FinOps y ahorro en logs de pruebas
python scripts/benchmark_tokens.py [--json]                        # Medición exacta de ahorro de tokens vs baseline
python scripts/harness_cli.py analyze [repo] [--write] [--json]    # Project Intel v2: lenguajes, frameworks, hotspots, fan-in
python scripts/harness_cli.py impact <archivo> [--context-pack]    # Change Impact Analyzer y Context Pack acotado
python scripts/harness_cli.py slice <archivo> [--outline|--symbol] # AST Outline & Symbol Slice (0 tokens LLM)
python scripts/harness_cli.py eco --prune|--restore [--apply]      # Pruning reversible de skills a .agents/skills.archived/
python scripts/harness_cli.py eco --compare <baseline.json>        # Comparativa reproducible contra baseline inmutable
python scripts/harness_cli.py eval run|compare [--out PATH]        # Evaluation Lab L1-L3 (Scenarios A-E) y detección de regresiones
python scripts/harness_cli.py data profile|quality|schema|sql-lint # Data Lab streaming (MAX_EXACT_DISTINCT=10_000, SHA-256 dups)
python scripts/harness_cli.py evidence list|record [--gate G5]     # Evidence Engine v2.1 (SHA completo + huella worktree)
python scripts/harness_cli.py run create|list|show|next|pause|...  # Task Graph DAG, checkpoints y aprobaciones SHA-256
python scripts/harness_cli.py memory add|query|prune --project P   # Memoria aislada por proyecto (anti-secretos / anti-poisoning)
python scripts/harness_cli.py inventory [--json]                   # Inventario real en vivo desde disco
python scripts/harness_cli.py docs audit [--json]                  # Auditoría de consistencia README/CHANGELOG/inventario
python scripts/harness_cli.py doctor --deep [--json]               # Diagnóstico integral (validate, drift, EOL, refs, docs, Office)
python scripts/harness_cli.py company show|init                    # Contexto empresarial BRAND-CONTEXT.md
python scripts/harness_cli.py squad list|run|export                # Squads multi-departamento y export HTML/PDF
python scripts/harness_cli.py eco [--plan|--bench|--profile-auto]  # Diagnóstico y benchmark de ahorro de tokens
python scripts/harness_cli.py ship <repo> [--profile auto|nano|..] # Onboarding 1-comando con deduplicación automática
python scripts/harness_cli.py install-git-hooks                    # Instalar pre-commit bloqueador de secretos
```

---

## Cómo Extender el Harness

1. **Añadir o editar una regla por lenguaje (`glob`):** agrega un `.md` en `.agents/rules/` con `trigger: glob` y ejecuta `python scripts/build_antigravity_harness.py` (o actualiza `build_antigravity_harness.py` para regenerar también el paquete del plugin).
2. **Añadir un rol o skill nuevo:** crea `.agents/skills/<nombre>/SKILL.md` (o registra en `scripts/extra_pack_v4.py`), añádelo al roster de `scripts/office_data.py` + `assets/office/js/roster.js` + `assets/office/js/config.js`, y ejecuta `python scripts/install_antigravity.py --test` para comprobar paridad 1-a-1 y distancia `>= 1.1`.
3. **Añadir reglas a `scripts/routing_engine.py`:** todas las interfaces (`agy_hooks_src.py`, `harness_cli.py`, `office_data.py`) heredan automáticamente cualquier ajuste al estar centralizado.

### Changelog Resumido (`v4.1` → `v8.3`, detalle completo en [`CHANGELOG.md`](CHANGELOG.md))
- **`v8.3.0` (Universal AI Platform, Real CI Fixes & P2 Closure)**: Fases 4A–7 integradas (multiplataforma 5 familias Linux, adaptadores 5 capas + Windsurf, cliente HTTP multiprotocolo + **AWS Bedrock SigV4 stdlib**, orquestador multi-agente DAG con memoria privada/conflictos/resume, 7 adaptadores CLI externos, config universal 6 niveles + router 8 estrategias + benchmarks de equivalencia), builder `--standalone` sin clon externo, panel **Universal AI** en Oficina Virtual, fixes reales de CI en `macos-latest` y `opensuse/leap:15.6` (`PYTHONUTF8=1`), 26/26 `write_text()` con LF explícito y refactorización de complejidad en `execute_office_operation`/`evaluate_gates`/`collect_office_state`.
- **`v8.2.0` (Ultra-Eco v4 · Guardrail `force_ask`, AST Slice, Pruning Reversible & MCP Compacto)**: guardrail `force_ask` en `read_file` para lecturas grandes sin rango (`>400L`/`>45KB`/lockfiles/CSV/logs), `it-engine slice --outline|--symbol|--range`, pruning reversible a `.agents/skills.archived/` + `--restore`, **4 dispatchers MCP compactos** (`office_view`, `office_state`, `office_action`, `office_audit`; `-80%` tools, `-60.8%` schema `5,968 B -> 2,339 B`, `20` handlers internos preservados; `IT_ENGINE_LAB_MCP_COMPACT=0` modo legacy), `impact --context-pack`, colapso de stacktraces / `git diff` >12KB, higiene de Prompt Cache (`SessionStart`→`PreInvocation`) y `token-audit` completo + `eco --compare`. *(Baseline inmutable guardado en `harness/benchmarks/baseline-v8.1.1.json`.)*
- **`v8.1.1` (Maintenance Release · Windows CI LF & `exec-test` Process-Tree/Pipe Hygiene)**: Win32 Job Object (`KILL_ON_JOB_CLOSE`) y gestión POSIX de grupos de procesos en `exec-test`, corrección de pipes heredados, Test #26 de regresión y normalización EOL (`* text=auto eol=lf`) en `.gitattributes`.
- **`v8.1.0` (Robustez · Evidence v2.1, Intel v2 & Impact, Data Lab Streaming & Docs Audit)**: **Evidence Engine v2.1** con SHA completo de `HEAD`, huella SHA-256 real del contenido staged/unstaged/untracked (excluyendo `harness/state/`) y estados `valid`/`stale`/`unverifiable`; **Project Intel v2** (detección de 12 frameworks + imports JS/TS con aliases `tsconfig`/`jsconfig`/framework) y **`it-engine impact <archivo>`** (dependientes confirmados/inferidos/desconocidos y tests candidatos, explícitamente no exhaustivo); **Data Lab streaming** para CSV/TSV/JSON/JSONL con `MAX_EXACT_DISTINCT = 10_000` y hashes SHA-256 acotados; `audit_docs_consistency()` endurecido + validación cruzada `README`/`CHANGELOG`/inventario; recorte de tail de `exec-test` a 10 líneas cuando `rc == 0` sin errores. *(Backlog futuro `v8.2.0` Ultra-Eco v4: guardrail de lecturas grandes, AST slice, pruning real de skills, consolidación MCP, Context Pack, compresión general, Prompt Cache y ampliación de `token-audit`.)*
- **`v8.0.0` (Project Understanding Engine, Evaluation Lab L1–L3 & Data Lab)**: `it-engine analyze`, `eval run|compare` (Scenarios A–E en repos git aislados) y `data profile|quality|schema|sql-lint`.
- **`v7.5.0` (Task Graph DAG, SHA-256 Approvals & Isolated Memory)**: `harness_runs.py`, `harness_memory.py` y Run Monitor en Oficina Virtual.
- **`v7.4.0` (Evidence Engine v2, Router 2.0 & Live Inventory)**: `evidence.jsonl`, **`70` prompts categorizados** (`explain_route`), `inventory` y `docs audit`.
- **`v7.3.0` (role-ux-ui WCAG 2.2 AA, Ultra-Eco v3 & Modular Doctor)**: `docker/k8s` compaction, `ship --no-duplicate`, `eco --bench`, export PDF 1-clic y `harness_doctor.py`.
- **`v7.2.0` (38 Roles / 56 Especialistas, 6 Squads & 9 Workflows)**: `company_pack_v7.py` (`cto-advisor`, `presales-solutions`, `scrum-delivery`, `pentester-redteam`, `mlops-platform`), squads `rfp`/`redteam` y `doctor --deep`.
- **`v7.1.0` (Full IT Company OS · 4/4 Workflows, CEO Form, `ship` & 24 Tasks)**: workflows nativos completos (`company_launch_squad.py`, `company_audit_client_squad.py` -> **`7` workflows AST**), **20 tools MCP** (`office_set_company` + visor seguro `squad:<archivo>.md` y `POST /api/company`), formulario de empresa y lista clicable de entregables en Oficina Virtual, comando 1-clic **`it-engine ship <repo>`**, wizard `[7..9]`, **24 tareas VS Code** duales `python3`/`python` y portada `assets/banner.svg` `RELEASE v7.1.0`.
- **`v7.0.0` (IT Company OS & CI Fix)**: los **33 `role-*`** enriquecidos como playbooks ejecutables (`Entrada mínima`, `Entregable estándar`, `Checklist`, `Handoff`, **0 tokens extra/turno**), onboarding empresarial `it-engine company init|show` ([`scripts/harness_company.py`](scripts/harness_company.py)), **4 Squads multi-departamento** (`proposal`, `launch`, `incident`, `audit-client`) + 2 workflows `run_workflow`, **certificación `33/33` roles** en `run_evals_offline.py` (`11/11`), panel **CEO · Squads Empresa TI** en Oficina Virtual (**19 tools MCP** incl. `office_run_squad`) y fix de CI en `ubuntu-latest` + `windows-latest`.
- **`v6.6.0` (Dynamic `agy models`, `Gemini Helium`, Nano Zero-Noise & Multi-Project Sync)**: detección automática en vivo de modelos reales vía `agy models` (`Helium`, `Hydrogen`, `Neon`, `Carbon`, `Orchestrator`, `Claude 5.5` — caché 5 min en [`scripts/runtime_detector.py`](scripts/runtime_detector.py)), upgrade `T1_fast` **`Gemini 4 Argon -> Gemini Helium`** con alias retrocompatible, perfil **`--profile nano`** (`3` skills, `3` subagentes, `AGENTS.md <= 700B` ≈ `~340 tok/turno`), **Hooks Cero-Ruido** por defecto (`IT_ENGINE_LAB_VERBOSE_HOOKS=1` opt-in), **dieta de schemas MCP** (~55% menos bytes en 18 tools), `it-engine eco --plan` copy-ready, fix multi-proyecto en [`scripts/office_data.py`](scripts/office_data.py) (`normcase` Windows + aislamiento sin fuga de estado + indicador `live_active`), y UI Oficina sin recortes (`#topbar`/`.ins-head`/`.card-row`).
- **`v6.5.0` (Real Antigravity/Runtime Telemetry, Ultra-Eco v2 & Auto-Profile)**: detector puro stdlib [`scripts/runtime_detector.py`](scripts/runtime_detector.py) (`transcript.jsonl` + CLIs/IDEs locales `agy`, VS Code, Cursor, Gemini CLI, Claude Code, Codex, Ollama + `.harness-models.json` overrides), compresor universal `exec-test` (ANSI/`\r`/dedup `xN` + `npm install`/`uv sync`/`docker build`/`terraform plan`), umbral real de `/compact` (`IT_ENGINE_LAB_COMPACT_TOKENS=120000`), guardia de lectura sin rango `>45KB`, compactación de 17 subagentes (`<=95` chars), `--profile auto`, comandos `it-engine models --detect/--sync-detected` e `it-engine eco`, y **18 tools MCP** (`office_detect_runtimes` + `GET /api/runtimes` + tarjeta **Modelo Real y Cache** en Oficina Virtual).
- **`v6.4.0` (Cross-Platform CLI Linux/Windows/macOS, Control v6.4 & Playwright QA)**: instalador global sin dependencias `install_antigravity.py --install-cli` (`it-engine.cmd` + POSIX `it-engine`), `.gitattributes` LF/CRLF uniforme, `.vscode/tasks.json` dual `python3`/`python` + `pre-commit` POSIX, descubrimiento multi-OS de workspaces recientes, **17 tools MCP** + Control completo en Oficina Virtual (perfiles `minimal|standard|strict`, Checkpoints Git e Instintos `add|reinforce`) y suite visual opcional [`scripts/qa_office_playwright.py`](scripts/qa_office_playwright.py) (`1280×720` + `720×640`).
- **`v6.3.1`–`v6.3.2` (Telemetría Viva 45s, SHA-256 Multi-Workspace & Responsive)**: limpieza de foco/pasos por prompt, tracking de lectura de archivos (`Leyendo <archivo>`), cooldown visual de 45s tras `stop-gate`, decodificación `exec-test`, auto-descubrimiento SHA-256 de repos en `plugin_data/state/`, gráficas por ruta Gemini 4, overlay drawer responsive `<=780px` y A11y (`aria-selected`/`aria-pressed`).
- **`v6.3.0` (CLI Colorizado, 3D Real & Oficina Viva)**: motor visual ANSI puro stdlib ([`scripts/harness_ui.py`](scripts/harness_ui.py)) con tablas/barras/badges en todos los comandos (`--color`/`--no-color`), pantallas y TV proyectadas en **3D real (`ctx.transform`)** sin despegarse al rotar 360°, pabellón simétrico con columnas esquineras y ventanas Oeste, animaciones visibles en 51 agentes (`desk` chispas, café, pizarra, racks tablet, charlas), selector de proyecto 1-clic y texto seleccionable en Inspector.
- **`v6.2.0` (ECC Integration · Anti-Sabotage, Hookify, Instincts & `/80` Audit)**: integración selectiva de `affaan-m/ECC` en 100% Python stdlib: protección anti-sabotaje de configs de linters (`PROTECTED_LINTER_CONFIGS`), anti-bypass Git inteligente (`--no-verify` / `core.hooksPath` / `HUSKY=0`, **124 guardrails**), detector de `console.log`/`breakpoint()` en `stop-gate`, perfiles de hooks (`minimal|standard|strict`) + reglas declarativas `.agents/hookify/*.md`, instintos atómicos v2 (`harness_instincts.py` `0.3–0.9`, `promote`, `evolve`), Scorecard determinista `/80` (`harness_audit.py`), modos (`dev|review|research`), checkpoints Git, **4 skills curados** (`verification-loop`, `tdd-workflow`, `search-first`, `continuous-learning` -> **54 skills**) y Control v6.2 en Oficina Virtual (**13 tools MCP**).
- **`v6.1.0` (FinOps USD, Replay, Office Actions & Release CI)**: estimador **FinOps USD** + comando `harness_cli.py replay`, Oficina Virtual con **11 tools MCP** (selector interactivo de proyectos `office_switch_project`, botón **`Abrir IDE`** vía `toggle-aux-pane` con `file_uri`, **`Exportar Reporte`** 1-clic `office_export_report` y ahorro USD en FinOps), perfiles custom por repo (`.harness-profile.json`), lint post-edición opcional (`IT_ENGINE_LAB_FAST_LINT=1`), ruteo calibrado **`45/45` (`100.0%`)**, workflow automático `.github/workflows/release.yml` y 17 tareas VS Code.
- **`v6.0.0` (Control Center, SSOT & 120 Guardrails)**: Single Source of Truth ([`scripts/harness_meta.py`](scripts/harness_meta.py) + `drift --fix`), motor unificado de secretos ([`scripts/harness_secrets.py`](scripts/harness_secrets.py)), **120 guardrails**, Oficina Virtual **Control Center** (**19 módulos** `< 220` L / 0 emojis, **9 tools MCP** incl. `office_copy_text` con portapapeles nativo OS + `Enviar al chat`, caché `_UI_CACHE` anti-polling, simulador de guardrails, visor de artefactos y Tablero Kanban SDD), fix de `exec-test` en Windows PowerShell + auto-handoff, `projects`, [`pyproject.toml`](pyproject.toml) (`it-engine`), 16 tareas VS Code, `260` pruebas y `45` prompts de eval.
- **`v5.6.0` (Ultra-Eco Token Engine)**: compactación estática a **`~70%` ahorro vs baseline** (`AGENTS.md` ultra-slim + descripciones `<= 85` chars), filtro `exec-test` ampliado a `ruff check`, `mypy`, `eslint`, `tsc`, `npm run build`, `cargo check/build`, `go vet` y `test_hooks.py`; nuevos comandos `token-audit`, `handoff` (`<= 35` líneas) e `install_antigravity.py --pause-plugin` / `--resume-plugin`; tarjeta de **Tokens/Turno** en FinOps y `HARNESS_VERSION` centralizado.
- **`v5.5.0`**: identidad **Warm Editorial Craft (`Lumire`)** 100% unificada en `logo.svg`, `banner.svg`, mobiliario 3D, `labFloor` y paneles; **Minimapa/Radar 2D** click-to-pan + atajos `1..7` / `Espacio` / `F` / `/` + replay en **Actividad** (`previewFeedItem`); generadores validados `new-skill` y `new-agent`, reporte ejecutivo `report` (`PROJECT-REPORT.md`) y `_POLICY_CACHE` en hooks.
- **`v5.1`–`v5.4`**: perfil `--profile lean`, `--no-duplicate`/`dedup`, `gate check --strict`, `CODEBASE-MAP.md`, `budget` + alerta `/compact`, `sync-issues`, `upgrade` con preservación de perfil, `write_atomic_json()` con reintentos Win32 y matriz CI Linux + Windows + Node 20.
- **`v5.0.0` (Enterprise & Business Edition)**: **7** nuevos roles de empresa/marketing (`role-marketing-pm`, `role-growth-seo`, `role-copywriter-brand`, `role-sales-revops`, `role-customer-success`, `role-legal-compliance`, `role-finance-bizops`) + **2** subagentes (`gtm-strategist`, `business-analyst`), ala 3D **Growth, Marketing y Negocio** (**51** especialistas, **26** escritorios), perfiles `--profile tech|business|enterprise`, plantilla `harness/company/BRAND-CONTEXT.md` y templates SDD/GTM `saas`, `gtm-launch`, `enterprise-app`.
- **`v4.6.0`**: logo SVG propio en topbar/Flujo 2D, zoom `+`/`-`, `WASD` rotado, `ui-finops.js`, `--ide-into` autocontenido, rotación de `audit.jsonl`, compactación de tokens + `benchmark_tokens.py` y respaldo CI sin `it-engine-lab/`.
- **`v4.5.0`**: rotación 3D real 360° en `pushPrism()`, Patio Jardín despejado, comando `harness_cli.py health`, eventos `event: "route"` y preservación de telemetría en rebuilds.
- **`v4.4.0`**: corrección live sync `plugin_data`/`plugin-data`, motor unificado `routing_engine.py`, Git + pre-commit secret guard + CI, `eval_model = "pro"` y Studio Craft (`renderer-details.js`).
- **`v4.1`–`v4.3`**: arquitectura modular de Oficina Virtual sin demos, escala `Bajo -> Muy Alto`, 42 especialistas y reinicio real de `G1..G7`.

---

## Estructura del Repositorio

```text
├── .agents/                        # Configuración nativa Antigravity (17 agentes, 59 skills, 11 reglas, hooks)
├── .cursor/ · .gemini/ · .vscode/ · .github/   # Puentes Multi-IDE, MCP y workflow CI
├── assets/
│   ├── logo.svg                    # Emblema Architectural Studio (256x256, usado también en plugin.json)
│   ├── banner.svg                  # Banner hero del repositorio (1200x320)
│   └── office/                     # Oficina Virtual modular (19 archivos < 220 líneas, 0 emojis)
├── docs/                           # Guías detalladas en español
│   ├── GUIA-RAPIDA.md
│   ├── CATALOGO-AGENTES.md
│   ├── OFICINA-VIRTUAL.md
│   └── ARQUITECTURA-Y-CUSTOMIZACION.md
│   ├── harness/                        # Protocolo SDD, routing.yaml, company/BRAND-CONTEXT.md, guardrails y estado
├── plugin/it-engine-lab/           # Paquete autocontenido distribuible para Antigravity Plugin Manager
├── scripts/
│   ├── harness_meta.py             # SSOT de versión (8.3.0), perfiles (+ .harness-profile.json) y sync/drift SHA-256
│   ├── harness_doctor.py           # Inventario real, audit_docs_consistency() y doctor --deep
│   ├── harness_evidence.py         # Evidence Engine v2.1 (SHA completo + huella SHA-256 worktree + valid/stale/unverifiable)
│   ├── harness_runs.py             # Task Graph DAG, Run Ledger y aprobaciones SHA-256
│   ├── harness_memory.py           # Memoria aislada por proyecto (anti-secretos / anti-poisoning)
│   ├── harness_intel.py            # Project Intel v2 (frameworks + JS/TS aliases) y Change Impact Analyzer
│   ├── harness_eval_lab.py         # Evaluation Lab L1-L3 (Scenarios A-E + compare)
│   ├── harness_data_lab.py         # Data Engineering Lab streaming (MAX_EXACT_DISTINCT=10_000, SHA-256 dups)
│   ├── runtime_detector.py         # Detector read-only de runtimes locales, modelo real y cache (transcript.jsonl)
│   ├── harness_ui.py               # Motor ANSI colorizado, tablas Unicode/ASCII y barras FinOps (100% stdlib)
│   ├── harness_secrets.py          # Motor unificado de secretos (hooks + G4 + pre-commit)
│   ├── harness_hookify.py          # Perfiles de hooks (minimal|standard|strict) y reglas .agents/hookify/*.md
│   ├── harness_instincts.py        # Instintos atómicos v2 (0.3-0.9, project/global, promote, evolve)
│   ├── harness_audit.py            # Scorecard determinista /80 en 8 categorías + top_actions
│   ├── routing_engine.py           # Motor único de esfuerzo Gemini 4 (70/70) y descubrimiento SHA-256 plugin_data
│   ├── agy_hooks_src.py            # Motor de hooks UTF-8/ASCII seguro + config-protection + anti-bypass + cooldown 45s
│   ├── office_mcp_server.py        # Servidor MCP App SEP-1865 (4 dispatchers compactos / 20 handlers internos; IT_ENGINE_LAB_MCP_COMPACT=0 legacy)
│   ├── office_data.py              # Colector de telemetría viva, FinOps USD y rutas recientes
│   ├── render_office_snapshot.py   # Compilador en memoria de los 19 módulos de oficina
│   ├── harness_cli.py              # CLI universal (instalable globalmente como `it-engine` en Linux/Windows/macOS)
│   ├── qa_office_playwright.py     # Suite opcional de QA visual headless (desktop 1280x720 + sidecar 720x640)
│   ├── benchmark_tokens.py         # Benchmark reproducible de ahorro de tokens y exec-test
│   ├── enterprise_pack_v5.py       # Pack empresarial (7 roles marketing/legal/finanzas + 2 subagentes)
│   ├── build_antigravity_harness.py # Constructor workspace + plugin + multi-IDE (VS Code python3/python)
│   ├── install_antigravity.py      # Doctor (--check), batería (--test), shims `--install-cli` e instalador (--ide-into / --into)
│   ├── run_evals_offline.py        # 11 evaluaciones constitucionales offline (70 prompts calibrados)
│   └── test_hooks.py / test_v5_features.py / test_v6_features.py  # Suite completa (285 pruebas + E2E Node.js)
├── pyproject.toml                  # Empaquetado opcional CLI `it-engine` (0 dependencias externas)
├── CHANGELOG.md                    # Historial completo de versiones v4.0 -> v8.2
├── AGENTS.md                       # Router principal (< 24 KB)
├── CONSTITUTION.md                 # 11 Artículos Constitucionales vinculantes
├── GEMINI.md                       # Instrucciones para Gemini CLI
├── LICENSE                         # Licencia MIT (JoseOlannn)
└── README.md                       # Este documento
```

---

## Resolución de Problemas (FAQ)

- **La Oficina dice `Snapshot estatico · abre IT Engine Office o --serve`:** estás mirando la vista congelada dentro del chat (`<agent-embed>`). Abre el panel lateral **`IT Engine Office`** en Antigravity (o pulsa **`EN VIVO`**) o corre `python scripts/harness_cli.py office --serve --open`.
- **`pre-commit` bloqueó mi commit por un patrón tipo `AKIA...` en un test:** nunca uses `--no-verify`; arma literales de prueba concatenando cadenas (`"AKIA" + "IOSFODNN7EXAMPLE"`), igual que en [`scripts/test_hooks.py`](scripts/test_hooks.py).
- **Quiero reiniciar el protocolo desde Fase 1 sin borrar historial:** ejecuta `python scripts/harness_cli.py reset` (o `start <nuevo-slug> "<brief>"`) para devolver `G1..G7` a `pending`.
- **Error de conexión Chrome DevTools en pruebas visuales E2E:** abre Chrome y activa `chrome://inspect/#remote-debugging` si deseas inspeccionar la UI web con el subagente `browser`.

---

## Documentación Detallada (`docs/`)

| Documento | Contenido |
|---|---|
| [`docs/GUIA-RAPIDA.md`](docs/GUIA-RAPIDA.md) | Puesta en marcha en 2 minutos, `--template` y comandos rápidos |
| [`docs/CATALOGO-AGENTES.md`](docs/CATALOGO-AGENTES.md) | Detalle de los 56 especialistas, 17 subagentes, 59 skills (38 roles) y matriz Gemini 4 |
| [`docs/OFICINA-VIRTUAL.md`](docs/OFICINA-VIRTUAL.md) | Arquitectura de los 19 módulos, matriz interactivo vs estático, Control Center (4 dispatchers MCP / 20 handlers) y sincronización en vivo |
| [`docs/ARQUITECTURA-Y-CUSTOMIZACION.md`](docs/ARQUITECTURA-Y-CUSTOMIZACION.md) | Extensión de reglas, skills, `routing_engine.py`, `--ide-into`, rotación y CI |
| [`docs/COMPATIBILIDAD-MULTIPLATAFORMA.md`](docs/COMPATIBILIDAD-MULTIPLATAFORMA.md) | Matriz Windows/macOS/5 familias Linux (Debian, Red Hat, Arch, SUSE, Alpine `musl`), headless y ciclo de vida CLI |
| [`docs/ARQUITECTURA-UNIVERSAL-IA.md`](docs/ARQUITECTURA-UNIVERSAL-IA.md) | Ecosistema Universal de IA: 5 capas de adaptadores (11 proveedores, 6 agentes, 5 IDEs incl. Windsurf, 5 protocolos) y `.harness-adapters.json` |
| [`docs/ORQUESTACION-MULTIAGENTE.md`](docs/ORQUESTACION-MULTIAGENTE.md) | Runtime multi-agente (Fase 5): DAG con olas paralelas, bus de mensajes, memoria compartida, permisos, aprobaciones Art. III y CLI `orchestrate` |
| [`docs/EXTERNAL-AGENT-RUNTIME.md`](docs/EXTERNAL-AGENT-RUNTIME.md) | Runtime de agentes externos (Fase 6): adaptadores oficiales (`codex`, `claude`, `gemini`, `agy`, `cursor`, `code`, `windsurf`), router híbrido, memoria privada, *prompt-injection* y CLI `agents` |
| [`docs/UNIVERSAL-AGENT-CONFIGURATION.md`](docs/UNIVERSAL-AGENT-CONFIGURATION.md) | Configuración universal (Fase 7): modos `single`/`hybrid`/`multi`/`auto`, separación `provider_http`/`agent_cli`/`ide_bridge` y diagnóstico de 6 estados |
| [`docs/ADAPTIVE-AI-ROUTING.md`](docs/ADAPTIVE-AI-ROUTING.md) | Router adaptativo (8 estrategias, compuertas de privacidad/autorización y compatibilidad segura de fallback) |
| [`docs/PROVIDER-COMPATIBILITY-MATRIX.md`](docs/PROVIDER-COMPATIBILITY-MATRIX.md) | Matriz honesta de compatibilidad y nivel real de verificación por proveedor, agente CLI y SO |
| [`docs/USER-CONFIGURATION.md`](docs/USER-CONFIGURATION.md) | Jerarquía de precedencia (`defaults → task`), referencias seguras de credenciales y ejemplos single/hybrid/local |
| [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md) | Benchmarks de equivalencia estructural con separación `measured`/`estimated`/`unavailable` |

---

## Licencia

Distribuido bajo licencia **[MIT](LICENSE)** — Copyright © 2026 **JoseOlannn**.  
Basado en el proyecto upstream **IT Engine Lab** (MIT License, Copyright © 2026 Isaí Alejandro).

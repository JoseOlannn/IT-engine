# Catálogo Completo de Especialistas (56 en Oficina · 59 Skills · v7.5.0 Enterprise)

El equipo combina **1 Orquestador**, **17 Subagentes ejecutores** y **38 Roles especialistas** (30 técnicos + 8 enterprise/GTM/legal/finanzas/pre-sales), organizados con control preciso de niveles de esfuerzo adaptativo y conocimiento con **Gemini 4** unificados mediante `scripts/routing_engine.py`.

---

## Niveles de Esfuerzo Adaptativo por Complejidad (`routing.yaml` & `scripts/routing_engine.py`)

Un mismo rol (p. ej. `/role-developer` o `/role-ux-ui`) ajusta su nivel de conocimiento y modelo automáticamente según la tarea:
- **`T0` (`flash_lite` / Bajo / `low`)** — **Gemini 4 Hydrogen**: tareas de tipografía, formato, boilerplate, documentación desde evidencia, `/retro`, `release-manager`.
- **`T1_fast` (`flash` / Bajo-Medio / `low_medium`)** — **Gemini Helium**: inspección rápida, investigación, comprobación de credenciales, FinOps, Pre-Sales RFP, scripts y consultas SQL sencillas (`S`).
- **`T1` (`flash` / Medio / `medium`)** — **Gemini 4 Neon**: implementación estándar (`S/M`), pruebas, módulos IaC, pipelines, refactors, móvil, UX y accesibilidad.
- **`T2` (`pro` / Alto / `high`)** — **Gemini 4 Carbon**: Orquestador, Fases 1–3 (`G1..G3`), arquitectura, seguridad, depuración de causa raíz, API security (`eval_model = "pro"` en comités).
- **`T3` (`pro` + `/boost` / Muy Alto / `very_high`)** — **Gemini 4 Carbon + `/boost`**: acciones críticas (`prod`/`iam`/`secret`/`delete`), incidentes SEV1, rollbacks y decisiones irreversibles.
- *Nota sobre persistencia y verificación por turno*: El esfuerzo adaptativo se preserva mediante `inherit` en llamadas consecutivas del mismo turno hasta que el `stop-gate` devuelve el estado a `idle`, cada cambio de prompt registra `event: "route"` en `audit.jsonl`, y los despachos reales con cambio de modelo ocurren al delegar `invoke_subagent(..., Model="flash_lite" | "flash" | "pro")` (comprobable con `python scripts/harness_cli.py health`).

---

## 1. Dirección y Subagentes (1 + 17, con `model:` explícito)

| Personaje | Tier / Esfuerzo Adaptativo | Cuándo usarlo |
|---|---|---|
| **Orquestador** | Carbon (`T2` / Alto) | Coordina Fases 1–7 (`/protocol`), selecciona roles y valida compuertas (`G1..G7`) |
| **Planner** | Carbon (`T2` / Alto) | Redacta `spec.md`, `plan.md` y desglosa `tasks.md` |
| **Architect** | Carbon (`T2` / Alto) | Propone decisiones de arquitectura y trade-offs avanzados |
| **Critic** | Carbon (`T2` / Alto) | Audita specs y diffs buscando huecos o tests débiles |
| **Security** | Carbon (`T2` / Alto) | Auditoría DevSecOps de IAM, red, contenedores y secretos |
| **Debugger** | Carbon (`T2` / Alto) | Aísla causa raíz de bugs complejos y agrega test de regresión |
| **Evaluator** | Carbon (`T2` / Alto) | Pruebas caja negra del sistema vivo (HTTP, SQL, UI en navegador) |
| **Implementer** | Neon (`T1` / Medio) | Ejecuta tareas S/M de `tasks.md` (también en paralelo `[P]`) |
| **Tester** | Neon (`T1` / Medio) | Escribe pruebas unitarias/integración con logs filtrados |
| **Refactorer** | Neon (`T1` / Medio) | Refactoriza código manteniendo contratos y tipado estricto |
| **Perf-Profiler** | Neon (`T1` / Medio) | Mide latencia p95, memoria, N+1 SQL y peso de bundles |
| **Researcher** | Helium (`T1_fast` / Bajo-Medio) | Consulta documentación oficial y límites cloud vigentes |
| **Cred-Checker** | Helium (`T1_fast` / Bajo-Medio) | Valida conexiones externas read-only sin imprimir secretos |
| **GTM-Strat** | Carbon (`T2` / Alto) | Audita lanzamiento Go-To-Market: posicionamiento, SEO, tracking y compliance |
| **Biz-Analyst** | Neon (`T1` / Medio) | Traduce objetivos en casos de negocio, KPIs, flujos BPMN y requisitos G1 |
| **Release-Manager** | Hydrogen (`T0` / Bajo) | Gestiona versionado semántico, changelogs y artefactos de release |
| **Doc-Writer** | Hydrogen (`T0` / Bajo) | Redacta READMEs, guías y runbooks desde evidencia real |
| **Retro** | Hydrogen (`T0` / Bajo) | Cierra proyectos en `LESSONS.md` y mejora el harness |

---

## 2. Roles Especialistas (38 Roles: 30 Tech + 8 Enterprise)

- **Dirección, Producto y Arquitectura**: `/role-cto-advisor`, `/role-product-owner`, `/role-project-manager`, `/role-scrum-delivery`, `/role-solutions-architect`, `/role-software-engineer`.
- **Frontend y Diseño**: `/role-ux-ui`, `/role-frontend`, `/role-accessibility`.
- **Backend, Datos e IA**: `/role-developer`, `/role-backend-api`, `/role-dba`, `/role-ai-engineer`, `/role-mlops-platform`, `/role-automation`, `/role-data-engineer`, `/role-data-scientist`, `/role-data-analyst`, `/role-mobile`.
- **QA, Cloud, Seguridad y Operaciones**: `/role-qa-automation`, `/role-devops`, `/role-devsecops`, `/role-api-security`, `/role-pentester-redteam`, `/role-sre`, `/role-sysops`, `/role-sysadmin`, `/role-cloud-finops`, `/role-observability`, `/role-incident-commander`.
- **Growth, Marketing, Pre-Sales, Ventas, Legal y Finanzas (`v5.0`–`v7.2`)**: `/role-presales-solutions`, `/role-marketing-pm`, `/role-growth-seo`, `/role-copywriter-brand`, `/role-sales-revops`, `/role-customer-success`, `/role-legal-compliance`, `/role-finance-bizops`.

---

## 3. Skills Transversales (59 en total = 38 Roles + 21 Transversales)

| Skill | Categoría | Uso Principal |
|---|---|---|
| `/protocol` · `/quickstart` | Flujo y Onboarding | Máquina de estados de 7 fases y guía guiada de arranque en español |
| `/sdd-spec` · `/sdd-plan` · `/sdd-tasks` | SDD Autocontenido | Redacción de `spec.md`, `plan.md` y contratos `tasks.md` con tiers |
| `/stack-advisor` · `/repo-strategy` · `/deploy-advisor` | Arquitectura | Selección de stack, estrategia mono/poly-repo y plataforma de despliegue |
| `/git-workflow` · `/testing-strategy` · `/parallel-workflows` | Ingeniería | GitFlow/Conventional Commits, profundidad de tests y abanico `[P]` en paralelo |
| `/route` · `/harness-credentials` · `/harness-doctor` | Operación y Control | Consulta/override de Gemini 4, inventario de secretos y autodiagnóstico |
| `/virtual-office` · `/runbook` · `/retro` | Observabilidad y Cierre | Oficina Virtual 3D/2D, generación de manual operativo y lecciones en `LESSONS.md` |

---
project: enterprise-v5-pack
slug: enterprise-v5-pack
phase: 7
phase_status: completed
gates: {G1: passed, G2: passed, G3: passed, G4: passed, G5: passed, G6: passed, G7: passed}
next: "Proyecto cerrado (v8.2.0: Ultra-Eco v4 + modularización E1–E5 — 37 runtime scripts, 0 ciclos AST, higiene de empaquetado); listo para revisión/publicación o /protocol start <nuevo-slug>"
updated: 2026-12-22
---

# Progress

The frontmatter above is read by the hooks (`inject-phase.sh`, `session-context.sh`): keep the
keys exactly as they are and update `updated` whenever you change it. The log below is append-only;
start each line with the date and time (`YYYY-MM-DD HH:MM`) so phase durations can be reported.

## Log

- 2026-10-08 · harness · v1.0.0 installed. No active project.
- 2026-12-02 21:00 · protocol-ux-effort-v43 · Fases 1-4 completadas (spec.md validado G2, plan.md, tasks.md, G4 skipped_local) e iniciada implementacion T1-T3.
- 2026-12-02 21:11 · protocol-ux-effort-v43 · Fase 5 completada (T1-T5): start/reset G1..G7, clasificador adaptativo T0..T3, 16 modulos Oficina Limpia A+B+C, docs v4.3.0 y 206/206 tests. Avanzando a re-auditoria G6.
- 2026-12-02 · harness-v4-evolution · Fases 1-7 completadas: 37 skills, 12 subagentes, Oficina Pro 33 agentes, docs/ y wizard CLI.
- 2026-12-02 18:52 · office-live-v41 · Fases 5-7 completadas (G5/G6/G7 passed): oficina modular en 15 componentes, SEP-1865 en producción sin Demo/Vida toggle, modelos reales y hooks anti-cuelgues.
- 2026-12-02 19:02 · studio-design-effort-v42 · Fases 1-3 completadas (spec.md, plan.md, tasks.md).
- 2026-12-02 19:21 · studio-design-effort-v42 · T1-T3 completados y documentados en README.md, docs/CATALOGO-AGENTES.md, docs/OFICINA-VIRTUAL.md, docs/GUIA-RAPIDA.md y docs/ARQUITECTURA-Y-CUSTOMIZACION.md. Doctor check passed (14 pass, 0 fail).
- 2026-12-02 20:18 · studio-design-effort-v42 · Fases 5-7 completadas (G5/G6/G7 passed): Architectural Studio sin emojis (15 módulos <220 líneas), esfuerzos Bajo->Muy Alto con /boost (T0-T3), 42 especialistas / 15 subagentes / 43 skills, critic pro PASS, 202/202 tests y 8/8 evals.
- 2026-12-02 21:02 · protocol-ux-effort-v43 · Actualizados los 5 archivos de documentación en español a v4.3.0 (README, OFICINA-VIRTUAL, GUIA-RAPIDA, CATALOGO-AGENTES, ARQUITECTURA-Y-CUSTOMIZACION) cubriendo reinicio de protocolos, oficina limpia sin saturación y esfuerzo adaptativo. Verificación de documentación completada (archivos de código no modificados).
- 2026-12-02 21:44 · protocol-ux-effort-v43 · Fases 6-7 cerradas (G6/G7 passed): critic pro VERDICT PASS, 206/206 tests, 8/8 evals, 14/14 checks en workspace y plugin global v4.3.0.
- 2026-12-03: Proyecto `studio-polish-clean-v44` inicializado via `harness_cli.py` (Fase 1, `G1..G7` pendientes) — Live Office sync fix, Visual Estudio Pro, Clean Code y Git local
- 2026-12-03 03:59 · studio-polish-clean-v44 · Fases 5-7 cerradas (G5/G6/G7 passed): unificado `scripts/routing_engine.py` (`plugin_data`/`plugin-data` live sync + esfuerzo persistente por turno + `model:` en 15 subagentes + `eval_model="pro"`), removida fijación `workspace_path` en `mcp-bridge.js`, mejora visual Studio Craft (17 módulos `<220` líneas, 0 emojis), Git local + pre-commit + CI, `critic` `pro` VERDICT PASS (`212/212` tests, `8/8` evals, `14/14` doctor). Chrome DevTools QA marcado `UNVERIFIED` por `DevToolsActivePort` ausente en host.
- 2026-12-03 05:14 · office-3d-health-v45 · Mejora v4.5.0 completada: rotación 3D real 360° en `pushPrism()` (`CAM.targetAngle` + `Rot -45`/`+45`/`0 deg`), plano arquitectónico sin solapamientos (Patio Jardín despejado, Archivo en `(13.0, 7.3)`, Café en `(17.6, 5.2)`, `labFloor` ajustado para fila 3), comando `harness_cli.py health` + `event: "route"` + preservación de `audit.jsonl`, `VALIDATE_PY` con `IT_ENGINE_LAB_AUDIT=0`, `assets/banner.svg` + `docs/*.md` + `README.md` actualizados a `v4.5.0`.
- 2026-12-03 18:45 · studio-v46-polish · Mejora v4.6.0: emblema SVG integrado en topbar y Flujo 2D, botones zoom `-`/`+` y paneo `WASD` rotado, muro norte segmentado, módulo `ui-finops.js` (18 archivos `<220` líneas, 0 emojis), `--ide-into` autocontenido con scripts/assets hermanos, rotación automática de `audit.jsonl` (500 líneas) + deduplicación de `route`, `start --template <api|web|data|iac>` y `README.md`/`docs/` completos.
- 2026-12-03: Proyecto `enterprise-v5-pack` inicializado via `harness_cli.py` (Fase 1, `G1..G7` pendientes) — IT Engine Lab v5.0 Enterprise & Business Pack
- 2026-12-03 21:07 · enterprise-v5-pack · Fases 1-7 cerradas (G1..G7 passed): `scripts/enterprise_pack_v5.py` (7 roles marketing/growth/copy/sales/CS/legal/finance + 2 subagentes `gtm-strategist` y `business-analyst` + `BRAND-CONTEXT.md`), perfiles `--profile tech|business|enterprise`, plantillas `saas`/`gtm-launch`/`enterprise-app`, ala 3D `business-hub` (51 especialistas, 26 escritorios, 0 solapamientos, `AUTO_FOLLOW` `"business"`), `-55.1%` ahorro estático de tokens y `critic` (`pro`) `VERDICT: PASS`.
- 2026-12-07 21:30 · release-v6-control-center · Mejora v6.0.0 completada: SSOT `harness_meta.py` + `drift --fix`, motor unificado `harness_secrets.py`, 120 guardrails, Oficina Virtual Control Center (`ui-actions.js`, 19 módulos `<220` L / 0 emojis, 8 tools MCP + HTTP API, topbar `Doctor`/`Handoff`, tablero SDD), `exec-test` ampliado + `audit.jsonl` ASCII-safe + auto-handoff, `projects`, `pyproject.toml` (`it-engine`), `CHANGELOG.md`, 16 tareas VS Code y tests paralelos + 45 evals.
- 2026-12-08 00:40 · release-v61-finops-actions · Mejora v6.1.0 completada: ruteo 45/45 (100.0%), perfiles custom `.harness-profile.json`, estimador FinOps USD + `harness_cli.py replay`, Oficina Virtual con 11 tools MCP (`office_switch_project`, `office_export_report`, `Abrir IDE` vía `toggle-aux-pane` con `file_uri` y ahorro USD), fast-lint opcional (`IT_ENGINE_LAB_FAST_LINT=1`), `.github/workflows/release.yml` y tests paralelos.
- 2026-12-08 17:55 · release-v62-ecc-integration · Mejora v6.2.0 completada (7 pilares ECC en Python 3 stdlib): `PROTECTED_LINTER_CONFIGS` + `_detect_git_hook_bypass` + debug scan en `stop-gate`, `harness_hookify.py` (`minimal|standard|strict` + `.agents/hookify/*.md`), `harness_instincts.py` (`0.3-0.9`, promote, evolve), `harness_audit.py` (`/80`), modos `dev|review|research`, `checkpoint` Git, 4 skills (`verification-loop`, `tdd-workflow`, `search-first`, `continuous-learning` -> 54 total), 124 guardrails y Oficina Virtual Control v6.2 (13 tools MCP).
- 2026-12-08 18:15 · release-v63-visual-3d-cli · Mejora v6.3.0 completada: `scripts/harness_ui.py` (tablas/barras/badges ANSI puros stdlib con VT100 Windows + `--color`/`--no-color` en todos los comandos), pantallas 3D reales `ctx.transform` en monitores y TV de juntas (`drawProjectedScreen3D`/`drawWallTv3D`), pabellón simétrico con columnas esquineras y ventanas Oeste (`drawWestWindow`), animaciones de actividades en 51 agentes (`renderer-agents.js`/`life.js`), selector de proyectos 1-clic y selección libre de texto en Inspector.
- 2026-12-08: Proyecto activo cambiado a `harness-v4-evolution` desde Oficina Virtual.
- 2026-12-08: Proyecto activo cambiado a `protocol-ux-effort-v43` desde Oficina Virtual.
- 2026-12-08: Proyecto activo cambiado a `studio-design-effort-v42` desde Oficina Virtual.
- 2026-12-08: Proyecto activo cambiado a `studio-polish-clean-v44` desde Oficina Virtual.
- 2026-12-08: Proyecto activo cambiado a `enterprise-v5-pack` desde Oficina Virtual.
- 2026-12-08: Proyecto activo cambiado a `enterprise-v5-pack` desde Oficina Virtual.
- 2026-12-08: Proyecto activo cambiado a `enterprise-v5-pack` desde Oficina Virtual.
- 2026-12-08: Proyecto activo cambiado a `harness-v4-evolution` desde Oficina Virtual.
- 2026-12-08: Proyecto activo cambiado a `office-live-v41` desde Oficina Virtual.
- 2026-12-08: Proyecto activo cambiado a `harness-v4-evolution` desde Oficina Virtual.
- 2026-12-08: Proyecto activo cambiado a `studio-polish-clean-v44` desde Oficina Virtual.
- 2026-12-08: Proyecto activo cambiado a `enterprise-v5-pack` desde Oficina Virtual.
- 2026-12-08: Proyecto activo cambiado a `harness-v4-evolution` desde Oficina Virtual.
- 2026-12-08: Proyecto activo cambiado a `enterprise-v5-pack` desde Oficina Virtual.
- 2026-12-08: Proyecto activo cambiado a `harness-v4-evolution` desde Oficina Virtual.
- 2026-12-08: Proyecto activo cambiado a `enterprise-v5-pack` desde Oficina Virtual.
- 2026-12-20: Proyecto activo cambiado a `harness-v4-evolution` desde Oficina Virtual.
- 2026-12-20: Proyecto activo cambiado a `office-live-v41` desde Oficina Virtual.
- 2026-12-20: Proyecto activo cambiado a `protocol-ux-effort-v43` desde Oficina Virtual.
- 2026-12-20: Proyecto activo cambiado a `studio-design-effort-v42` desde Oficina Virtual.
- 2026-12-20: Proyecto activo cambiado a `studio-polish-clean-v44` desde Oficina Virtual.
- 2026-12-20: Proyecto `enterprise-v5-pack` reanudado via `harness_cli.py start --resume`.
- 2026-12-20: Proyecto activo cambiado a `protocol-ux-effort-v43` desde Oficina Virtual.
- 2026-12-20: Proyecto activo cambiado a `harness-v4-evolution` desde Oficina Virtual.
- 2026-12-20: Proyecto activo cambiado a `studio-design-effort-v42` desde Oficina Virtual.
- 2026-12-20: Proyecto activo cambiado a `studio-polish-clean-v44` desde Oficina Virtual.
- 2026-12-20: Proyecto activo cambiado a `enterprise-v5-pack` desde Oficina Virtual.
- 2026-12-21 · v8.1.0-closure · Cierre v8.1.0 verificado: fix `.gitattributes` (`* text=auto eol=lf` para CI `windows-latest`, `crlf=0`), `exec-test` endurecido con Win32 Job Object (`KILL_ON_JOB_CLOSE`) + `os.killpg` para cierre limpio de pipes y árbol de procesos + Test #26 (`pipe` + `tree` + `eol=lf`). Suite real: `283/283` passed (`exit=0`, `2m16s`). Limitaciones conocidas: `it-engine impact` es estático y no exhaustivo (`is_exhaustive=False`); Data Lab reporta límites explícitos cuando supera `MAX_EXACT_DISTINCT=10_000` o `MAX_EXACT_DUPLICATE_HASHES=100_000`.
- 2026-12-21 · v8.1.1-release · Maintenance Release `v8.1.1` cortada desde `3a518d1` preservando intacto el tag `v8.1.0` (`d44f9ff`).
- 2026-12-21 · v8.2.0-ultra-eco-v4 · Implementado Ultra-Eco v4 (`harness/benchmarks/baseline-v8.1.1.json` inmutable desde `b29e191`): guardrail `force_ask` en `read_file` (>400L/>45KB/lockfiles/CSV/logs/min), `it-engine slice`, pruning reversible (`eco --prune|--restore`), MCP compacto por defecto (`20 -> 4` dispatchers, `5,968 B -> 2,339 B`, `-60.8%`, `20` handlers internos preservados + `IT_ENGINE_LAB_MCP_COMPACT=0`), `impact --context-pack`, colapso de stacktraces / `git diff` >12KB, higiene Prompt Cache (`SessionStart`->`PreInvocation`) y `token-audit` completo + `eco --compare`. Suite real: `284/284` (`exit=0`, `2m16s`). Sin push ni tag aún.
- 2026-12-22 · v8.2.0-release-prep · Completada modularización E1–E5 (0 ciclos AST, fachadas compatibles en hooks, builder, office MCP/HTTP, intel y eco; 37 módulos runtime registrados en `harness_meta.py` e `inventory.txt`) y correcciones controladas de preparación de release `v8.2.0`: unificados docstrings `harness_eco.py`/`harness_intel.py` a `v8.2.0`, excluido `.session-state-seed.json` (`.gitignore`, `ensure_gitignore_lines`, `_EPHEMERAL_STATE_FILES`), decodificación UTF-8 en `_git_lines()` para `HANDOFF.md`, y exclusión de `__pycache__`/`*.pyc`/`*.pyo` en `.github/workflows/release.yml`. Sin commit, tag ni push.
- 2026-12-23 · v8.2.0-fase4-multiplatform · Publicado `v8.2.0` (`1602b01` + tag) y ejecutada Fase 4: detección multi-distro/libc/init/desktop/headless (`runtime_detector.py`, `it-engine platform`, `--preflight`), guarda headless para navegador (`office_http_server.py`, `harness_cli.py`), shim POSIX endurecido (`XDG_BIN_HOME`, `exit 127`) + `--uninstall-cli`, matriz CI multi-OS (`ubuntu`, `windows`, `macos`) y 5 familias Linux (`debian`, `fedora`, `arch`, `opensuse`, `alpine` `musl`), Test #29 y `docs/COMPATIBILIDAD-MULTIPLATAFORMA.md`. Sin commit, tag ni push de Fase 4.
- 2026-12-23 · v8.2.0-fase4b-universal-ai · Añadido registro de 5 capas desacopladas (`scripts/harness_adapters.py`: 11 proveedores zero-secret + `.harness-adapters.json`, 6 agentes, 5 IDEs incl. bridge Windsurf, OS, 5 protocolos), `it-engine adapters`, `RUNTIME_SCRIPT_FILES=38`, `inventory.txt=152`, Test #30 y `docs/ARQUITECTURA-UNIVERSAL-IA.md`. Sin commit, tag ni push.
- 2026-12-23 · v8.2.0-fase4c-integration · Añadido cliente HTTP multi-protocolo stdlib (`scripts/harness_provider_client.py`: `openai_chat`, `anthropic_messages`, `google_genai`, `ollama_api`, `azure_ai`, fallback, retry, límites, redacción de secretos y `probe_local_providers`; `aws_bedrock` reporta `unsupported_protocol`), `RUNTIME_SCRIPT_FILES=39`, `inventory.txt=153`, cerrados pendientes de Fase 3 (`upgrade --apply` actualiza `.gitignore` y `--into` soporta layout plugin ZIP), y Test #31. Sin commit, tag ni push.
- 2026-12-23 · v8.2.0-fase5-orchestration · Implementado runtime multi-agente (`scripts/harness_orchestrator.py`: DAG con olas paralelas, perfiles `orchestrator`/`research`/`coding`/`testing`/`security`, `MessageBus` con redacción, memoria aislada, allowlist/path-jail, aprobaciones SHA-256 Art. III y ledger `orchestration.jsonl` en `.gitignore`), CLI `it-engine orchestrate`, `RUNTIME_SCRIPT_FILES=40`, `inventory.txt=154`, Test #32 y `docs/ORQUESTACION-MULTIAGENTE.md`. Sin commit, tag ni push.
- 2026-12-23 · v8.2.0-fase6-external-agents · Implementado runtime de agentes externos (`scripts/harness_agent_runtime.py`: adaptadores oficiales `codex_cli`, `claude_code`, `gemini_cli`, `antigravity_cli`, `cursor_agent`, `vscode_cli`, `windsurf_ide`, allowlist, `shell=False`, tree-kill, path-jail, `detect_prompt_injection`, router híbrido CLI vs HTTP), extendido `harness_orchestrator.py` (memoria privada por agente, conflictos `files_changed`, cancelación, `resume_session_id`, `inspect_session`), CLI `it-engine agents` + `orchestrate inspect`, `RUNTIME_SCRIPT_FILES=41`, `inventory.txt=155`, Test #33 y `docs/EXTERNAL-AGENT-RUNTIME.md`. Sin commit, tag ni push.
- 2026-12-23 · v8.2.0-fase7-universal-config · Implementado sistema universal agnóstico de proveedor (`scripts/harness_universal_config.py`: precedencia 4 niveles, bloqueo de secretos, catálogo unificado, diagnóstico 6 estados, router adaptativo 8 estrategias y `check_fallback_compatibility`; `scripts/harness_benchmarks.py`: benchmarks de equivalencia `measured`/`estimated`/`unavailable`), workflows adaptativos (`run_adaptive_workflow` en `harness_orchestrator.py` para modos `single`/`hybrid`/`multi`), CLI `config`/`orchestrate workflow`/`benchmark`, `RUNTIME_SCRIPT_FILES=43`, `inventory.txt=157`, Test #34 (6 escenarios) y 5 docs nuevas. Sin commit, tag ni push.

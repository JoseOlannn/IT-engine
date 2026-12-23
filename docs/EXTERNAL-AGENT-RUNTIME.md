# External Agent Runtime & Autonomous Multi-Agent Execution (Fase 6)

IT Engine Lab v8.2.0 conecta el orquestador interno (`harness_orchestrator.py`) con agentes de programación externos mediante [`scripts/harness_agent_runtime.py`](../scripts/harness_agent_runtime.py), 100% Python 3.11+ stdlib y sin ciclos AST.

## 1. Arquitectura Híbrida (CLI vs HTTP)

- **`external_cli`:** subprocesos reales (`shell=False`, `Popen` con terminación de árbol de procesos) sobre adaptadores CLI oficiales.
- **`http_provider`:** cliente HTTP multiprotocolo (`harness_provider_client.py`).
- **Router híbrido (`select_execution_route`):** selecciona por rol, capacidades, disponibilidad real, presencia de auth (sin leer secretos), tier y preferencia sin confundir ambas interfaces.

## 2. Adaptadores Externos Oficiales (`EXTERNAL_AGENT_SPECS`)

| ID | Agente | Modo | Contrato CLI oficial | Auth (solo presencia) |
|---|---|---|---|---|
| `codex_cli` | OpenAI Codex CLI | `headless_cli` | `codex exec --json --sandbox <read-only\|workspace-write> --ephemeral <prompt>` | `OPENAI_API_KEY`, `~/.codex/auth.json` |
| `claude_code` | Anthropic Claude Code | `headless_cli` | `claude -p <prompt> --output-format json --permission-mode dontAsk --max-turns <n>` | `ANTHROPIC_API_KEY`, `~/.claude/.credentials.json` |
| `gemini_cli` | Google Gemini CLI | `headless_cli` | `gemini -p <prompt> --output-format json` | `GEMINI_API_KEY`/`GOOGLE_API_KEY`, `~/.gemini/oauth_creds.json` |
| `antigravity_cli` | Antigravity CLI (`agy`) | `headless_cli` | `agy -p <prompt> --output-format json` *(sin `--dangerously-skip-permissions`)* | `~/.gemini/antigravity-cli/settings.json`, `GEMINI_API_KEY` |
| `cursor_agent` | Cursor Agent CLI | `headless_cli` | `cursor-agent -p <prompt> --output-format json` *(colisión `agent` verificada)* | `CURSOR_API_KEY`, `~/.cursor/` |
| `vscode_cli` | Visual Studio Code CLI | `gui_launcher` | `code chat --mode <ask\|edit\|agent> [--add-file <path>] <prompt>` | n/a *(no es worker stdout)* |
| `windsurf_ide` | Windsurf IDE | `ide_bridge_only` | Solo puente MCP/reglas (`.windsurf/mcp_config.json`) | n/a *(sin CLI headless nativo)* |

## 3. Colaboración, Memoria y Recuperación

- **Memoria privada por agente:** `harness/state/agent-memory/<agent>.jsonl` (aislada por `(project_id, agent)`, anti-secretos y anti-poisoning).
- **Memoria compartida:** `harness/state/memory.jsonl` (`harness_memory.py`).
- **Contexto por tarea y *peer review*:** `MessageBus` + `review_of` envuelto en `[UNTRUSTED_EXTERNAL_DATA source=...]` cuando proviene de agentes externos.
- **Detección de conflictos:** compara `files_changed` entre tareas y reporta colisiones en `conflicts` y en el bus.
- **Cancelación y recuperación (`resume_session_id`):** `cancel_event` mata el árbol de procesos y marca pendientes como `cancelled`; reanudar reconstruye tareas completadas desde `orchestration.jsonl` evitando ejecuciones duplicadas.

## 4. Seguridad

- Allowlist de ejecutables (`ALLOWED_AGENT_BINARIES`), `shell=False` estricto (en Windows usa `cmd.exe /d /c <shim>` sin shell injection).
- Path-jail estricto en `cwd` y `context_files` (bloquea `..` y `.env`/llaves/auth).
- Límites de prompt (`120 KB`) y salida (`256 KB`), timeouts y `taskkill /F /T` / `os.killpg`.
- Detección de *prompt injection* (`detect_prompt_injection`) y redacción de secretos (`secrets_exposed: False`).
- Guardrail Art. III: `requires_approval=True` ligada a SHA-256 antes de ejecutar pasos sensibles.

## 5. Uso por CLI

```powershell
# Detectar agentes instalados, versión y estado auth (sin exponer secretos)
python scripts/harness_cli.py agents detect --json

# Seleccionar ruta híbrida (external_cli vs http_provider)
python scripts/harness_cli.py agents route --role coding --prefer-backend auto --json

# Orquestar con workers externos y fallback HTTP opcional
python scripts/harness_cli.py orchestrate run "Implementar validación" --backend auto --task-retries 1 --json

# Diagnosticar una sesión (tiempos, exit codes, archivos, conflictos, injection warnings, coste)
python scripts/harness_cli.py orchestrate inspect ORCH-YYYYMMDD-XXXXXX --json
```

## 6. Matriz de Compatibilidad Multiplataforma

| Plataforma | Subprocesos / Shells | Terminación de árbol | Estado en este host |
|---|---|---|---|
| Windows 10/11 | `shell=False` + shims `.cmd`/`.bat` vía `cmd.exe /d /c` | `taskkill /F /T /PID` | Verificado (`code 1.144.0` real + shims `Popen` reales) |
| Linux (Debian/Ubuntu, Fedora/RHEL, Arch, openSUSE, Alpine `musl`) | `shell=False`, `start_new_session=True` | `os.killpg(..., SIGKILL)` | Diseñado; ejecución CI pendiente de push |
| macOS (Intel/ARM64) | `shell=False`, `start_new_session=True` | `os.killpg(..., SIGKILL)` | Diseñado; ejecución CI pendiente de push |

## 7. Pruebas Reales vs Controladas y Limitaciones Honestas

- **Verificado realmente en el host:** detección real de `vscode_cli` (`code` `1.144.0`, `execution_mode=gui_launcher`) y ausencia limpia de `codex`/`claude`/`gemini`/`agy`/`cursor`/`windsurf`.
- **Verificado con subprocesos OS reales en entorno controlado (Test #33):** `codex_cli`, `claude_code`, `gemini_cli`, `antigravity_cli`, `cursor_agent`, `vscode_cli` (`gui_launcher_only`), `windsurf_ide` (`unsupported_headless`), timeout con terminación de proceso, cancelación, retry transitorio, exit 42 no reintentable, `files_changed` real, conflictos concurrentes, redacción de secretos, *prompt injection*, memoria privada aislada, recuperación `resume_session_id` sin duplicados y CLI `agents detect|route` + `orchestrate inspect`.
- **Limitaciones honestas:** en este host no están instalados `codex`, `claude`, `gemini`, `agy`, `cursor-agent` ni `windsurf`, ni hay credenciales cloud de pago configuradas; por tanto la ejecución en vivo contra esos SaaS externos **no** está verificada end-to-end todavía.

# Orquestación Multi-Agente — IT Engine Lab v8.2.0 (Fase 5)

Este documento describe el runtime de ejecución y coordinación multi-agente implementado en [`scripts/harness_orchestrator.py`](../scripts/harness_orchestrator.py), sin dependencias externas (100% Python 3.11+ stdlib) y sin ciclos AST.

## 1. Arquitectura y Flujo de Ejecución

```mermaid
flowchart LR
    U[Objetivo] --> O[Orchestrator Agent · T2]
    O --> R[T1_RESEARCH · T1_fast]
    R --> C[T2_CODING · T1]
    C --> T[T3_TESTING · T1]
    C --> S[T4_SECURITY · T2]
    T --> Y[T5_SYNTHESIS · Orchestrator]
    S --> Y
```

- **Ola 1:** `T1_RESEARCH` descubre estructura, lenguajes y riesgos (solo lectura).
- **Ola 2:** `T2_CODING` recibe el *handoff* de investigación y propone cambios mínimos.
- **Ola 3 (paralela):** `T3_TESTING` y `T4_SECURITY` se ejecutan concurrentemente mediante `ThreadPoolExecutor` (`max_workers` acotado `1..4`).
- **Ola 4:** `T5_SYNTHESIS` integra hallazgos y genera el resultado auditable.

## 2. Perfiles de Agentes Especializados (`AGENT_PROFILES`)

| Agente | Tier por defecto | Cadena de proveedores | Herramientas permitidas |
|---|---|---|---|
| `orchestrator` | `T2` | `anthropic → google → openai → ollama` | `analyze_repo`, `secret_scan` |
| `research` | `T1_fast` | `google → anthropic → ollama` | `analyze_repo`, `read_slice`, `impact_check` |
| `coding` | `T1` | `openai → anthropic → google → ollama` | `read_slice`, `impact_check`, `write_artifact` *(gated)* |
| `testing` | `T1` | `openai → google → ollama` | `read_slice`, `impact_check` |
| `security` | `T2` | `anthropic → google → openai → ollama` | `read_slice`, `secret_scan`, `impact_check` |

## 3. Componentes Principales

1. **Validación DAG (`validate_task_dag`):** IDs únicos, agentes/tiers válidos, detección de dependencias faltantes y ciclos mediante DFS de 3 colores.
2. **Bus de Mensajes Tipado (`MessageBus`):** Mensajes thread-safe (`delegation`, `handoff`, `artifact`, `finding`, `blocker`, `approval_request`) con redacción automática de secretos (`sanitize_error_text` + `has_leaked_secret`).
3. **Memoria Compartida Aislada (`harness_memory.py`):** Lectura contextual por `project_id` al iniciar sesión y escritura opcional (`--persist-memory`) heredando bloqueo anti-secretos y anti-poisoning.
4. **Permisos y *Path Jail* (`execute_agent_tool`):**
   - Intersección estricta entre allowlist del perfil y `tools_allowed` de la tarea.
   - Bloqueo de traversal (`..`), escapes fuera del workspace y archivos sensibles (`.env`, llaves privadas, `credentials.json`).
   - `write_artifact` denegado salvo `allow_writes=True` (y sin secretos).
5. **Compuerta Humana (Art. III):** Tareas con `requires_approval=True` quedan en `awaiting_approval` (creando solicitud en `approvals.jsonl` ligada a SHA-256 de acción+argumentos) y bloquean dependientes como `blocked_by_dependency`.
6. **Recuperación y Fallback:** Cada tarea usa `invoke_with_fallback()` (`harness_provider_client.py`). Un fallo upstream bloquea limpiamente tareas dependientes sin propagar datos corruptos.
7. **Trazabilidad (`harness/state/orchestration.jsonl`):** Registro *append-only* UTF-8/LF ignorado por Git (`.gitignore`, `ensure_gitignore_lines`, `_EPHEMERAL_STATE_FILES`, `upgrade_target_repo`).

## 4. Uso por CLI (`it-engine orchestrate`)

```powershell
# Ver plan DAG (0 llamadas HTTP)
python scripts/harness_cli.py orchestrate plan "Diseñar endpoint de facturación" --json

# Ejecutar en modo offline determinista (dry-run)
python scripts/harness_cli.py orchestrate run "Diseñar endpoint de facturación" --dry-run --json

# Ejecutar con proveedores configurados por variables de entorno y memoria persistente
python scripts/harness_cli.py orchestrate run "Auditar módulo auth" --providers anthropic,openai,ollama --persist-memory

# Inspeccionar sesiones y traza completa
python scripts/harness_cli.py orchestrate list
python scripts/harness_cli.py orchestrate show ORCH-YYYYMMDD-XXXXXX --json
```

## 5. Cobertura Verificada y Limitaciones Honestas

- **Verificado en Test #32 (`scripts/test_v6_features.py`):**
  - Validación DAG (plan por defecto, ciclos, dependencias faltantes, agente inválido).
  - Orquestación HTTP real contra servidor *loopback* con 4 protocolos en una misma sesión (`google_genai`, `openai_chat`, `ollama_api`, `anthropic_messages`), ola paralela verificada por traslape temporal, fallback `429`, *handoffs* entre agentes y lectura/escritura en `memory.jsonl`.
  - Bloqueo de herramientas no autorizadas (`permission_denied`), *path traversal* (`path_denied`), bloqueo de secretos en `write_artifact`, y ciclo completo Art. III (`awaiting_approval` → aprobación SHA-256 → ejecución).
  - Propagación de fallos `401` (`blocked_by_dependency`) y redacción de secretos en salida y `orchestration.jsonl` (`LF`).
  - Subcomandos CLI `plan`, `run --dry-run`, `list`, `show`.
- **Limitaciones actuales (no afirmadas como resueltas):**
  - No se ejecutaron llamadas contra APIs cloud de pago en vivo (sin credenciales en el host); la verificación HTTP real es *loopback* multiprotocolo.
  - La delegación a subprocesos CLI externos (Codex/Claude Code/Gemini CLI) y `aws_bedrock` (SigV4) no se ejecutan directamente desde el cliente HTTP stdlib.
  - El paralelismo usa hilos (`ThreadPoolExecutor`) acotados a `1..4` para cargas I/O-bound (HTTP y herramientas locales); no usa ejecución distribuida entre máquinas.

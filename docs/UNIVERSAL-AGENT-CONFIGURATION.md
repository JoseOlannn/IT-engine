# Universal Agent Configuration — IT Engine Lab v8.2.0

IT Engine Lab se adapta al ecosistema de IA disponible del usuario sin exigir un proveedor, suscripción ni cantidad fija de agentes.

## 1. Tres Modos Principales

| Modo | Cuándo usarlo | Comportamiento |
|---|---|---|
| `single` | Una sola IA (solo Gemini, OpenAI, Claude, Codex, Ollama, LM Studio, etc.) | Ejecuta `analyze → plan → execute → verify → report` con ese único recurso y las herramientas locales, sin agentes ficticios. |
| `hybrid` | Combinación cloud + local o HTTP + CLI | Asigna proveedor principal, fallbacks compatibles y especialistas según capacidades y política de privacidad. |
| `multi` | Múltiples agentes independientes | Delegación, paralelismo, memoria privada por agente, revisión cruzada y consolidación de resultados. |
| `auto` *(defecto)* | Selección automática | Diagnostica recursos disponibles y selecciona `single`, `hybrid`, `multi` o `unconfigured`. |

## 2. Separación de Conceptos

El catálogo unificado ([`scripts/harness_universal_config.py`](../scripts/harness_universal_config.py)) separa estrictamente:
- **`provider_http`:** APIs de modelos HTTP (11 proveedores integrados + `.harness-adapters.json`).
- **`agent_cli`:** ejecutables CLI de agentes externos (7 adaptadores oficiales).
- **`ide_bridge`:** puentes MCP y reglas para IDEs (Antigravity, VS Code, Cursor, Windsurf, Terminal/Headless).

Cada integración declara `id`, `integration_type`, `version`, `capabilities`, `auth_methods`, `protocols`, `tools_available`, `streaming_supported`, `parallel_supported`, `known_limits`, `availability_status` (6 estados) y `verification_status`.

## 3. Diagnóstico de 6 Estados

`available` · `installed_unconfigured` · `configured_unauthenticated` · `unavailable` · `incompatible` · `unverified`

```powershell
python scripts/harness_cli.py config diagnose --probe-local --json
```

La ausencia de un proveedor o CLI nunca bloquea el uso de los demás ni expone secretos (`secrets_exposed: false`).

## 4. Control desde Oficina Virtual (v8.3.0)

El panel **Overview** de la Oficina Virtual integra la tarjeta **Universal AI & Orquestacion** (respaldada por `/api/universal/diagnose`, `/api/universal/config`, `/api/universal/workflow` y sus equivalentes MCP compactos dentro de los 4 dispatchers existentes) para cambiar entre `auto`, `single`, `hybrid`, `multi`, consultar proveedores/CLIs listos y lanzar workflows `dry-run` sin editar JSON manualmente.

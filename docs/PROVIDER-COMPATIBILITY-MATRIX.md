# Provider Compatibility Matrix — IT Engine Lab v8.2.0

Clasificación honesta por tipo de integración y nivel real de verificación en el entorno actual.

## 1. Proveedores HTTP (`provider_http`)

| ID | Tipo | Protocolo | Streaming / Paralelo | Nivel de verificación |
|---|---|---|---|---|
| `openai` | Cloud | `openai_chat` | Sí / Sí | Verificado en *loopback* HTTP; sin clave real en host |
| `anthropic` | Cloud | `anthropic_messages` | Sí / Sí | Verificado en *loopback* HTTP; sin clave real en host |
| `google` | Cloud | `google_genai` (`x-goog-api-key`) | Sí / Sí | Verificado en *loopback* HTTP; sin clave real en host |
| `mistral` | Cloud | `openai_chat` | Sí / Sí | Contrato declarativo + fallback *loopback* |
| `openrouter` | Gateway | `openai_chat` | Sí / Sí | Contrato declarativo |
| `huggingface` | Gateway | `openai_chat` | Sí / Sí | Contrato declarativo |
| `azure_ai` | Cloud Enterprise | `openai_chat` (`api-key`) | Sí / Sí | Verificado en *loopback* HTTP |
| `aws_bedrock` | Cloud Enterprise | `aws_converse` (SigV4 stdlib) | No / Sí | Verificado en *loopback* HTTP (`AWS4-HMAC-SHA256`); sin clave real en host |
| `ollama` | Local | `ollama_api` | Sí / Secuencial | Verificado en *loopback* HTTP; daemon no activo en host |
| `lm_studio` | Local | `openai_chat` | Sí / Secuencial | Probe *loopback* verificado; daemon no activo en host |
| `openai_compatible` | Gateway | `openai_chat` | Sí / Sí | Contrato configurable |

## 2. Agentes CLI Externos (`agent_cli`)

| ID | Ejecutable | Modo | Estado real en host |
|---|---|---|---|
| `codex_cli` | `codex` | `headless_cli` (`jsonl_events`) | No instalado; validado con shim OS `Popen` |
| `claude_code` | `claude` | `headless_cli` (`json_object`) | No instalado; validado con shim OS `Popen` |
| `gemini_cli` | `gemini` | `headless_cli` (`json_object`) | No instalado; validado con shim OS `Popen` |
| `antigravity_cli` | `agy` | `headless_cli` (`json_object`) | No instalado; validado con shim OS `Popen` |
| `cursor_agent` | `cursor-agent` / `agent` | `headless_cli` (`json_object`) | No instalado; validado con shim OS `Popen` |
| `vscode_cli` | `code` | `gui_launcher` | **Instalado real (`1.144.0`)** — no worker stdout |
| `windsurf_ide` | `windsurf` | `ide_bridge_only` | No instalado; solo puente MCP/reglas |

## 3. Sistemas Operativos y Arquitecturas

| Plataforma | Estado en Fase 7 |
|---|---|
| Windows 10/11 (`x86_64`) | **Verificado localmente** (Python `3.14.6`, shims `.cmd`, LF) |
| Linux (Debian/Ubuntu, Fedora, Arch, openSUSE, Alpine `musl`) | Diseñado + CI matrix `.github/workflows/ci.yml` pendiente de push |
| macOS (Intel / Apple Silicon `ARM64`) | Diseñado + CI matrix pendiente de push |

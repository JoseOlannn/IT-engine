# Arquitectura Universal de IA — 5 Capas de Adaptadores (`v8.2.0`)

Para evitar un acoplamiento `N×M` entre proveedores de modelos, agentes, IDEs y sistemas operativos, IT Engine Lab separa el ecosistema en **5 capas independientes** implementadas en Python 3.11+ stdlib ([`scripts/harness_adapters.py`](../scripts/harness_adapters.py) y [`scripts/runtime_detector.py`](../scripts/runtime_detector.py)).

---

## 1. Las 5 Capas Desacopladas

1. **Proveedores de modelos (`PROVIDER_ADAPTERS` — 11 integrados + extensibles)**
2. **Agentes y CLIs (`AGENT_ADAPTERS` — 6)**
3. **IDEs y editores (`IDE_ADAPTERS` — 5, incluyendo Windsurf)**
4. **Sistemas operativos y plataformas** ([`COMPATIBILIDAD-MULTIPLATAFORMA.md`](COMPATIBILIDAD-MULTIPLATAFORMA.md))
5. **Protocolos e interfaces (`PROTOCOL_ADAPTERS` — 5)**

```text
Agentes / IDEs (Antigravity · VS Code · Cursor · Windsurf · CLI)
          │
Protocolos (MCP stdio · HTTP loopback CSRF · CLI JSON · Hooks)
          │
  Núcleo IT Engine Lab (SSOT, Guardrails, Gates, Memoria, Eco)
          │
Proveedores de Modelos (Cloud · Enterprise · Gateways · Locales)
          │
OS / Plataforma (Windows · macOS · Linux 5 familias / headless)
```

---

## 2. Catálogo Declarativo y Estado Real de Verificación

### Proveedores de modelos (11)

| ID | Tipo | Protocolo | Variables de entorno (solo presencia) | Estado |
|---|---|---|---|---|
| `google` | cloud | `google_genai` | `GEMINI_API_KEY` / `GOOGLE_API_KEY` | Cliente real (`x-goog-api-key` header) verificado en mock HTTP loopback |
| `openai` | cloud | `openai_chat` | `OPENAI_API_KEY` | Cliente real (`Authorization: Bearer`) verificado en mock HTTP loopback |
| `anthropic` | cloud | `anthropic_messages` | `ANTHROPIC_API_KEY` | Cliente real (`x-api-key`) verificado en mock HTTP loopback |
| `mistral` | cloud | `openai_chat` | `MISTRAL_API_KEY` | Cliente real (`openai_chat`) + fallback probado en mock HTTP |
| `openrouter` | gateway | `openai_chat` | `OPENROUTER_API_KEY` | Cliente real (`openai_chat`) + timeout/fallback probado en mock HTTP |
| `huggingface` | gateway | `openai_chat` | `HF_TOKEN` / `HUGGINGFACE_HUB_TOKEN` | Contrato compatible `openai_chat` (sin llamada cloud real) |
| `aws_bedrock` | cloud_enterprise | `aws_converse` | (`AWS_REGION`\|`AWS_DEFAULT_REGION`) + (`AWS_PROFILE`\|`AWS_ACCESS_KEY_ID`) | Limitación explícita: devuelve `unsupported_protocol` (requiere firma SigV4 / AWS SDK) |
| `azure_ai` | cloud_enterprise | `openai_chat` | `AZURE_OPENAI_ENDPOINT` + `AZURE_OPENAI_API_KEY` | Cliente real (`api-key` header) verificado en mock HTTP loopback |
| `ollama` | local | `ollama_api` | `OLLAMA_HOST` o binario `ollama` | Cliente real (`stream: false`) y probe `/api/tags` verificados en loopback |
| `lm_studio` | local | `openai_chat` | `LM_STUDIO_BASE_URL` o `~/.lmstudio` | Probe `/v1/models` verificado en loopback (compatible `openai_chat` sin clave) |
| `openai_compatible` | gateway | `openai_chat` | `OPENAI_BASE_URL` | Cliente real genérico compatible `openai_chat` |

> **Garantía de secretos (Art. IV):** `detect_provider_adapters()` inspecciona únicamente la **presencia** (`bool`) de las variables de entorno; `harness_provider_client.py` nunca pasa claves por URL query, exige `https://` fuera de loopback y redacta secretos en mensajes de error (`[REDACTED]`, `secrets_exposed: false`).
> **Transparencia:** Ninguna prueba automatizada llama a APIs cloud de pago; los protocolos HTTP se verifican extremo a extremo contra servidores loopback locales en el **Bloque #31**.

### Agentes/CLIs (6) · IDEs (5) · Protocolos (5)
- **Agentes:** `antigravity`, `gemini_cli`, `claude_code`, `codex_cli`, `generic_cli` (`it-engine`), `external_mcp_agent`.
- **IDEs:** `antigravity` (`.agents/`), `vscode` (`.vscode/` + `.github/`), `cursor` (`.cursor/`), **`windsurf`** (`.windsurf/mcp_config.json` + `.windsurf/rules/it-engine-core.md`), `terminal_headless`.
- **Protocolos:** `mcp_stdio` (4 dispatchers / 20 ops legacy), `http_control_center` (loopback `127.0.0.1`, CSRF-hardened), `cli_stdlib`, `lifecycle_hooks`, `openai_compatible_http` (`harness_provider_client.py`).

### Invocación y Probe Local (CLI)
```sh
# Probe read-only loopback (Ollama / LM Studio)
python scripts/harness_cli.py adapters --probe-local --json

# Invocación con fallback automático (solo cuando el usuario lo pide)
python scripts/harness_cli.py adapters --invoke "Hola" --providers openai,anthropic,ollama --tier T1 --json
```

---

## 3. Uso y Extensibilidad (`.harness-adapters.json`)

```sh
# Inspeccionar las 5 capas
python scripts/harness_cli.py adapters
python scripts/harness_cli.py adapters --json

# Resolver un modelo por proveedor y tier (T0..T3)
python scripts/harness_cli.py adapters --provider anthropic --tier T2 --json
```

Para registrar un proveedor, agente o IDE propio sin tocar el núcleo, crea `.harness-adapters.json` en la raíz del proyecto (o `harness/.harness-adapters.json`) declarando **únicamente nombres** de variables de entorno (nunca secretos ni `KEY=valor`):

```json
{
  "providers": [
    {
      "id": "my_vllm",
      "label": "My Local vLLM",
      "protocol": "openai_chat",
      "base_url": "http://127.0.0.1:8000/v1",
      "env_vars": ["MY_VLLM_API_KEY"],
      "models": { "T0": "small", "T1": "coder", "T2": "reasoner" }
    }
  ]
}
```

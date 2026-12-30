#!/usr/bin/env python3
"""IT Engine Lab — Universal AI Ecosystem Adapter Registry (5 Decoupled Layers).

Pure Python 3 stdlib, zero external dependencies, zero secret exposure (Art. IV).
Depends only on leaf `runtime_detector.detect_platform_profile` so adding a new
model provider, agent CLI, IDE, OS family, or protocol never requires coupling
all layers together.

Layers:
  1. Model Providers  (`PROVIDER_ADAPTERS`, 11 built-in + `.harness-adapters.json`)
  2. Agents & CLIs    (`AGENT_ADAPTERS`, 6 built-in)
  3. IDEs & Editors   (`IDE_ADAPTERS`, 5 built-in incl. Windsurf)
  4. OS & Platform    (`runtime_detector.detect_platform_profile`)
  5. Protocols        (`PROTOCOL_ADAPTERS`, 5 built-in)
"""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path
from typing import Any

try:
    from runtime_detector import detect_platform_profile
except ImportError:
    from .runtime_detector import detect_platform_profile


CUSTOM_ADAPTERS_FILENAME = ".harness-adapters.json"
VALID_TIERS: tuple[str, ...] = ("T0", "T1_fast", "T1", "T2", "T3")

PROVIDER_ADAPTERS: tuple[dict[str, Any], ...] = (
    {
        "id": "openai",
        "label": "OpenAI",
        "kind": "cloud",
        "protocol": "openai_chat",
        "default_base_url": "https://api.openai.com/v1",
        "env_vars": ["OPENAI_API_KEY"],
        "models": {
            "T0": "gpt-5-mini",
            "T1_fast": "gpt-5-codex-mini",
            "T1": "gpt-5-codex",
            "T2": "gpt-5",
            "T3": "gpt-5",
        },
        "verification": "declarative_contract",
    },
    {
        "id": "anthropic",
        "label": "Anthropic",
        "kind": "cloud",
        "protocol": "anthropic_messages",
        "default_base_url": "https://api.anthropic.com/v1",
        "env_vars": ["ANTHROPIC_API_KEY"],
        "models": {
            "T0": "claude-haiku",
            "T1_fast": "claude-sonnet",
            "T1": "claude-sonnet",
            "T2": "claude-opus",
            "T3": "claude-opus",
        },
        "verification": "declarative_contract",
    },
    {
        "id": "google",
        "label": "Google (Gemini / Antigravity)",
        "kind": "cloud",
        "protocol": "google_genai",
        "default_base_url": "https://generativelanguage.googleapis.com/v1beta",
        "env_vars": ["GEMINI_API_KEY", "GOOGLE_API_KEY"],
        "models": {
            "T0": "gemini-2.5-flash-lite",
            "T1_fast": "gemini-2.5-flash",
            "T1": "gemini-2.5-flash",
            "T2": "gemini-2.5-pro",
            "T3": "gemini-2.5-pro",
        },
        "verification": "active_runtime_contract",
    },
    {
        "id": "mistral",
        "label": "Mistral AI",
        "kind": "cloud",
        "protocol": "openai_chat",
        "default_base_url": "https://api.mistral.ai/v1",
        "env_vars": ["MISTRAL_API_KEY"],
        "models": {
            "T0": "mistral-small-latest",
            "T1_fast": "mistral-small-latest",
            "T1": "codestral-latest",
            "T2": "mistral-large-latest",
            "T3": "mistral-large-latest",
        },
        "verification": "declarative_contract",
    },
    {
        "id": "openrouter",
        "label": "OpenRouter",
        "kind": "gateway",
        "protocol": "openai_chat",
        "default_base_url": "https://openrouter.ai/api/v1",
        "env_vars": ["OPENROUTER_API_KEY"],
        "models": {
            "T0": "google/gemini-2.5-flash-lite",
            "T1_fast": "google/gemini-2.5-flash",
            "T1": "anthropic/claude-sonnet",
            "T2": "anthropic/claude-opus",
            "T3": "anthropic/claude-opus",
        },
        "verification": "declarative_contract",
    },
    {
        "id": "huggingface",
        "label": "Hugging Face Router",
        "kind": "gateway",
        "protocol": "openai_chat",
        "default_base_url": "https://router.huggingface.co/v1",
        "env_vars": ["HF_TOKEN", "HUGGINGFACE_HUB_TOKEN"],
        "models": {
            "T0": "meta-llama/Llama-3.1-8B-Instruct",
            "T1_fast": "Qwen/Qwen2.5-Coder-7B-Instruct",
            "T1": "Qwen/Qwen2.5-Coder-32B-Instruct",
            "T2": "meta-llama/Llama-3.3-70B-Instruct",
            "T3": "meta-llama/Llama-3.3-70B-Instruct",
        },
        "verification": "declarative_contract",
    },
    {
        "id": "aws_bedrock",
        "label": "AWS Bedrock",
        "kind": "cloud_enterprise",
        "protocol": "aws_converse",
        "default_base_url": "https://bedrock-runtime.<region>.amazonaws.com",
        "env_vars": ["AWS_REGION", "AWS_DEFAULT_REGION", "AWS_PROFILE", "AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY"],
        "require_all_groups": [["AWS_REGION", "AWS_DEFAULT_REGION"], ["AWS_ACCESS_KEY_ID"], ["AWS_SECRET_ACCESS_KEY"]],
        "models": {
            "T0": "anthropic.claude-haiku",
            "T1_fast": "anthropic.claude-sonnet",
            "T1": "anthropic.claude-sonnet",
            "T2": "anthropic.claude-opus",
            "T3": "anthropic.claude-opus",
        },
        "verification": "active_runtime_contract",
    },
    {
        "id": "azure_ai",
        "label": "Azure AI / Azure OpenAI",
        "kind": "cloud_enterprise",
        "protocol": "openai_chat",
        "default_base_url": "https://<resource>.openai.azure.com/openai/v1",
        "env_vars": ["AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_API_KEY"],
        "require_all_groups": [["AZURE_OPENAI_ENDPOINT"], ["AZURE_OPENAI_API_KEY"]],
        "models": {
            "T0": "gpt-5-mini",
            "T1_fast": "gpt-5-codex-mini",
            "T1": "gpt-5-codex",
            "T2": "gpt-5",
            "T3": "gpt-5",
        },
        "verification": "declarative_contract",
    },
    {
        "id": "ollama",
        "label": "Ollama (Local)",
        "kind": "local",
        "protocol": "ollama_api",
        "default_base_url": "http://127.0.0.1:11434",
        "env_vars": ["OLLAMA_HOST"],
        "binary_hint": "ollama",
        "models": {
            "T0": "qwen2.5-coder:3b",
            "T1_fast": "qwen2.5-coder:7b",
            "T1": "qwen2.5-coder:14b",
            "T2": "qwen2.5-coder:32b",
            "T3": "qwen2.5-coder:32b",
        },
        "verification": "local_binary_detected",
    },
    {
        "id": "lm_studio",
        "label": "LM Studio (Local)",
        "kind": "local",
        "protocol": "openai_chat",
        "default_base_url": "http://127.0.0.1:1234/v1",
        "env_vars": ["LM_STUDIO_BASE_URL"],
        "home_dir_hints": [".lmstudio", ".cache/lm-studio"],
        "models": {
            "T0": "local-small",
            "T1_fast": "local-coder-7b",
            "T1": "local-coder-14b",
            "T2": "local-coder-32b",
            "T3": "local-coder-32b",
        },
        "verification": "local_path_or_env_detected",
    },
    {
        "id": "openai_compatible",
        "label": "OpenAI-Compatible Gateway",
        "kind": "gateway",
        "protocol": "openai_chat",
        "default_base_url": "",
        "env_vars": ["OPENAI_BASE_URL"],
        "models": {
            "T0": "custom-fast",
            "T1_fast": "custom-fast",
            "T1": "custom-code",
            "T2": "custom-reasoning",
            "T3": "custom-reasoning",
        },
        "verification": "declarative_contract",
    },
)

AGENT_ADAPTERS: tuple[dict[str, Any], ...] = (
    {"id": "antigravity", "label": "Antigravity (agy)", "binary": "agy", "interface": "plugin+hooks+mcp", "bridge": ".agents/"},
    {"id": "gemini_cli", "label": "Gemini CLI", "binary": "gemini", "interface": "rules+hooks+mcp", "bridge": "GEMINI.md + .gemini/settings.json"},
    {"id": "claude_code", "label": "Claude Code", "binary": "claude", "interface": "cli+mcp", "bridge": "AGENTS.md + MCP stdio"},
    {"id": "codex_cli", "label": "Codex CLI", "binary": "codex", "interface": "cli+mcp", "bridge": "AGENTS.md + MCP stdio"},
    {"id": "generic_cli", "label": "IT Engine Universal CLI", "binary": "it-engine", "interface": "cli_stdlib", "bridge": "scripts/harness_cli.py"},
    {"id": "external_mcp_agent", "label": "External MCP Agent", "binary": "", "interface": "mcp_stdio", "bridge": "office_mcp_server.py"},
)

IDE_ADAPTERS: tuple[dict[str, Any], ...] = (
    {"id": "antigravity", "label": "Antigravity IDE", "paths": [".agents/", "AGENTS.md"], "capabilities": ["hooks", "skills", "subagents", "mcp_app"]},
    {"id": "vscode", "label": "VS Code + Copilot", "paths": [".vscode/mcp.json", ".vscode/tasks.json", ".github/copilot-instructions.md"], "capabilities": ["tasks", "mcp_stdio", "instructions"]},
    {"id": "cursor", "label": "Cursor", "paths": [".cursor/mcp.json", ".cursor/rules/it-engine-core.mdc"], "capabilities": ["rules", "mcp_stdio"]},
    {"id": "windsurf", "label": "Windsurf", "paths": [".windsurf/mcp_config.json", ".windsurf/rules/it-engine-core.md"], "capabilities": ["rules", "mcp_stdio"]},
    {"id": "terminal_headless", "label": "Terminal / SSH / CI / Headless", "paths": ["scripts/harness_cli.py"], "capabilities": ["cli", "mcp_stdio", "http_loopback"]},
)

PROTOCOL_ADAPTERS: tuple[dict[str, Any], ...] = (
    {"id": "mcp_stdio", "label": "MCP JSON-RPC 2.0 (stdio)", "framing": ["line", "content-length"], "surface": "4 compact dispatchers / 20 legacy ops"},
    {"id": "http_control_center", "label": "HTTP Loopback Control Center", "framing": ["http/1.1 json"], "surface": "127.0.0.1 CSRF-hardened (Host/Origin/Content-Type/64KB)"},
    {"id": "cli_stdlib", "label": "Universal CLI (stdlib)", "framing": ["argv", "json"], "surface": "it-engine / scripts/harness_cli.py"},
    {"id": "lifecycle_hooks", "label": "Lifecycle Hooks", "framing": ["stdin/stdout json"], "surface": "SessionStart/PreInvocation/PreToolUse/PostToolUse/Stop"},
    {"id": "openai_compatible_http", "label": "OpenAI-Compatible Provider Contract", "framing": ["https json"], "surface": "declarative_contract (zero live calls)"},
)


def _sanitize_custom_provider(entry: dict[str, Any]) -> dict[str, Any] | None:
    pid = str(entry.get("id") or "").strip().lower()
    if not pid or not pid.replace("_", "").replace("-", "").isalnum():
        return None
    raw_models = entry.get("models") if isinstance(entry.get("models"), dict) else {}
    models = {t: str(raw_models.get(t) or "").strip()[:120] for t in VALID_TIERS if str(raw_models.get(t) or "").strip()}
    # Never allow secret values in config; store environment variable NAMES only.
    env_vars = [str(v).strip() for v in (entry.get("env_vars") or []) if isinstance(v, str) and v.strip() and "=" not in v]
    return {
        "id": pid,
        "label": str(entry.get("label") or pid).strip()[:80],
        "kind": str(entry.get("kind") or "custom").strip()[:32],
        "protocol": str(entry.get("protocol") or "openai_chat").strip()[:40],
        "default_base_url": str(entry.get("base_url") or entry.get("default_base_url") or "").strip()[:200],
        "env_vars": env_vars,
        "models": models,
        "custom": True,
        "verification": "custom_declarative",
    }


def load_custom_adapters(project_root: Path | None) -> dict[str, list[dict[str, Any]]]:
    """Load optional `.harness-adapters.json` (or `harness/.harness-adapters.json`)."""
    empty: dict[str, list[dict[str, Any]]] = {"providers": [], "agents": [], "ides": []}
    if project_root is None:
        return empty
    root = project_root.resolve()
    for cand in (root / CUSTOM_ADAPTERS_FILENAME, root / "harness" / CUSTOM_ADAPTERS_FILENAME):
        if not cand.is_file():
            continue
        try:
            data = json.loads(cand.read_text(encoding="utf-8", errors="replace"))
        except Exception:
            return empty
        if not isinstance(data, dict):
            return empty
        provs: list[dict[str, Any]] = []
        for raw in data.get("providers") or []:
            if isinstance(raw, dict):
                clean = _sanitize_custom_provider(raw)
                if clean is not None:
                    provs.append(clean)
        agents = [
            {"id": str(a["id"]).strip().lower(), "label": str(a.get("label") or a["id"]).strip()[:80], "custom": True}
            for a in (data.get("agents") or [])
            if isinstance(a, dict) and str(a.get("id") or "").strip()
        ]
        ides = [
            {"id": str(i["id"]).strip().lower(), "label": str(i.get("label") or i["id"]).strip()[:80], "custom": True}
            for i in (data.get("ides") or [])
            if isinstance(i, dict) and str(i.get("id") or "").strip()
        ]
        return {"providers": provs, "agents": agents, "ides": ides}
    return empty


def detect_provider_adapters(
    *,
    env: dict[str, str] | None = None,
    which_fn: Any = None,
    home_dir: Path | None = None,
    custom_providers: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Inspect provider configuration via env-var PRESENCE only (never reads/returns secret values)."""
    e = dict(os.environ if env is None else env)
    which = which_fn if which_fn is not None else shutil.which
    home = home_dir if home_dir is not None else Path.home()

    specs = [*PROVIDER_ADAPTERS, *(custom_providers or [])]
    results: list[dict[str, Any]] = []
    for sp in specs:
        env_names = list(sp.get("env_vars") or [])
        present_env_names = [name for name in env_names if bool(str(e.get(name) or "").strip())]

        req_groups = sp.get("require_all_groups") or []
        if req_groups:
            env_ready = all(any(bool(str(e.get(v) or "").strip()) for v in grp) for grp in req_groups)
        else:
            env_ready = bool(present_env_names)

        bin_hint = str(sp.get("binary_hint") or "").strip()
        bin_found = bool(bin_hint and which(bin_hint))
        dir_hints = sp.get("home_dir_hints") or []
        dir_found = any((home / rel).exists() for rel in dir_hints)

        configured = env_ready or bin_found or dir_found
        results.append({
            "id": sp["id"],
            "label": sp["label"],
            "kind": sp["kind"],
            "protocol": sp["protocol"],
            "configured": configured,
            "configured_env_vars": present_env_names,
            "binary_detected": bin_found,
            "local_dir_detected": dir_found,
            "default_base_url": sp.get("default_base_url", ""),
            "custom": bool(sp.get("custom", False)),
            "verification": sp.get("verification", "declarative_contract"),
            "models": dict(sp.get("models") or {}),
        })
    return results


def resolve_provider_model(
    provider_id: str,
    tier: str,
    *,
    project_root: Path | None = None,
    custom_providers: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Resolve model identifier & protocol for a given (provider_id, tier) pair."""
    pid = str(provider_id or "").strip().lower()
    tkey = str(tier or "").strip()
    if tkey not in VALID_TIERS:
        return {"ok": False, "error": f"Unknown tier '{tkey}'. Valid: {', '.join(VALID_TIERS)}"}
    c_provs = custom_providers if custom_providers is not None else load_custom_adapters(project_root)["providers"]
    for sp in (*PROVIDER_ADAPTERS, *c_provs):
        if sp["id"] == pid:
            models = sp.get("models") or {}
            model_id = str(models.get(tkey) or models.get("T1") or "")
            if not model_id:
                return {"ok": False, "error": f"Provider '{pid}' has no model mapping for tier '{tkey}'"}
            return {
                "ok": True,
                "provider": pid,
                "label": sp["label"],
                "tier": tkey,
                "model": model_id,
                "protocol": sp["protocol"],
                "base_url": sp.get("default_base_url", ""),
                "verification": sp.get("verification", "declarative_contract"),
            }
    return {"ok": False, "error": f"Unknown provider '{pid}'"}


def inspect_ecosystem(
    project_root: Path | None = None,
    *,
    env: dict[str, str] | None = None,
    which_fn: Any = None,
    home_dir: Path | None = None,
) -> dict[str, Any]:
    """Return full 5-layer Universal AI Ecosystem status without exposing any secret values."""
    which = which_fn if which_fn is not None else shutil.which
    custom = load_custom_adapters(project_root)
    plat = detect_platform_profile(env=env, which_fn=which)
    providers = detect_provider_adapters(
        env=env,
        which_fn=which,
        home_dir=home_dir,
        custom_providers=custom["providers"],
    )
    agents = [
        {**a, "installed": bool(a.get("binary") and which(a["binary"])) if a.get("binary") else True}
        for a in (*AGENT_ADAPTERS, *custom["agents"])
    ]
    ides = []
    root = project_root.resolve() if project_root is not None else None
    for ide in (*IDE_ADAPTERS, *custom["ides"]):
        paths = ide.get("paths") or []
        bridge_present = bool(root is not None and any((root / p).exists() for p in paths))
        ides.append({**ide, "bridge_present": bridge_present})

    return {
        "ok": True,
        "secrets_exposed": False,
        "custom_adapters_loaded": {
            "providers": len(custom["providers"]),
            "agents": len(custom["agents"]),
            "ides": len(custom["ides"]),
        },
        "counts": {
            "providers": len(providers),
            "providers_configured": sum(1 for p in providers if p["configured"]),
            "agents": len(agents),
            "ides": len(ides),
            "protocols": len(PROTOCOL_ADAPTERS),
        },
        "platform": plat,
        "providers": providers,
        "agents": agents,
        "ides": ides,
        "protocols": list(PROTOCOL_ADAPTERS),
    }


__all__ = [
    "CUSTOM_ADAPTERS_FILENAME",
    "VALID_TIERS",
    "PROVIDER_ADAPTERS",
    "AGENT_ADAPTERS",
    "IDE_ADAPTERS",
    "PROTOCOL_ADAPTERS",
    "load_custom_adapters",
    "detect_provider_adapters",
    "resolve_provider_model",
    "inspect_ecosystem",
]

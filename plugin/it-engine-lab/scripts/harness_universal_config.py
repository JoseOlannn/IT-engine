#!/usr/bin/env python3
"""IT Engine Lab — Universal Agent Configuration, Diagnostics & Adaptive AI Router.

Pure Python 3.11+ stdlib, zero external dependencies, zero secret exposure (Art. IV).
Provides:
  - 4-level configuration inheritance: defaults < global < project < workflow < task
  - Secret-free config validation & `.bak` preservation on updates
  - Unified capability catalog (strictly distinguishing provider_http, agent_cli, ide_bridge)
  - 6-state ecosystem diagnostics (`available`, `installed_unconfigured`,
    `configured_unauthenticated`, `unavailable`, `incompatible`, `unverified`)
  - Adaptive AI Router with 8 strategies & privacy/authorization/idempotency gates
  - Safe fallback compatibility checker (never invents costs/quality/latency scores)
"""

from __future__ import annotations

import copy
import json
import os
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

try:
    from harness_adapters import (
        IDE_ADAPTERS,
        PROVIDER_ADAPTERS,
        VALID_TIERS,
        detect_provider_adapters,
        load_custom_adapters,
    )
    from harness_agent_runtime import EXTERNAL_AGENT_SPECS, detect_all_external_agents
    from harness_meta import HARNESS_VERSION
    from harness_provider_client import probe_local_providers
    from harness_secrets import has_leaked_secret
except ImportError:
    from .harness_adapters import (
        IDE_ADAPTERS,
        PROVIDER_ADAPTERS,
        VALID_TIERS,
        detect_provider_adapters,
        load_custom_adapters,
    )
    from .harness_agent_runtime import EXTERNAL_AGENT_SPECS, detect_all_external_agents
    from .harness_meta import HARNESS_VERSION
    from .harness_provider_client import probe_local_providers
    from .harness_secrets import has_leaked_secret


__all__ = [
    "PROJECT_CONFIG_FILENAME",
    "GLOBAL_CONFIG_FILENAME",
    "VALID_MODES",
    "VALID_STRATEGIES",
    "AVAILABILITY_STATES",
    "default_universal_config",
    "validate_config_no_secrets",
    "load_universal_config",
    "save_universal_config",
    "update_universal_config",
    "build_integration_catalog",
    "diagnose_ecosystem",
    "check_fallback_compatibility",
    "route_adaptive",
]

PROJECT_CONFIG_FILENAME = ".harness-universal.json"
PROJECT_LOCAL_OVERRIDE_FILENAME = ".harness-universal.local.json"
GLOBAL_CONFIG_FILENAME = "universal-config.json"

VALID_MODES: tuple[str, ...] = ("auto", "single", "hybrid", "multi")
VALID_STRATEGIES: tuple[str, ...] = (
    "manual",
    "preferred",
    "capability",
    "cost_optimized",
    "quality_optimized",
    "latency_optimized",
    "local_first",
    "hybrid",
)
AVAILABILITY_STATES: tuple[str, ...] = (
    "available",
    "installed_unconfigured",
    "configured_unauthenticated",
    "unavailable",
    "incompatible",
    "unverified",
)

_SAFE_CRED_REF_RX = re.compile(r"^(?:env:[A-Za-z_][A-Za-z0-9_]*|keyring:[A-Za-z0-9_./:-]+|vault:[A-Za-z0-9_./:-]+|1password:[A-Za-z0-9_./:-]+|aws-sm:[A-Za-z0-9_./:-]+)$")
_TIER_RANK: dict[str, int] = {"T0": 0, "T1_fast": 1, "T1": 2, "T2": 3, "T3": 4}
_PROVIDER_DEFAULT_CAPS: dict[str, tuple[str, ...]] = {
    "openai_chat": ("text", "code", "analyze", "plan", "execute", "verify", "report", "json_output", "streaming", "parallel"),
    "anthropic_messages": ("text", "code", "analyze", "plan", "execute", "verify", "report", "review", "streaming", "parallel"),
    "google_genai": ("text", "code", "analyze", "plan", "execute", "verify", "report", "research", "streaming", "parallel"),
    "ollama_api": ("text", "code", "analyze", "plan", "execute", "verify", "report", "local_offline", "streaming"),
    "aws_converse": ("text", "code", "analyze", "plan", "report"),
}


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _default_global_config_path() -> Path:
    return Path.home() / ".it-engine-lab" / GLOBAL_CONFIG_FILENAME


def default_universal_config() -> dict[str, Any]:
    """Return canonical default Universal Agent Configuration (zero vendor lock-in)."""
    return {
        "schema_version": "1.0",
        "version": HARNESS_VERSION,
        "mode": "auto",
        "routing_strategy": "hybrid",
        "primary_provider": "",
        "primary_agent": "",
        "authorized_providers": [],
        "disabled_providers": [],
        "disabled_agents": [],
        "provider_models": {},
        "role_assignments": {},
        "privacy": {
            "local_only": False,
            "allow_remote_cloud": True,
            "telemetry_opt_in": False,
            "redact_logs": True,
        },
        "budgets": {
            "max_tokens_per_task": 2048,
            "max_cost_usd_per_session": None,
            "max_parallel_workers": 3,
        },
        "credential_refs": {},
        "fallback_policy": {
            "enabled": True,
            "allow_non_idempotent_retry": False,
            "require_compatible_capabilities": True,
        },
    }


def _deep_merge(base: dict[str, Any], override: dict[str, Any], *, source_label: str, trace: dict[str, str], prefix: str = "") -> dict[str, Any]:
    out = copy.deepcopy(base)
    for k, v in override.items():
        full_k = f"{prefix}.{k}" if prefix else str(k)
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v, source_label=source_label, trace=trace, prefix=full_k)
        else:
            out[k] = copy.deepcopy(v)
            trace[full_k] = source_label
    return out


def validate_config_no_secrets(cfg: dict[str, Any]) -> tuple[bool, str]:
    """Block saving raw API keys or secrets anywhere in universal config files (Art. IV)."""
    if not isinstance(cfg, dict):
        return False, "Configuration must be a JSON object."
    mode = str(cfg.get("mode") or "auto").strip().lower()
    if mode not in VALID_MODES:
        return False, f"Invalid mode '{mode}'. Expected one of: {', '.join(VALID_MODES)}"
    strat = str(cfg.get("routing_strategy") or "hybrid").strip().lower()
    if strat not in VALID_STRATEGIES:
        return False, f"Invalid routing_strategy '{strat}'. Expected one of: {', '.join(VALID_STRATEGIES)}"

    creds = cfg.get("credential_refs")
    if isinstance(creds, dict):
        for k, v in creds.items():
            sv = str(v or "").strip()
            if not sv:
                continue
            if not _SAFE_CRED_REF_RX.match(sv):
                return False, (
                    f"credential_refs.{k} must be a safe reference (env:VAR, keyring:..., vault:..., "
                    "1password:..., aws-sm:...), never a raw secret value."
                )

    raw_json = json.dumps(cfg, ensure_ascii=True)
    if has_leaked_secret(raw_json, strict_only=False):
        return False, "Blocked: potential secret detected in configuration (Art. IV)."
    return True, ""


def _read_json_obj(path: Path | None) -> dict[str, Any] | None:
    if path is None or not path.is_file():
        return None
    try:
        obj = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except Exception:
        return None
    return obj if isinstance(obj, dict) else None


def load_universal_config(
    project_root: Path | None,
    *,
    global_config_path: Path | None = None,
    workflow_overrides: dict[str, Any] | None = None,
    task_overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Load effective config with explicit precedence: defaults < global < project < local < workflow < task."""
    eff = default_universal_config()
    trace: dict[str, str] = {k: "defaults" for k in eff}
    sources = {"global": False, "project": False, "project_local": False, "workflow": False, "task": False}

    g_path = global_config_path if global_config_path is not None else _default_global_config_path()
    g_obj = _read_json_obj(g_path)
    if g_obj is not None:
        eff = _deep_merge(eff, g_obj, source_label="global", trace=trace)
        sources["global"] = True

    if project_root is not None:
        root = project_root.resolve()
        for rel, skey in (
            (PROJECT_CONFIG_FILENAME, "project"),
            (PROJECT_LOCAL_OVERRIDE_FILENAME, "project_local"),
        ):
            p_obj = _read_json_obj(root / rel)
            if p_obj is not None:
                eff = _deep_merge(eff, p_obj, source_label=skey, trace=trace)
                sources[skey] = True

    if isinstance(workflow_overrides, dict) and workflow_overrides:
        eff = _deep_merge(eff, workflow_overrides, source_label="workflow", trace=trace)
        sources["workflow"] = True

    if isinstance(task_overrides, dict) and task_overrides:
        eff = _deep_merge(eff, task_overrides, source_label="task", trace=trace)
        sources["task"] = True

    eff["mode"] = str(eff.get("mode") or "auto").strip().lower()
    if eff["mode"] not in VALID_MODES:
        eff["mode"] = "auto"
    eff["routing_strategy"] = str(eff.get("routing_strategy") or "hybrid").strip().lower()
    if eff["routing_strategy"] not in VALID_STRATEGIES:
        eff["routing_strategy"] = "hybrid"

    return {
        "ok": True,
        "config": eff,
        "sources": sources,
        "precedence_order": ["defaults", "global", "project", "project_local", "workflow", "task"],
        "precedence_trace": trace,
        "paths": {
            "global": str(g_path),
            "project": str((project_root.resolve() / PROJECT_CONFIG_FILENAME) if project_root is not None else ""),
            "project_local": str((project_root.resolve() / PROJECT_LOCAL_OVERRIDE_FILENAME) if project_root is not None else ""),
        },
        "secrets_exposed": False,
    }


def save_universal_config(target_path: Path, cfg: dict[str, Any], *, backup_existing: bool = True) -> dict[str, Any]:
    """Validate secret hygiene and write config JSON (LF, UTF-8) with optional `.bak` backup."""
    ok, err = validate_config_no_secrets(cfg)
    if not ok:
        return {"ok": False, "error_code": "invalid_config", "error": err}
    dst = target_path.resolve()
    dst.parent.mkdir(parents=True, exist_ok=True)
    backup_path = ""
    if backup_existing and dst.is_file():
        bak = dst.with_name(dst.name + ".bak")
        shutil.copy2(dst, bak)
        backup_path = str(bak)
    tmp = dst.with_name(f".{dst.name}.tmp.{os.getpid()}")
    tmp.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    tmp.replace(dst)
    return {"ok": True, "path": str(dst), "backup_path": backup_path}


def update_universal_config(
    project_root: Path,
    updates: dict[str, Any],
    *,
    scope: str = "project",
    global_config_path: Path | None = None,
) -> dict[str, Any]:
    """Safely merge partial updates into global, project, or project_local config."""
    sc = str(scope or "project").strip().lower()
    if sc == "global":
        target = global_config_path if global_config_path is not None else _default_global_config_path()
    elif sc == "project_local":
        target = project_root.resolve() / PROJECT_LOCAL_OVERRIDE_FILENAME
    else:
        target = project_root.resolve() / PROJECT_CONFIG_FILENAME
    existing = _read_json_obj(target) or default_universal_config()
    trace: dict[str, str] = {}
    merged = _deep_merge(existing, updates, source_label=sc, trace=trace)
    return save_universal_config(target, merged, backup_existing=True)


def build_integration_catalog(
    project_root: Path | None = None,
    *,
    env: dict[str, str] | None = None,
    which_fn: Callable[[str], str | None] | None = None,
    home_dir: Path | None = None,
    binary_overrides: dict[str, str] | None = None,
    probe_local: bool = False,
    base_url_overrides: dict[str, str] | None = None,
    probe_version: bool = False,
) -> dict[str, Any]:
    """Build unified, zero-secret catalog separating provider_http, agent_cli, and ide_bridge."""
    custom = load_custom_adapters(project_root)
    prov_det = detect_provider_adapters(
        env=env,
        which_fn=which_fn,
        home_dir=home_dir,
        custom_providers=custom["providers"],
    )
    local_probes: dict[str, Any] = {}
    if probe_local:
        local_probes = probe_local_providers(env=env, base_url_overrides=base_url_overrides).get("probes") or {}

    ag_det = detect_all_external_agents(
        env=env,
        which_fn=which_fn,
        home_dir=home_dir,
        binary_overrides=binary_overrides,
        probe_version=probe_version,
        project_root=project_root,
    )["agents"]

    providers: list[dict[str, Any]] = []
    for pr in prov_det:
        proto = str(pr.get("protocol") or "openai_chat")
        kind = str(pr.get("kind") or "cloud")
        pid = str(pr["id"])
        caps = list(_PROVIDER_DEFAULT_CAPS.get(proto, ("text", "code")))
        if proto == "aws_converse":
            status = "available" if pr.get("configured") else "unavailable"
            limits = ["Requires AWS_REGION, AWS_ACCESS_KEY_ID & AWS_SECRET_ACCESS_KEY (SigV4 stdlib)"] if status != "available" else ["Non-streaming Converse API"]
        elif kind == "local":
            prb = local_probes.get(pid)
            if probe_local and isinstance(prb, dict) and prb.get("reachable"):
                status = "available"
            elif pr.get("configured"):
                status = "installed_unconfigured" if (probe_local and not (prb or {}).get("reachable")) else "available"
            else:
                status = "unavailable"
            limits = ["Requires local daemon running on loopback"]
        else:
            status = "available" if pr.get("configured") else "configured_unauthenticated" if bool((base_url_overrides or {}).get(pid)) else "unavailable"
            limits = ["Requires API key env var & outbound HTTPS"] if status != "available" else []

        auth_methods = ["local_daemon_no_key"] if kind == "local" else [f"env:{v}" for v in (pr.get("configured_env_vars") or [])] or ["api_key_env"]
        providers.append(
            {
                "id": pid,
                "label": pr["label"],
                "integration_type": "provider_http",
                "kind": kind,
                "version": HARNESS_VERSION,
                "capabilities": caps,
                "auth_methods": auth_methods,
                "protocols": [proto],
                "tools_available": ["analyze_repo", "read_slice", "impact_check", "secret_scan", "write_artifact"],
                "streaming_supported": proto != "aws_converse",
                "parallel_supported": kind != "local",
                "known_limits": limits,
                "availability_status": status,
                "verification_status": pr.get("verification", "declarative_contract"),
                "models": dict(pr.get("models") or {}),
                "default_base_url": pr.get("default_base_url", ""),
                "is_local": kind == "local",
            }
        )

    agents: list[dict[str, Any]] = []
    for ag in ag_det:
        mode = str(ag.get("execution_mode") or "headless_cli")
        if not ag.get("installed"):
            status = "unavailable"
        elif mode == "ide_bridge_only":
            status = "incompatible"
        elif mode == "gui_launcher":
            status = "installed_unconfigured"
        elif ag.get("auth_status") == "configured":
            status = "available"
        elif ag.get("auth_status") == "unconfigured":
            status = "configured_unauthenticated"
        else:
            status = "unverified"
        caps = list(ag.get("capabilities") or [])
        if "text" not in caps:
            caps.append("text")
        for st_cap in ("analyze", "plan", "execute", "verify", "report"):
            if mode == "headless_cli" and st_cap not in caps:
                caps.append(st_cap)
        limits = []
        if mode == "gui_launcher":
            limits.append("GUI launcher only (`code chat`); not a headless stdout worker")
        elif mode == "ide_bridge_only":
            limits.append("No native headless CLI; use MCP/rules bridge")
        agents.append(
            {
                "id": ag["agent_id"],
                "label": ag["label"],
                "integration_type": "agent_cli",
                "kind": mode,
                "vendor": ag.get("vendor", ""),
                "version": ag.get("version") or "unknown",
                "capabilities": caps,
                "auth_methods": ag.get("auth_sources") or ["cli_login_or_env"],
                "protocols": [ag.get("protocol", "json_object")],
                "tools_available": ["cli_native_tools", "workspace_path_jail"],
                "streaming_supported": ag.get("protocol") == "jsonl_events",
                "parallel_supported": mode == "headless_cli",
                "known_limits": limits,
                "availability_status": status,
                "verification_status": "installed_detected" if ag.get("installed") else "not_installed",
                "est_cost_tier": ag.get("est_cost_tier", "T1"),
                "roles": list(ag.get("roles") or []),
                "is_local": False,
            }
        )

    ides: list[dict[str, Any]] = []
    root = project_root.resolve() if project_root is not None else None
    for ide in IDE_ADAPTERS:
        bridge_ok = bool(root is not None and any((root / p).exists() for p in ide.get("paths") or []))
        ides.append(
            {
                "id": ide["id"],
                "label": ide["label"],
                "integration_type": "ide_bridge",
                "kind": "ide",
                "version": HARNESS_VERSION,
                "capabilities": list(ide.get("capabilities") or []),
                "auth_methods": ["host_ide"],
                "protocols": ["mcp_stdio"],
                "tools_available": ["mcp_compact_4_dispatchers"],
                "streaming_supported": False,
                "parallel_supported": False,
                "known_limits": [],
                "availability_status": "available" if bridge_ok else "unavailable",
                "verification_status": "bridge_present" if bridge_ok else "bridge_absent",
                "is_local": True,
            }
        )

    return {
        "ok": True,
        "version": HARNESS_VERSION,
        "providers": providers,
        "agents": agents,
        "ides": ides,
        "local_probes": local_probes,
        "secrets_exposed": False,
    }


def diagnose_ecosystem(
    project_root: Path | None = None,
    *,
    config: dict[str, Any] | None = None,
    env: dict[str, str] | None = None,
    which_fn: Callable[[str], str | None] | None = None,
    home_dir: Path | None = None,
    binary_overrides: dict[str, str] | None = None,
    probe_local: bool = False,
    base_url_overrides: dict[str, str] | None = None,
    probe_version: bool = False,
) -> dict[str, Any]:
    """Run full 6-state ecosystem diagnostic and recommend operating mode honestly."""
    cat = build_integration_catalog(
        project_root,
        env=env,
        which_fn=which_fn,
        home_dir=home_dir,
        binary_overrides=binary_overrides,
        probe_local=probe_local,
        base_url_overrides=base_url_overrides,
        probe_version=probe_version,
    )
    cfg = config if isinstance(config, dict) else load_universal_config(project_root)["config"]
    privacy = cfg.get("privacy") or {}
    local_only = bool(privacy.get("local_only"))

    avail_provs = [p for p in cat["providers"] if p["availability_status"] == "available" and (not local_only or p["is_local"])]
    avail_agents = [a for a in cat["agents"] if a["availability_status"] == "available" and not local_only]
    total_ready = len(avail_provs) + len(avail_agents)

    has_local = any(p["is_local"] for p in avail_provs)
    has_cloud = any(not p["is_local"] for p in avail_provs)
    if total_ready == 0:
        rec_mode = "unconfigured"
    elif total_ready == 1:
        rec_mode = "single"
    elif (has_local and has_cloud) or (avail_agents and avail_provs):
        rec_mode = "hybrid"
    else:
        rec_mode = "multi"

    next_steps: list[str] = []
    if total_ready == 0:
        next_steps.append("Configure at least one provider env var (e.g. GEMINI_API_KEY, OPENAI_API_KEY, ANTHROPIC_API_KEY) or start Ollama/LM Studio locally.")
        next_steps.append("Or run workflows offline in preview mode with `--dry-run`.")
    elif total_ready == 1:
        only = avail_provs[0]["id"] if avail_provs else avail_agents[0]["id"]
        next_steps.append(f"Single-Agent Mode ready using '{only}'. No extra providers required.")
    else:
        next_steps.append(f"{rec_mode.title()}-Agent Mode ready ({len(avail_provs)} HTTP provider(s), {len(avail_agents)} CLI agent(s)).")

    state_counts = {s: 0 for s in AVAILABILITY_STATES}
    for entry in (*cat["providers"], *cat["agents"]):
        st = entry["availability_status"]
        if st in state_counts:
            state_counts[st] += 1

    return {
        "ok": True,
        "timestamp": _utc_now(),
        "version": HARNESS_VERSION,
        "recommended_mode": rec_mode,
        "configured_mode": cfg.get("mode", "auto"),
        "local_only_policy": local_only,
        "available_providers": [p["id"] for p in avail_provs],
        "available_agents": [a["id"] for a in avail_agents],
        "state_counts": state_counts,
        "next_steps": next_steps,
        "catalog": cat,
        "secrets_exposed": False,
    }


def check_fallback_compatibility(
    task_spec: dict[str, Any],
    primary: dict[str, Any],
    candidate: dict[str, Any],
    *,
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Validate whether falling back from `primary` to `candidate` is safe & compatible."""
    cfg = config if isinstance(config, dict) else default_universal_config()
    fp = cfg.get("fallback_policy") or {}
    reasons: list[str] = []

    if not fp.get("enabled", True):
        return {"compatible": False, "reasons": ["fallback_disabled_by_policy"]}
    if task_spec.get("idempotent", True) is False and not fp.get("allow_non_idempotent_retry", False):
        return {"compatible": False, "reasons": ["non_idempotent_task_blocks_auto_fallback"]}

    privacy = cfg.get("privacy") or {}
    if (privacy.get("local_only") or not privacy.get("allow_remote_cloud", True)) and not candidate.get("is_local"):
        reasons.append("blocked_by_local_only_policy")

    auth_provs = set(cfg.get("authorized_providers") or [])
    if auth_provs and candidate.get("integration_type") == "provider_http" and candidate.get("id") not in auth_provs:
        reasons.append("blocked_unauthorized_provider")

    if fp.get("require_compatible_capabilities", True):
        req_caps = {str(c).lower() for c in (task_spec.get("required_capabilities") or [])}
        cand_caps = {str(c).lower() for c in (candidate.get("capabilities") or [])}
        missing = sorted(req_caps - cand_caps)
        if missing:
            reasons.append(f"missing_capabilities:{','.join(missing)}")

    return {"compatible": len(reasons) == 0, "reasons": reasons}


def route_adaptive(
    task_spec: dict[str, Any],
    *,
    config: dict[str, Any] | None = None,
    catalog_or_diag: dict[str, Any],
    metrics_history: dict[str, dict[str, float]] | None = None,
) -> dict[str, Any]:
    """Select optimal resource using 8 strategies & hard privacy/authorization/capability gates."""
    cfg = config if isinstance(config, dict) else default_universal_config()
    cat = catalog_or_diag.get("catalog") if "catalog" in catalog_or_diag else catalog_or_diag
    strategy = str(task_spec.get("routing_strategy") or cfg.get("routing_strategy") or "hybrid").strip().lower()
    if strategy not in VALID_STRATEGIES:
        strategy = "hybrid"
    mode = str(cfg.get("mode") or "auto").strip().lower()
    privacy = cfg.get("privacy") or {}
    local_only = bool(privacy.get("local_only")) or (not bool(privacy.get("allow_remote_cloud", True)))
    auth_provs = {str(x).strip().lower() for x in (cfg.get("authorized_providers") or []) if str(x).strip()}
    dis_provs = {str(x).strip().lower() for x in (cfg.get("disabled_providers") or []) if str(x).strip()}
    dis_agents = {str(x).strip().lower() for x in (cfg.get("disabled_agents") or []) if str(x).strip()}
    prim_prov = str(cfg.get("primary_provider") or "").strip().lower()
    prim_agent = str(cfg.get("primary_agent") or "").strip().lower()
    role = str(task_spec.get("agent") or task_spec.get("role") or "coding").strip().lower()
    role_map = cfg.get("role_assignments") or {}
    role_pref = str(role_map.get(role) or "").strip()
    req_caps = {str(c).strip().lower() for c in (task_spec.get("required_capabilities") or []) if str(c).strip()}
    tier = str(task_spec.get("tier") or "T1")
    metrics = metrics_history or {}
    metrics_source = "measured" if metrics else "declared_tier_only"

    manual_target = str(task_spec.get("target") or "").strip()
    if not manual_target and strategy == "manual":
        if prim_prov:
            manual_target = f"provider:{prim_prov}"
        elif prim_agent:
            manual_target = f"agent:{prim_agent}"

    all_items: list[dict[str, Any]] = [*(cat.get("providers") or []), *(cat.get("agents") or [])]
    eligible: list[dict[str, Any]] = []
    rejected: list[dict[str, str]] = []

    for item in all_items:
        iid = str(item["id"]).lower()
        itype = str(item["integration_type"])
        tag = f"{'provider' if itype == 'provider_http' else 'agent'}:{iid}"

        if itype == "provider_http" and iid in dis_provs:
            rejected.append({"id": tag, "reason": "disabled_by_config"})
            continue
        if itype == "agent_cli" and iid in dis_agents:
            rejected.append({"id": tag, "reason": "disabled_by_config"})
            continue
        if itype == "provider_http" and auth_provs and iid not in auth_provs:
            rejected.append({"id": tag, "reason": "blocked_unauthorized_provider"})
            continue
        if local_only and not item.get("is_local"):
            rejected.append({"id": tag, "reason": "blocked_by_local_only_policy"})
            continue
        if item.get("availability_status") != "available":
            rejected.append({"id": tag, "reason": f"status_{item.get('availability_status')}"})
            continue
        if strategy == "manual" and manual_target:
            want_clean = manual_target.lower()
            if want_clean not in (tag, iid):
                rejected.append({"id": tag, "reason": "manual_target_mismatch"})
                continue
        icaps = {str(c).lower() for c in (item.get("capabilities") or [])}
        missing = sorted(req_caps - icaps)
        if missing:
            rejected.append({"id": tag, "reason": f"missing_capabilities:{','.join(missing)}"})
            continue

        score = 50.0
        why_parts: list[str] = [f"available ({itype})"]
        is_primary = (itype == "provider_http" and iid == prim_prov) or (itype == "agent_cli" and iid == prim_agent)
        is_role_pref = role_pref.lower() in (tag, iid) and bool(role_pref)
        if is_primary:
            why_parts.append("primary")
        if is_role_pref:
            why_parts.append(f"role_assignment:{role}")

        m_data = metrics.get(tag) or metrics.get(iid) or {}
        if strategy == "manual":
            score += 50.0
        elif strategy == "preferred":
            if is_role_pref:
                score += 40.0
            if is_primary:
                score += 35.0
        elif strategy == "capability":
            score += min(40.0, len(icaps & req_caps) * 10.0 + len(icaps) * 1.5)
        elif strategy == "local_first":
            score += 45.0 if item.get("is_local") else 0.0
            if is_primary:
                score += 10.0
        elif strategy == "cost_optimized":
            if item.get("is_local"):
                score += 40.0
            elif isinstance(m_data.get("avg_cost_usd"), (int, float)):
                score += max(0.0, 35.0 - float(m_data["avg_cost_usd"]) * 100.0)
            else:
                tr = _TIER_RANK.get(str(item.get("est_cost_tier") or tier), 2)
                score += (4 - tr) * 5.0
        elif strategy == "quality_optimized":
            if isinstance(m_data.get("quality_score"), (int, float)):
                score += float(m_data["quality_score"]) * 40.0
            elif itype == "agent_cli":
                score += 20.0
            else:
                score += _TIER_RANK.get(str(item.get("est_cost_tier") or tier), 2) * 5.0
        elif strategy == "latency_optimized":
            if isinstance(m_data.get("avg_latency_ms"), (int, float)):
                score += max(0.0, 40.0 - float(m_data["avg_latency_ms"]) / 100.0)
            elif item.get("is_local"):
                score += 12.0
            elif itype == "provider_http":
                score += 10.0
        else:  # hybrid
            if is_role_pref:
                score += 25.0
            if is_primary:
                score += 20.0
            if item.get("is_local"):
                score += 10.0
            if itype == "agent_cli" and role in (item.get("roles") or []):
                score += 18.0
            score += min(15.0, len(icaps & req_caps) * 4.0)

        eligible.append(
            {
                "id": iid,
                "target": tag,
                "integration_type": itype,
                "backend": "external_cli" if itype == "agent_cli" else "http_provider",
                "label": item["label"],
                "is_local": bool(item.get("is_local")),
                "capabilities": list(item.get("capabilities") or []),
                "protocols": list(item.get("protocols") or []),
                "parallel_supported": bool(item.get("parallel_supported", True)),
                "score": round(score, 2),
                "reason": ", ".join(why_parts),
            }
        )

    eligible.sort(key=lambda c: (c["score"], c["is_local"], c["integration_type"] == "provider_http"), reverse=True)
    if not eligible:
        return {
            "ok": False,
            "strategy": strategy,
            "mode": mode,
            "selected": None,
            "fallbacks": [],
            "rejected": rejected,
            "explanation": f"No authorized, compatible, available resource for role='{role}' under strategy='{strategy}'.",
            "metrics_source": metrics_source,
            "error_code": "no_authorized_resource",
        }

    sel = eligible[0]
    fbs = [
        cand for cand in eligible[1:5]
        if check_fallback_compatibility(task_spec, sel, cand, config=cfg)["compatible"]
    ]
    return {
        "ok": True,
        "strategy": strategy,
        "mode": mode,
        "selected": sel,
        "fallbacks": fbs,
        "rejected": rejected,
        "explanation": f"Selected {sel['target']} via strategy='{strategy}' (score={sel['score']}, {sel['reason']}, metrics={metrics_source}).",
        "metrics_source": metrics_source,
        "error_code": "",
    }

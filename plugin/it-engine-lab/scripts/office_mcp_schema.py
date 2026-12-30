#!/usr/bin/env python3
"""IT Engine Lab — Lightweight MCP Tool Schema & Surface Measurement Contract.

Shared leaf-adjacent module (depends only on `harness_meta.HARNESS_VERSION`) so
`eco_audit` can measure MCP schema bytes/counts without importing the full
`office_mcp_server` runtime (breaking all Eco <-> MCP dependency cycles).
"""

from __future__ import annotations

import json
import os
from typing import Any

try:
    from harness_meta import HARNESS_VERSION
except ImportError:
    from .harness_meta import HARNESS_VERSION


APP_URI = "ui://it-engine-lab/office.html"

_COMPACT_MAP: dict[str, dict[str, str]] = {
    "office_view": {
        "open": "open_virtual_office",
        "read_artifact": "office_read_artifact",
        "copy_text": "office_copy_text",
    },
    "office_state": {
        "get_state": "office_get_state",
        "select_workspace": "office_select_workspace",
        "switch_project": "office_switch_project",
        "set_mode": "office_set_mode",
        "set_hook_profile": "office_set_hook_profile",
        "set_company": "office_set_company",
        "set_universal_config": "office_set_universal_config",
    },
    "office_action": {
        "generate_handoff": "office_generate_handoff",
        "export_report": "office_export_report",
        "checkpoint": "office_checkpoint",
        "manage_instincts": "office_manage_instincts",
        "run_squad": "office_run_squad",
        "orchestrate_workflow": "office_orchestrate_workflow",
        "v9_plan": "office_v9_plan",
    },
    "office_audit": {
        "run_doctor": "office_run_doctor",
        "run_gate_check": "office_run_gate_check",
        "token_audit": "office_token_audit",
        "test_guard": "office_test_guard",
        "run_audit": "office_run_audit",
        "detect_runtimes": "office_detect_runtimes",
        "universal_diagnose": "office_universal_diagnose",
        "v9_status": "office_v9_status",
        "v9_verify": "office_v9_verify",
    },
}

_COMPACT_DEFAULTS: dict[str, str] = {
    "office_view": "open",
    "office_state": "get_state",
    "office_action": "generate_handoff",
    "office_audit": "run_doctor",
}


def is_compact_mcp_mode() -> bool:
    """Return True unless IT_ENGINE_LAB_MCP_COMPACT=0 requests legacy 20-tool surface."""
    return os.environ.get("IT_ENGINE_LAB_MCP_COMPACT", "1").strip() != "0"


def _compact_tools_definition() -> list[dict[str, Any]]:
    return [
        {
            "name": "office_view",
            "title": "IT Engine Office View",
            "description": "op: open|read_artifact|copy_text.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "op": {"type": "string", "enum": ["open", "read_artifact", "copy_text"]},
                    "name": {"type": "string"},
                    "text": {"type": "string"},
                    "workspace_path": {"type": "string"},
                },
            },
            "_meta": {
                "ui": {"resourceUri": APP_URI, "visibility": ["model", "app"]},
                "com.google.antigravity/ui": {
                    "entrypoints": [
                        {"type": "aux_pane", "title": "IT Engine Office"},
                        {"type": "global", "title": "IT Engine Office"},
                    ]
                },
            },
        },
        {
            "name": "office_state",
            "title": "Office State",
            "description": "op: get_state|select_workspace|switch_project|set_mode|set_hook_profile|set_company.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "op": {"type": "string", "enum": ["get_state", "select_workspace", "switch_project", "set_mode", "set_hook_profile", "set_company"]},
                    "slug": {"type": "string"},
                    "mode": {"type": "string"},
                    "profile": {"type": "string"},
                    "name": {"type": "string"},
                    "stack": {"type": "string"},
                    "value_prop": {"type": "string"},
                    "workspace_path": {"type": "string"},
                },
            },
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_action",
            "title": "Office Action",
            "description": "op: generate_handoff|export_report|checkpoint|manage_instincts|run_squad|v9_plan.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "op": {"type": "string", "enum": ["generate_handoff", "export_report", "checkpoint", "manage_instincts", "run_squad", "v9_plan"]},
                    "action": {"type": "string"},
                    "name": {"type": "string"},
                    "id": {"type": "string"},
                    "trigger": {"type": "string"},
                    "rule": {"type": "string"},
                    "domain": {"type": "string"},
                    "squad": {"type": "string"},
                    "target": {"type": "string"},
                    "objective": {"type": "string"},
                    "apply": {"type": "boolean"},
                    "workspace_path": {"type": "string"},
                },
            },
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_audit",
            "title": "Office Audit",
            "description": "op: run_doctor|run_gate_check|token_audit|test_guard|run_audit|detect_runtimes|v9_status|v9_verify.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "op": {"type": "string", "enum": ["run_doctor", "run_gate_check", "token_audit", "test_guard", "run_audit", "detect_runtimes", "v9_status", "v9_verify"]},
                    "command": {"type": "string"},
                    "files": {"type": "array", "items": {"type": "string"}},
                    "include_ollama": {"type": "boolean"},
                    "workspace_path": {"type": "string"},
                },
            },
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
    ]


def tools_definition(compact: bool | None = None) -> list[dict[str, Any]]:
    use_compact = is_compact_mcp_mode() if compact is None else bool(compact)
    if use_compact:
        return _compact_tools_definition()
    return [
        {
            "name": "open_virtual_office",
            "title": "IT Engine Office",
            "description": f"Open IT Engine Office v{HARNESS_VERSION} live UI.",
            "inputSchema": {"type": "object", "properties": {"workspace_path": {"type": "string"}}},
            "_meta": {
                "ui": {"resourceUri": APP_URI, "visibility": ["model", "app"]},
                "com.google.antigravity/ui": {
                    "entrypoints": [
                        {"type": "aux_pane", "title": "IT Engine Office"},
                        {"type": "global", "title": "IT Engine Office"},
                    ]
                },
            },
        },
        {
            "name": "office_get_state",
            "title": "Get Office State",
            "description": "Get live office state JSON.",
            "inputSchema": {"type": "object", "properties": {"workspace_path": {"type": "string"}}},
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_run_doctor",
            "title": "Run Doctor",
            "description": "Run validate.py self-check.",
            "inputSchema": {"type": "object", "properties": {"workspace_path": {"type": "string"}}},
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_run_gate_check",
            "title": "Verify Gates",
            "description": "Check G1-G7 protocol gates.",
            "inputSchema": {"type": "object", "properties": {"workspace_path": {"type": "string"}}},
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_token_audit",
            "title": "Token Audit",
            "description": "Audit static tokens/turn.",
            "inputSchema": {"type": "object", "properties": {"workspace_path": {"type": "string"}}},
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_generate_handoff",
            "title": "Generate Handoff",
            "description": "Write compact HANDOFF.md.",
            "inputSchema": {"type": "object", "properties": {"workspace_path": {"type": "string"}}},
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_test_guard",
            "title": "Test Guardrail",
            "description": "Dry-run command vs 124 rules.",
            "inputSchema": {
                "type": "object",
                "properties": {"command": {"type": "string"}, "workspace_path": {"type": "string"}},
                "required": ["command"],
            },
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_read_artifact",
            "title": "Read Artifact",
            "description": "Read whitelisted markdown artifact.",
            "inputSchema": {
                "type": "object",
                "properties": {"name": {"type": "string"}, "workspace_path": {"type": "string"}},
                "required": ["name"],
            },
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_copy_text",
            "title": "Copy Text",
            "description": "Copy text to OS clipboard.",
            "inputSchema": {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]},
            "_meta": {"ui": {"visibility": ["app"]}},
        },
        {
            "name": "office_switch_project",
            "title": "Switch Project",
            "description": "Switch active SDD project slug.",
            "inputSchema": {
                "type": "object",
                "properties": {"slug": {"type": "string"}, "workspace_path": {"type": "string"}},
                "required": ["slug"],
            },
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_export_report",
            "title": "Export Report",
            "description": "Write PROJECT-REPORT.md.",
            "inputSchema": {"type": "object", "properties": {"workspace_path": {"type": "string"}}},
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_run_audit",
            "title": "Run Audit (/80)",
            "description": "Score workspace readiness 0-80.",
            "inputSchema": {"type": "object", "properties": {"workspace_path": {"type": "string"}}},
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_set_mode",
            "title": "Set Mode",
            "description": "Set mode: auto|dev|review|research.",
            "inputSchema": {
                "type": "object",
                "properties": {"mode": {"type": "string"}, "workspace_path": {"type": "string"}},
                "required": ["mode"],
            },
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_select_workspace",
            "title": "Select Workspace",
            "description": "Pin workspace path or '' for auto.",
            "inputSchema": {"type": "object", "properties": {"workspace_path": {"type": "string"}}},
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_set_hook_profile",
            "title": "Set Hook Profile",
            "description": "Set hooks: minimal|standard|strict.",
            "inputSchema": {
                "type": "object",
                "properties": {"profile": {"type": "string"}, "workspace_path": {"type": "string"}},
                "required": ["profile"],
            },
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_checkpoint",
            "title": "Git Checkpoints",
            "description": "Checkpoint: create|verify|list.",
            "inputSchema": {
                "type": "object",
                "properties": {"action": {"type": "string"}, "name": {"type": "string"}, "workspace_path": {"type": "string"}},
                "required": ["action"],
            },
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_manage_instincts",
            "title": "Manage Instincts",
            "description": "Instincts: list|add|reinforce.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "action": {"type": "string"},
                    "id": {"type": "string"},
                    "trigger": {"type": "string"},
                    "rule": {"type": "string"},
                    "domain": {"type": "string"},
                    "workspace_path": {"type": "string"},
                },
                "required": ["action"],
            },
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_detect_runtimes",
            "title": "Detect Runtimes",
            "description": "Detect local CLIs, agy models & cache.",
            "inputSchema": {"type": "object", "properties": {"include_ollama": {"type": "boolean"}}},
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_run_squad",
            "title": "Run Company Squad",
            "description": "Squad: proposal|launch|incident|audit-client|rfp|redteam.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "squad": {"type": "string"},
                    "target": {"type": "string"},
                    "apply": {"type": "boolean"},
                    "workspace_path": {"type": "string"},
                },
                "required": ["squad"],
            },
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_set_company",
            "title": "Set Company Context",
            "description": "Set BRAND-CONTEXT.md name/stack/value_prop.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "stack": {"type": "string"},
                    "value_prop": {"type": "string"},
                    "workspace_path": {"type": "string"},
                },
                "required": ["name"],
            },
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
    ]


def measure_mcp_surface() -> dict[str, Any]:
    """Return lightweight MCP surface metrics without importing the full MCP server."""
    cur_tools = tools_definition()
    leg_tools = tools_definition(compact=False)
    return {
        "mode": "compact" if is_compact_mcp_mode() else "legacy",
        "tools_count": len(cur_tools),
        "handlers_internal": len(leg_tools),
        "schema_bytes": len(json.dumps(cur_tools, ensure_ascii=False).encode("utf-8")),
        "names_list_bytes": len("\n".join(t["name"] for t in cur_tools).encode("utf-8")),
    }

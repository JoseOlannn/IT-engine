#!/usr/bin/env python3
"""IT Engine Lab — Pure stdlib MCP App Server for the Virtual Agent Office.

Supports stdio JSON-RPC 2.0 (both newline-delimited MCP stdio and Content-Length framing)
and Antigravity MCP Apps (SEP-1865 + aux_pane / global entrypoints).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any


SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from harness_gates import evaluate_gates  # noqa: E402
from office_data import collect_office_state  # noqa: E402
from render_office_snapshot import find_roots, render_office_html  # noqa: E402


APP_URI = "ui://it-engine-lab/office.html"
SERVER_INFO = {"name": "it-engine-lab-office", "version": "5.0.0"}
FRAMING_MODE: str | None = None  # "line" or "cl"


def read_message() -> dict[str, Any] | None:
    global FRAMING_MODE
    stdin = sys.stdin.buffer
    while True:
        first_line = stdin.readline()
        if not first_line:
            return None
        stripped = first_line.strip()
        if not stripped:
            continue
        if stripped.lower().startswith(b"content-length:"):
            FRAMING_MODE = "cl"
            length = int(stripped.split(b":", 1)[1].strip())
            while True:
                hdr = stdin.readline()
                if not hdr or hdr in (b"\r\n", b"\n"):
                    break
                if hdr.lower().startswith(b"content-length:"):
                    length = int(hdr.split(b":", 1)[1].strip())
            body = stdin.read(length)
            return json.loads(body.decode("utf-8"))
        if FRAMING_MODE is None:
            FRAMING_MODE = "line"
        return json.loads(stripped.decode("utf-8"))


def write_message(obj: dict[str, Any]) -> None:
    raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
    stdout = sys.stdout.buffer
    if FRAMING_MODE == "cl":
        header = f"Content-Length: {len(raw)}\r\n\r\n".encode("ascii")
        stdout.write(header + raw)
    else:
        stdout.write(raw + b"\n")
    stdout.flush()


def tools_definition() -> list[dict[str, Any]]:
    return [
        {
            "name": "open_virtual_office",
            "title": "IT Engine Office",
            "description": "Open the live production IT Engine Lab Architectural Studio Office showing all 51 specialists (17 subagents, 33 specialist roles, Orquestador), 50 skills, 7 departments, live telemetry, and 108 guardrails.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "workspace_path": {
                        "type": "string",
                        "description": "Optional workspace directory path to inspect.",
                    }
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
            "name": "office_get_state",
            "title": "Get Virtual Office State",
            "description": "Fetch fresh live telemetry for the Virtual Agent Office (project phase, tasks, audit stream, and metrics).",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "workspace_path": {"type": "string"},
                },
            },
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_run_doctor",
            "title": "Run Harness Doctor",
            "description": "Run the IT Engine Lab validate.py self-check and return pass/warn/fail diagnostics.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "workspace_path": {"type": "string"},
                },
            },
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
        {
            "name": "office_run_gate_check",
            "title": "Verify Protocol Gates G1-G7",
            "description": "Validate G1-G7 protocol artifacts, test logs, and LESSONS evidence cleanly.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "workspace_path": {"type": "string"},
                },
            },
            "_meta": {"ui": {"visibility": ["model", "app"]}},
        },
    ]


def handle_tool_call(name: str, args: dict[str, Any]) -> dict[str, Any]:
    ws_arg = str(args.get("workspace_path") or "").strip() or None
    project_root, harness_root = find_roots(ws_arg)

    if name in ("open_virtual_office", "office_get_state"):
        state = collect_office_state(project_root, harness_root)
        proj = state["project"]
        m = state["metrics"]
        summary = (
            f"IT Engine Office v5.6.0 ({state['mode']} mode) | Workspace: {state['workspace']} | "
            f"Project: {proj.get('display_name', proj['name'])} (phase {proj['phase']}/7, status={proj['phase_status']}) | "
            f"Skills: {m['skills_count']}, Subagents: {m['subagents_count']}, Guardrails: {m['policy_total']}"
        )
        res: dict[str, Any] = {
            "content": [{"type": "text", "text": summary}],
            "structuredContent": state,
        }
        if name == "open_virtual_office":
            res["_meta"] = {"ui": {"resourceUri": APP_URI}}
        return res

    if name == "office_run_doctor":
        candidates = [
            project_root / ".agents" / "skills" / "harness-doctor" / "scripts" / "validate.py",
            harness_root / "skills" / "harness-doctor" / "scripts" / "validate.py",
            harness_root / ".agents" / "skills" / "harness-doctor" / "scripts" / "validate.py",
        ]
        val_script = next((p for p in candidates if p.is_file()), None)
        if val_script is None:
            return {
                "isError": True,
                "content": [{"type": "text", "text": "validate.py not found in workspace or plugin."}],
            }
        target = harness_root if (harness_root / "plugin.json").is_file() and not (project_root / ".agents").is_dir() else project_root
        proc = subprocess.run(
            [sys.executable, str(val_script), str(target)],
            capture_output=True,
            text=True,
            timeout=25,
        )
        out = (proc.stdout + "\n" + proc.stderr).strip()
        return {
            "content": [{"type": "text", "text": out}],
            "structuredContent": {"returncode": proc.returncode, "output": out, "target": str(target)},
            "isError": proc.returncode != 0,
        }

    if name == "office_run_gate_check":
        report = evaluate_gates(project_root)
        summary = f"Gate Check ({report['project']}): {report['passed']} PASS, {report['failed']} FAIL"
        return {
            "content": [{"type": "text", "text": summary}],
            "structuredContent": report,
        }

    return {
        "isError": True,
        "content": [{"type": "text", "text": f"Unknown tool: {name}"}],
    }


def dispatch(req: dict[str, Any]) -> dict[str, Any] | None:
    req_id = req.get("id")
    method = str(req.get("method") or "")
    params = req.get("params") or {}

    if req_id is None:
        return None

    if method == "initialize":
        proto = str(params.get("protocolVersion") or "2025-03-26")
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": proto,
                "capabilities": {"tools": {}, "resources": {}},
                "serverInfo": SERVER_INFO,
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": tools_definition()}}

    if method == "tools/call":
        name = str(params.get("name") or "")
        args = params.get("arguments") or {}
        try:
            result = handle_tool_call(name, args)
        except Exception as exc:
            result = {"isError": True, "content": [{"type": "text", "text": f"Tool error: {exc}"}]}
        return {"jsonrpc": "2.0", "id": req_id, "result": result}

    if method == "resources/list":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "resources": [
                    {
                        "uri": APP_URI,
                        "name": "IT Engine Lab Virtual Office",
                        "description": "Interactive Virtual Office UI for IT Engine Lab agents, 7-phase pipeline, and security guardrails.",
                        "mimeType": "text/html;profile=mcp-app",
                    }
                ]
            },
        }

    if method == "resources/read":
        uri = str(params.get("uri") or "")
        if uri != APP_URI:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": f"Unknown resource URI: {uri}"},
            }
        env_ws = os.environ.get("ANTIGRAVITY_WORKSPACE", "").strip()
        ws_arg = None if env_ws in ("", ".") else env_ws
        html, _ = render_office_html(ws_arg)
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "contents": [
                    {
                        "uri": APP_URI,
                        "mimeType": "text/html;profile=mcp-app",
                        "text": html,
                        "_meta": {
                            "ui": {
                                "prefersBorder": False,
                                "csp": {"resourceDomains": ["https://www.gstatic.com"]},
                            }
                        },
                    }
                ]
            },
        }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def main() -> int:
    bad_reads = 0
    while True:
        try:
            msg = read_message()
            bad_reads = 0
        except (EOFError, BrokenPipeError, OSError):
            break
        except Exception as exc:
            bad_reads += 1
            sys.stderr.write(f"MCP read error: {exc}\n")
            sys.stderr.flush()
            if bad_reads > 5:
                break
            continue
        if msg is None:
            break
        resp = dispatch(msg)
        if resp is not None:
            try:
                write_message(resp)
            except (BrokenPipeError, OSError):
                break
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""IT Engine Lab — Pure stdlib MCP App Server for the Virtual Agent Office.

Supports stdio JSON-RPC 2.0 (both newline-delimited MCP stdio and Content-Length framing)
and Antigravity MCP Apps (SEP-1865 + aux_pane / global entrypoints).

Thin protocol/framing layer delegating:
  - tool schemas to `office_mcp_schema.py`
  - business operations to `office_mcp_handlers.py` (shared with `office_http_server.py`)
"""

from __future__ import annotations

import json
import os
import sys
import threading
from pathlib import Path
from typing import Any, BinaryIO


SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

try:
    from harness_meta import HARNESS_VERSION
    from office_mcp_handlers import (
        ALLOWED_ARTIFACTS,
        copy_text_to_os_clipboard,
        execute_office_operation,
        export_office_report,
        read_whitelisted_artifact,
        run_office_doctor,
        run_office_guard_test,
        switch_office_project,
    )
    from office_mcp_schema import (
        APP_URI,
        _COMPACT_DEFAULTS,
        _COMPACT_MAP,
        _compact_tools_definition,
        is_compact_mcp_mode,
        tools_definition,
    )
    from render_office_snapshot import render_office_html
except ImportError:
    from .harness_meta import HARNESS_VERSION
    from .office_mcp_handlers import (
        ALLOWED_ARTIFACTS,
        copy_text_to_os_clipboard,
        execute_office_operation,
        export_office_report,
        read_whitelisted_artifact,
        run_office_doctor,
        run_office_guard_test,
        switch_office_project,
    )
    from .office_mcp_schema import (
        APP_URI,
        _COMPACT_DEFAULTS,
        _COMPACT_MAP,
        _compact_tools_definition,
        is_compact_mcp_mode,
        tools_definition,
    )
    from .render_office_snapshot import render_office_html


SERVER_INFO = {"name": "it-engine-lab-office", "version": HARNESS_VERSION}
FRAMING_MODE: str | None = None  # Legacy module mirror ("line" or "cl")


class McpStdioTransport:
    """Thread-safe, per-session stdio transport encapsulating MCP framing state."""

    def __init__(self, stdin: BinaryIO | None = None, stdout: BinaryIO | None = None) -> None:
        self._stdin = stdin
        self._stdout = stdout
        self._lock = threading.Lock()
        self.framing_mode: str | None = None

    def _in_stream(self) -> BinaryIO:
        return self._stdin if self._stdin is not None else sys.stdin.buffer

    def _out_stream(self) -> BinaryIO:
        return self._stdout if self._stdout is not None else sys.stdout.buffer

    def read_message(self) -> dict[str, Any] | None:
        stdin = self._in_stream()
        while True:
            first_line = stdin.readline()
            if not first_line:
                return None
            stripped = first_line.strip()
            if not stripped:
                continue
            if stripped.lower().startswith(b"content-length:"):
                with self._lock:
                    self.framing_mode = "cl"
                length = int(stripped.split(b":", 1)[1].strip())
                while True:
                    hdr = stdin.readline()
                    if not hdr or hdr in (b"\r\n", b"\n"):
                        break
                    if hdr.lower().startswith(b"content-length:"):
                        length = int(hdr.split(b":", 1)[1].strip())
                body = stdin.read(length)
                return json.loads(body.decode("utf-8"))
            with self._lock:
                if self.framing_mode is None:
                    self.framing_mode = "line"
            return json.loads(stripped.decode("utf-8"))

    def write_message(self, obj: dict[str, Any]) -> None:
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        with self._lock:
            mode = self.framing_mode
            stdout = self._out_stream()
            if mode == "cl":
                header = f"Content-Length: {len(raw)}\r\n\r\n".encode("ascii")
                stdout.write(header + raw)
            else:
                stdout.write(raw + b"\n")
            stdout.flush()


_DEFAULT_TRANSPORT = McpStdioTransport()


def read_message() -> dict[str, Any] | None:
    """Compatibility wrapper reading from the default stdio transport."""
    global FRAMING_MODE
    msg = _DEFAULT_TRANSPORT.read_message()
    FRAMING_MODE = _DEFAULT_TRANSPORT.framing_mode
    return msg


def write_message(obj: dict[str, Any]) -> None:
    """Compatibility wrapper writing to the default stdio transport."""
    if FRAMING_MODE is not None and _DEFAULT_TRANSPORT.framing_mode is None:
        _DEFAULT_TRANSPORT.framing_mode = FRAMING_MODE
    _DEFAULT_TRANSPORT.write_message(obj)


def handle_tool_call(name: str, args: dict[str, Any]) -> dict[str, Any]:
    """Unwrap compact dispatcher (if used) and delegate to shared Office handlers."""
    if name in _COMPACT_MAP:
        ops_map = _COMPACT_MAP[name]
        op = str(args.get("op") or _COMPACT_DEFAULTS[name]).strip()
        target_name = ops_map.get(op)
        if not target_name:
            return {
                "isError": True,
                "content": [
                    {
                        "type": "text",
                        "text": f"Unknown op '{op}' for {name}. Valid ops: {', '.join(sorted(ops_map))}",
                    }
                ],
            }
        inner_args = {k: v for k, v in args.items() if k != "op"}
        name = target_name
        args = inner_args

    op_res = execute_office_operation(name, args, default_include_ollama=True)
    if not op_res.get("known"):
        return {
            "isError": True,
            "content": [{"type": "text", "text": str(op_res.get("summary") or f"Unknown tool: {name}")}],
        }

    envelope: dict[str, Any] = {
        "content": [{"type": "text", "text": str(op_res.get("summary") or "")}],
        "structuredContent": op_res["data"],
    }
    if op_res.get("is_error"):
        envelope["isError"] = True
    elif name in (
        "office_select_workspace",
        "office_run_doctor",
        "office_copy_text",
        "office_switch_project",
        "office_export_report",
        "office_set_mode",
        "office_set_hook_profile",
        "office_checkpoint",
        "office_manage_instincts",
        "office_detect_runtimes",
        "office_run_squad",
        "office_set_company",
    ):
        envelope["isError"] = False
    if op_res.get("meta") is not None:
        envelope["_meta"] = op_res["meta"]
    return envelope


def dispatch(req: dict[str, Any]) -> dict[str, Any] | None:
    if not isinstance(req, dict):
        return {
            "jsonrpc": "2.0",
            "id": None,
            "error": {"code": -32600, "message": "Invalid Request: expected JSON object"},
        }
    req_id = req.get("id")
    if req_id is None:
        return None

    method = req.get("method")
    if not isinstance(method, str) or not method:
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32600, "message": "Invalid Request: method must be a non-empty string"},
        }

    has_params = "params" in req
    raw_params = req.get("params")

    if method == "initialize":
        if has_params and raw_params is not None and not isinstance(raw_params, dict):
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": "Invalid params: expected JSON object"},
            }
        params = raw_params if isinstance(raw_params, dict) else {}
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
        if has_params and raw_params is not None and not isinstance(raw_params, dict):
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": "Invalid params: expected JSON object"},
            }
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "tools/list":
        if has_params and raw_params is not None and not isinstance(raw_params, dict):
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": "Invalid params: expected JSON object"},
            }
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": tools_definition()}}

    if method == "tools/call":
        if not isinstance(raw_params, dict):
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": "Invalid params: expected JSON object for tools/call"},
            }
        raw_name = raw_params.get("name")
        if not isinstance(raw_name, str) or not raw_name.strip():
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": "Invalid params: 'name' must be a non-empty string"},
            }
        if "arguments" in raw_params:
            raw_args = raw_params["arguments"]
            if not isinstance(raw_args, dict):
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32602, "message": "Invalid params: 'arguments' must be a JSON object"},
                }
            args = raw_args
        else:
            args = {}
        try:
            result = handle_tool_call(raw_name, args)
        except Exception as exc:
            sys.stderr.write(f"MCP tool error ({raw_name}): {type(exc).__name__}\n")
            sys.stderr.flush()
            result = {"isError": True, "content": [{"type": "text", "text": f"Tool error: {exc}"}]}
        return {"jsonrpc": "2.0", "id": req_id, "result": result}

    if method == "resources/list":
        if has_params and raw_params is not None and not isinstance(raw_params, dict):
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": "Invalid params: expected JSON object"},
            }
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "resources": [
                    {
                        "uri": APP_URI,
                        "name": "IT Engine Lab Virtual Office",
                        "description": "Interactive Virtual Office Control Center UI for IT Engine Lab agents, 7-phase pipeline, and security guardrails.",
                        "mimeType": "text/html;profile=mcp-app",
                    }
                ]
            },
        }

    if method == "resources/read":
        if not isinstance(raw_params, dict):
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": "Invalid params: expected JSON object for resources/read"},
            }
        raw_uri = raw_params.get("uri")
        if not isinstance(raw_uri, str) or not raw_uri.strip():
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": "Invalid params: 'uri' must be a non-empty string"},
            }
        uri = raw_uri
        if uri != APP_URI:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": f"Unknown resource URI: {uri}"},
            }
        env_ws = os.environ.get("ANTIGRAVITY_WORKSPACE", "").strip()
        ws_arg = None if env_ws in ("", ".") else env_ws
        try:
            html, _ = render_office_html(ws_arg, follow_active=(ws_arg is None))
        except Exception as exc:
            sys.stderr.write(f"MCP resource render error ({uri}): {type(exc).__name__}\n")
            sys.stderr.flush()
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32603, "message": "Internal error rendering Virtual Office resource"},
            }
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
    transport = McpStdioTransport()
    bad_reads = 0
    while True:
        try:
            msg = transport.read_message()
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
        try:
            resp = dispatch(msg)
        except Exception as exc:
            sys.stderr.write(f"MCP dispatch error: {type(exc).__name__}\n")
            sys.stderr.flush()
            resp = (
                {
                    "jsonrpc": "2.0",
                    "id": msg.get("id"),
                    "error": {"code": -32603, "message": "Internal server error"},
                }
                if isinstance(msg, dict) and msg.get("id") is not None
                else None
            )
        if resp is not None:
            transport.write_message(resp)
    return 0


__all__ = [
    "APP_URI",
    "SERVER_INFO",
    "FRAMING_MODE",
    "ALLOWED_ARTIFACTS",
    "McpStdioTransport",
    "is_compact_mcp_mode",
    "tools_definition",
    "copy_text_to_os_clipboard",
    "run_office_doctor",
    "run_office_guard_test",
    "read_whitelisted_artifact",
    "switch_office_project",
    "export_office_report",
    "execute_office_operation",
    "read_message",
    "write_message",
    "handle_tool_call",
    "dispatch",
    "main",
]


if __name__ == "__main__":
    raise SystemExit(main())

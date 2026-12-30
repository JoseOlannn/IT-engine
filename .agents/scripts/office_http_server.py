#!/usr/bin/env python3
"""IT Engine Lab — Virtual Office HTTP Transport Server (`office --serve`).

Thin transport layer: route mapping and server lifecycle only. All business
logic delegates directly to `office_mcp_handlers.execute_office_operation()`.
Zero imports of `office_mcp_server` or `harness_cli`.
"""

from __future__ import annotations

import json
import socket
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlparse, urlsplit

try:
    from harness_meta import HARNESS_VERSION
    from office_mcp_handlers import execute_office_operation
    from render_office_snapshot import find_roots, render_office_html
except ImportError:
    from .harness_meta import HARNESS_VERSION
    from .office_mcp_handlers import execute_office_operation
    from .render_office_snapshot import find_roots, render_office_html


MAX_HTTP_BODY_BYTES = 65536
_LOOPBACK_HOSTS: frozenset[str] = frozenset({"127.0.0.1", "localhost", "::1"})


def _is_allowed_host(host_header: str | None, server_port: int) -> bool:
    """Validate Host header strictly against loopback hostnames and the bound port."""
    if not host_header:
        return False
    raw = host_header.strip()
    if not raw or any(ch in raw for ch in (" ", "\t", "\r", "\n", "@", "/", "?", "#")):
        return False
    try:
        parsed = urlsplit(f"http://{raw}")
        port = parsed.port
    except ValueError:
        return False
    if parsed.hostname is None or parsed.hostname.lower() not in _LOOPBACK_HOSTS:
        return False
    if parsed.username is not None or parsed.password is not None:
        return False
    if parsed.path or parsed.query or parsed.fragment:
        return False
    if port is not None and port != int(server_port):
        return False
    return True


def _is_allowed_origin(origin_header: str | None, server_port: int) -> bool:
    """Validate Origin strictly (rejects external, null, spoofed substrings, wrong port/scheme)."""
    if origin_header is None:
        return True
    raw = origin_header.strip()
    if not raw or raw.lower() == "null":
        return False
    try:
        parsed = urlsplit(raw)
        port = parsed.port
    except ValueError:
        return False
    scheme = parsed.scheme.lower()
    if scheme not in ("http", "https"):
        return False
    if parsed.hostname is None or parsed.hostname.lower() not in _LOOPBACK_HOSTS:
        return False
    if parsed.username is not None or parsed.password is not None:
        return False
    if parsed.path or parsed.query or parsed.fragment:
        return False
    eff_port = port if port is not None else (443 if scheme == "https" else 80)
    return eff_port == int(server_port)


def _is_json_content_type(ct_header: str | None) -> bool:
    """Require application/json media type (allowing parameters such as charset=utf-8)."""
    if not ct_header:
        return False
    media_type = ct_header.split(";", 1)[0].strip().lower()
    return media_type == "application/json"


_GET_ROUTES: dict[str, str] = {
    "/api/state": "office_get_state",
    "/api/gates": "office_run_gate_check",
    "/api/doctor": "office_run_doctor",
    "/api/token-audit": "office_token_audit",
    "/api/artifact": "office_read_artifact",
    "/api/audit": "office_run_audit",
    "/api/runtimes": "office_detect_runtimes",
    "/api/universal/diagnose": "office_universal_diagnose",
    "/api/v9/status": "office_v9_status",
}

_POST_ROUTES: dict[str, str] = {
    "/api/handoff": "office_generate_handoff",
    "/api/guard": "office_test_guard",
    "/api/copy": "office_copy_text",
    "/api/project/switch": "office_switch_project",
    "/api/workspace/select": "office_select_workspace",
    "/api/report": "office_export_report",
    "/api/audit": "office_run_audit",
    "/api/mode": "office_set_mode",
    "/api/squad": "office_run_squad",
    "/api/run-action": "office_run_action",
    "/api/squad-export": "office_export_squad_deliverable",
    "/api/company": "office_set_company",
    "/api/hook-profile": "office_set_hook_profile",
    "/api/checkpoint": "office_checkpoint",
    "/api/instincts": "office_manage_instincts",
    "/api/universal/config": "office_set_universal_config",
    "/api/universal/workflow": "office_orchestrate_workflow",
    "/api/v9/plan": "office_v9_plan",
    "/api/v9/verify": "office_v9_verify",
}


class ReusableThreadingHTTPServer(ThreadingHTTPServer):
    """Threading HTTP server with SO_REUSEADDR and daemon worker threads for clean shutdown."""

    allow_reuse_address = True
    daemon_threads = True


def create_office_http_server(
    workspace: str | None = None,
    *,
    host: str = "127.0.0.1",
    port: int = 8765,
    compact: bool = False,
) -> ReusableThreadingHTTPServer:
    """Create a configured Virtual Office HTTP server backed by shared Office handlers."""

    class OfficeHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *msg_args: Any) -> None:
            return

        def _send_json(self, code: int, obj: Any) -> None:
            payload = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(payload)))
            if code >= 400:
                self.send_header("Connection", "close")
                self.close_connection = True
            self.end_headers()
            self.wfile.write(payload)
            self.wfile.flush()
            if code >= 400 and not getattr(self, "_body_consumed", False):
                raw_cl = (self.headers.get("Content-Length") or "").strip()
                to_drain = min(int(raw_cl), 262144) if raw_cl.isdigit() else 0
                if to_drain > 0:
                    try:
                        self.connection.shutdown(socket.SHUT_WR)
                    except OSError:
                        pass
                    prev_to = None
                    try:
                        prev_to = self.connection.gettimeout()
                        self.connection.settimeout(0.5)
                        rem = to_drain
                        _read_fn = getattr(self.rfile, "read1", self.rfile.read)
                        while rem > 0:
                            chunk = _read_fn(min(rem, 8192))
                            if not chunk:
                                break
                            rem -= len(chunk)
                    except OSError:
                        pass
                    finally:
                        try:
                            self.connection.settimeout(prev_to)
                        except OSError:
                            pass

        def _read_json_body(self) -> tuple[dict[str, Any] | None, int, str]:
            raw_hdr = self.headers.get("Content-Length")
            if raw_hdr is None or not raw_hdr.strip():
                raw_len = 0
            else:
                cl_str = raw_hdr.strip()
                if not cl_str.isdigit():
                    return None, 400, "Invalid Content-Length header"
                raw_len = int(cl_str)
            if raw_len > MAX_HTTP_BODY_BYTES:
                return None, 413, f"Request body exceeds {MAX_HTTP_BODY_BYTES} bytes"
            if raw_len == 0:
                self._body_consumed = True
                return {}, 200, ""
            raw_bytes = self.rfile.read(raw_len)
            self._body_consumed = True
            if len(raw_bytes) < raw_len:
                return None, 400, "Incomplete request body"
            try:
                data = json.loads(raw_bytes.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                return None, 400, "Invalid JSON object body"
            if not isinstance(data, dict):
                return None, 400, "JSON body must be an object"
            return data, 200, ""

        def _validate_request_origin(self) -> tuple[bool, str]:
            srv_port = int(getattr(self.server, "server_port", 0))
            if not _is_allowed_host(self.headers.get("Host"), srv_port):
                return False, "Forbidden Host header"
            if not _is_allowed_origin(self.headers.get("Origin"), srv_port):
                return False, "Forbidden Origin header"
            return True, ""

        def do_GET(self) -> None:  # noqa: N802
            ok_req, err_msg = self._validate_request_origin()
            if not ok_req:
                self._send_json(403, {"ok": False, "error": err_msg})
                return
            req_ws, req_hr = find_roots(workspace, follow_active=(workspace is None))
            parsed = urlparse(self.path)
            req_path = parsed.path
            op_name = _GET_ROUTES.get(req_path)
            if op_name is not None:
                op_args: dict[str, Any] = {}
                if req_path == "/api/artifact":
                    qs = parse_qs(parsed.query)
                    op_args["name"] = (qs.get("name") or [""])[0]
                res = execute_office_operation(
                    op_name,
                    op_args,
                    project_root=req_ws,
                    harness_root=req_hr,
                    default_include_ollama=False,
                )
                self._send_json(int(res["http_status"]), res["data"])
                return

            html, _ = render_office_html(workspace, compact=compact, follow_active=(workspace is None))
            body = html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self) -> None:  # noqa: N802
            self._body_consumed = False
            ok_req, err_msg = self._validate_request_origin()
            if not ok_req:
                self._send_json(403, {"ok": False, "error": err_msg})
                return
            req_path = urlparse(self.path).path
            op_name = _POST_ROUTES.get(req_path)
            if op_name is None:
                self._send_json(404, {"ok": False, "error": f"Unknown endpoint: {req_path}"})
                return
            if not _is_json_content_type(self.headers.get("Content-Type")):
                self._send_json(415, {"ok": False, "error": "Unsupported Media Type: expected application/json"})
                return
            body, body_status, body_err = self._read_json_body()
            if body is None:
                self._send_json(body_status, {"ok": False, "error": body_err})
                return
            req_ws, req_hr = find_roots(workspace, follow_active=(workspace is None))
            res = execute_office_operation(
                op_name,
                body,
                project_root=req_ws,
                harness_root=req_hr,
                default_include_ollama=False,
            )
            self._send_json(int(res["http_status"]), res["data"])

    return ReusableThreadingHTTPServer((host, int(port)), OfficeHandler)


def _can_open_browser(env: dict[str, str] | None = None, sys_platform: str | None = None) -> bool:
    """Return False on headless Linux sessions (no DISPLAY / WAYLAND_DISPLAY)."""
    import os
    import sys

    plat = str(sys.platform if sys_platform is None else sys_platform).lower()
    if not plat.startswith("linux"):
        return True
    e = os.environ if env is None else env
    return bool(str(e.get("DISPLAY") or "").strip() or str(e.get("WAYLAND_DISPLAY") or "").strip())


def serve_office_http(
    workspace: str | None = None,
    *,
    port: int = 8765,
    compact: bool = False,
    open_browser: bool = False,
) -> int:
    """Serve the live Virtual Office HTTP Control Center until interrupted."""
    server = create_office_http_server(workspace, port=port, compact=compact)
    url = f"http://127.0.0.1:{int(port)}/"
    print(f"Serving Live 3D Virtual Office v{HARNESS_VERSION} @ {url} (polling /api/state every 1.5s) [Ctrl+C to stop]")
    if open_browser:
        if _can_open_browser():
            webbrowser.open(url)
        else:
            print(f"Headless environment detected — open manually: {url}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped Virtual Office server.")
    finally:
        server.server_close()
    return 0

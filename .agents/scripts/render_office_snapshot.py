#!/usr/bin/env python3
"""Render a self-contained HTML snapshot of the IT Engine Lab Virtual Agent Office."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from office_data import collect_office_state  # noqa: E402
from routing_engine import read_newest_active_workspace, read_pinned_office_workspace  # noqa: E402


def read_active_workspace_pointer() -> Path | None:
    return read_newest_active_workspace()


def find_roots(workspace_arg: str | None = None, follow_active: bool = False) -> tuple[Path, Path]:
    # Locate harness_root (either repo root or plugin root)
    harness_root = SCRIPT_DIR.parent.resolve()
    if harness_root.name == ".agents":
        harness_root = harness_root.parent.resolve()

    if workspace_arg and Path(workspace_arg).is_dir():
        return Path(workspace_arg).resolve(), harness_root

    if follow_active:
        pinned_ws = read_pinned_office_workspace()
        if pinned_ws is not None:
            return pinned_ws, harness_root
        ptr_live = read_active_workspace_pointer()
        if ptr_live is not None:
            return ptr_live, harness_root

    env_ws = os.environ.get("ANTIGRAVITY_WORKSPACE", "").strip()
    if env_ws and env_ws != "." and Path(env_ws).is_dir():
        return Path(env_ws).resolve(), harness_root

    cwd = Path.cwd().resolve()
    is_plugin_dir = (cwd / "plugin.json").is_file()
    if not is_plugin_dir and ((cwd / ".agents").is_dir() or (cwd / "harness").is_dir() or (cwd / ".git").exists()):
        return cwd, harness_root

    ptr_ws = read_active_workspace_pointer()
    if ptr_ws is not None:
        return ptr_ws, harness_root

    if (harness_root / "AGENTS.md").is_file() and not (harness_root / "plugin.json").is_file():
        return harness_root, harness_root
    return cwd, harness_root


def find_office_dir(harness_root: Path) -> Path:
    candidates = [
        harness_root / "assets" / "office",
        harness_root / ".agents" / "assets" / "office",
        SCRIPT_DIR.parent / "assets" / "office",
    ]
    for c in candidates:
        if (c / "index.html").is_file():
            return c
    raise FileNotFoundError(f"Modular assets/office/ directory not found in {[str(c) for c in candidates]}")


def _read_part(office_dir: Path, rel_path: str) -> str:
    p = office_dir / rel_path
    return p.read_text(encoding="utf-8") if p.is_file() else ""


def bundle_office_template(harness_root: Path) -> str:
    """Compile modular assets/office components, styles, and JS in memory (zero monolith HTML)."""
    office_dir = find_office_dir(harness_root)
    html = _read_part(office_dir, "index.html")
    html = (
        html.replace("<!--__PARTIAL_TOPBAR__-->", _read_part(office_dir, "components/topbar.html"))
        .replace("<!--__PARTIAL_STAGE__-->", _read_part(office_dir, "components/stage.html"))
        .replace("<!--__PARTIAL_INSPECTOR__-->", _read_part(office_dir, "components/inspector.html"))
    )
    css_parts = [_read_part(office_dir, rel) for rel in ("styles/base.css", "styles/panels.css")]
    css_txt = "\n".join(part for part in css_parts if part.strip())

    core_order = [
        "js/config.js",
        "js/roster.js",
        "js/state.js",
        "js/mcp-bridge.js",
        "js/life.js",
        "js/renderer-details.js",
        "js/renderer-world.js",
        "js/renderer-agents.js",
        "js/ui-finops.js",
        "js/ui-actions.js",
        "js/ui-panels.js",
        "js/ui-flow.js",
    ]
    js_dir = office_dir / "js"
    extras = (
        [f"js/{p.name}" for p in sorted(js_dir.glob("*.js")) if f"js/{p.name}" not in core_order and p.name != "main.js"]
        if js_dir.is_dir()
        else []
    )
    js_order = (*core_order, *extras, "js/main.js")
    js_parts: list[str] = []
    for rel_js in js_order:
        content = _read_part(office_dir, rel_js)
        if content.strip():
            js_parts.append(f"// === {rel_js} ===\n{content}")

    return html.replace("/*__OFFICE_CSS__*/", css_txt).replace("/*__OFFICE_JS__*/", "\n".join(js_parts))


def render_office_html(
    workspace_arg: str | None = None,
    compact: bool = False,
    follow_active: bool = False,
) -> tuple[str, dict]:
    project_root, harness_root = find_roots(workspace_arg, follow_active=follow_active)
    state = collect_office_state(project_root, harness_root)
    tpl = bundle_office_template(harness_root)
    embed_state = state
    if compact:
        embed_state = {
            "generated_at": state["generated_at"],
            "workspace": state["workspace"],
            "mode": state["mode"],
            "project": state["project"],
            "live": state.get("live", {}),
            "artifacts": state["artifacts"],
            "tasks": state["tasks"],
            "metrics": state["metrics"],
            "finops": state.get("finops", {}),
            "health": state.get("health", {}),
            "audit": state.get("audit", [])[:10],
            "activity_feed": state.get("activity_feed", [])[:15],
            "policy_rules": state.get("policy_rules", [])[:20],
            "dispatches": {s["id"]: s.get("dispatches", 0) for s in state.get("staff", [])},
            "staff_activity": {
                s["id"]: {
                    "dispatches": s.get("dispatches", 0),
                    "last_action": s.get("last_action", ""),
                    "last_model": s.get("last_model", ""),
                    "last_effort": s.get("last_effort", ""),
                    "recent_actions": s.get("recent_actions", [])[:4],
                }
                for s in state.get("staff", [])
            },
        }
    payload = json.dumps(embed_state, ensure_ascii=False).replace("</", "<\\/")
    marker = "/*__OFFICE_STATE_JSON__*/ {}"
    if marker in tpl:
        html = tpl.replace(marker, payload, 1)
    else:
        html = tpl.replace("/*__OFFICE_STATE_JSON__*/", payload, 1)
    return html, state


def main() -> int:
    parser = argparse.ArgumentParser(description="Render IT Engine Lab Virtual Office HTML")
    parser.add_argument("--workspace", help="Target project/workspace path")
    parser.add_argument("--out", required=True, help="Output HTML file path")
    parser.add_argument("--compact", action="store_true", help="Omit redundant defaults to keep output compact")
    args = parser.parse_args()

    html, state = render_office_html(args.workspace, compact=args.compact)
    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8", newline="\n")
    print(f"Rendered Virtual Office ({len(html.encode('utf-8'))} bytes) -> {out_path} [project={state['project']['slug']}]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

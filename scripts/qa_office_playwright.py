#!/usr/bin/env python3
"""Optional Playwright visual QA harness for IT Engine Lab Virtual Office (1280x720 + 720x640)."""

from __future__ import annotations

import argparse
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _wait_ready(url: str, timeout_s: float = 12.0) -> bool:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with opener.open(url + "/api/state", timeout=2) as r:
                if r.status == 200:
                    return True
        except Exception:
            time.sleep(0.25)
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description="Optional Playwright visual QA for IT Engine Office")
    parser.add_argument("--port", type=int, default=0, help="Port to bind temporary --serve (0 = auto)")
    parser.add_argument("--optional", action="store_true", help="Exit 0 gracefully if playwright is not installed")
    parser.add_argument("--screenshots-dir", metavar="DIR", help="Optional directory to save desktop/narrow PNG screenshots")
    args = parser.parse_args()

    try:
        from playwright.sync_api import sync_playwright  # type: ignore[import-not-found]
    except Exception:
        msg = "Playwright is not installed. Optional install: pip install playwright && playwright install chromium"
        if args.optional:
            print(f"SKIP Playwright QA (--optional): {msg}")
            return 0
        print(f"ERROR: {msg}", file=sys.stderr)
        return 1

    port = args.port or _free_port()
    base_url = f"http://127.0.0.1:{port}"
    cli = ROOT / "scripts" / "harness_cli.py"
    env = {**os.environ, "PYTHONUNBUFFERED": "1"}
    proc = subprocess.Popen(
        [sys.executable, str(cli), "office", "--serve", "--port", str(port)],
        cwd=str(ROOT),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        env=env,
    )
    try:
        if not _wait_ready(base_url):
            print("ERROR: Office --serve failed to become ready in time", file=sys.stderr)
            return 1

        out_dir = Path(args.screenshots_dir).resolve() if args.screenshots_dir else None
        if out_dir:
            out_dir.mkdir(parents=True, exist_ok=True)

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            for label, vw, vh in (("desktop", 1280, 720), ("narrow_aux", 720, 640)):
                page = browser.new_page(viewport={"width": vw, "height": vh})
                errors: list[str] = []
                page.on("pageerror", lambda err: errors.append(str(err)))
                page.goto(base_url, wait_until="networkidle")
                page.wait_for_selector("#canvas")
                overflow = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 1")
                if overflow:
                    raise AssertionError(f"{label} ({vw}x{vh}) has horizontal overflow")
                for tab in ("finops", "guardrail", "overview"):
                    page.click(f'.ins-tab[data-tab="{tab}"]')
                page.click("#btn-view")
                page.wait_for_selector("#flow-view:not(.hidden)")
                page.click("#btn-view")
                if out_dir:
                    page.screenshot(path=str(out_dir / f"office_{label}.png"))
                if errors:
                    raise AssertionError(f"{label} page errors: {errors}")
                page.close()
            browser.close()
        print(f"PASS Playwright visual QA verified desktop (1280x720) & narrow aux_pane (720x640) @ {base_url}")
        return 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    raise SystemExit(main())

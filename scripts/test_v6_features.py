#!/usr/bin/env python3
"""IT Engine Lab — Automated Test Suite for v6.0.0 Features.

Covers:
  - harness_meta.py SSOT (version, profiles, drift check + --fix preserving disabled state)
  - harness_secrets.py unified patterns (Stripe/HF/npm/PyPI/SendGrid across PreInvocation, G4, pre-commit)
  - 4 new Virtual Office MCP tools (office_token_audit, office_generate_handoff, office_test_guard, office_read_artifact)
    + path-traversal rejection
  - Live HTTP --serve Control Center endpoints (/api/doctor, /api/token-audit, /api/handoff, /api/guard, /api/artifact)
  - Extended exec-test filter (uv run pytest, vitest, playwright test, bun test, install_antigravity --test) + saved_bytes audit + ASCII-safe JSONL
  - CLI projects [--switch], pyproject.toml, .vscode/tasks.json v6 tasks, CHANGELOG.md & 19-file Office hygiene
"""

from __future__ import annotations

import base64
import http.client
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable


ROOT = Path(__file__).resolve().parent.parent


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _http_req(port: int, path: str, method: str = "GET", body: dict | None = None) -> tuple[int, dict]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        data = json.dumps(body).encode("utf-8") if body is not None else None
        headers = {"Content-Type": "application/json"} if data is not None else {}
        conn.request(method, path, body=data, headers=headers)
        resp = conn.getresponse()
        raw = resp.read().decode("utf-8", errors="replace")
        try:
            payload = json.loads(raw) if raw.strip() else {}
        except Exception:
            payload = {"raw": raw[:200]}
        return resp.status, payload
    finally:
        conn.close()


def run_v6_checks(check: Callable[[str, bool, str], None]) -> None:
    if str(ROOT / "scripts") not in sys.path:
        sys.path.insert(0, str(ROOT / "scripts"))
    import harness_gates  # noqa: E402
    import harness_meta  # noqa: E402
    import harness_secrets  # noqa: E402

    cli = ROOT / "scripts" / "harness_cli.py"
    ws_hook = ROOT / ".agents" / "scripts" / "agy_hooks.py"
    mcp_srv = ROOT / "scripts" / "office_mcp_server.py"

    # 1. SSOT metadata & drift detection + --fix preserving disabled state
    with tempfile.TemporaryDirectory() as tmp_dr:
        fake_global = Path(tmp_dr) / "global-plugin"
        fake_global.mkdir(parents=True)
        (fake_global / "plugin.json").write_text(
            json.dumps({"name": "it-engine-lab", "version": "5.5.0", "disabled": True}),
            encoding="utf-8",
        )
        p_dr1 = subprocess.run(
            [sys.executable, str(cli), "drift", "--workspace", str(ROOT), "--global-plugin-dir", str(fake_global), "--json"],
            capture_output=True, text=True, timeout=20,
        )
        dr1 = json.loads(p_dr1.stdout) if p_dr1.stdout.strip() else {}
        p_dr2 = subprocess.run(
            [sys.executable, str(cli), "drift", "--fix", "--workspace", str(ROOT), "--global-plugin-dir", str(fake_global), "--json"],
            capture_output=True, text=True, timeout=25,
        )
        dr2 = json.loads(p_dr2.stdout) if p_dr2.stdout.strip() else {}
        g_meta_after = harness_meta.read_plugin_meta(fake_global)
        check(
            "v6.0.0 harness_meta SSOT & CLI drift --fix repairs stale plugin preserving disabled flag",
            harness_meta.HARNESS_VERSION == "6.1.0"
            and p_dr1.returncode == 1 and dr1.get("drift_count", 0) >= 1
            and p_dr2.returncode == 0 and dr2.get("ok") is True
            and g_meta_after["version"] == "6.1.0" and g_meta_after["disabled"] is True,
            f"rc1={p_dr1.returncode} rc2={p_dr2.returncode} after={g_meta_after}",
        )

    # 2. Unified secret engine (Stripe/HF/npm/PyPI/SendGrid) across module, PreInvocation & Gate G4
    fake_stripe = "sk_" + "live_" + "1234567890abcdef1234"
    fake_hf = "hf_" + "abcdefghijklmnopqrstuvwxyz12"
    fake_npm = "npm_" + "ABCDEFGHIJKLMNOPQRSTUVWXYZ12"
    fake_pypi = "pypi-" + "AgEIcHlwaS5vcmcCJDEyMzQ1Njc4OTBhYmNkZWY"
    fake_sg = "SG." + "abcdefghijklmnop" + "." + "1234567890abcdefghij1234"
    sec_labels = harness_secrets.detect_secrets_in_text(
        f"{fake_stripe} {fake_hf} {fake_npm} {fake_pypi} {fake_sg}", strict_only=True
    )
    with tempfile.TemporaryDirectory() as tmp_g4:
        g4_ws = Path(tmp_g4)
        (g4_ws / "harness" / "state").mkdir(parents=True)
        (g4_ws / "harness" / "specs" / "projects" / "sec-demo").mkdir(parents=True)
        (g4_ws / "harness" / "state" / "PROGRESS.md").write_text(
            "---\nproject: sec-demo\nslug: sec-demo\nphase: 4\nphase_status: in_progress\ngates: {G1: passed}\n---\n",
            encoding="utf-8",
        )
        (g4_ws / "harness" / "specs" / "projects" / "sec-demo" / "credentials.md").write_text(
            f"# Credentials\nSTRIPE_KEY={fake_stripe}\n", encoding="utf-8"
        )
        g4_bad = harness_gates.evaluate_gates(g4_ws, gate_filter="G4")
        (g4_ws / "harness" / "specs" / "projects" / "sec-demo" / "credentials.md").write_text(
            "# Credentials\nSTRIPE_KEY=<set in secret manager>\n", encoding="utf-8"
        )
        g4_good = harness_gates.evaluate_gates(g4_ws, gate_filter="G4")
        check(
            "v6.0.0 harness_secrets catches Stripe/HF/npm/PyPI/SendGrid in module & Gate G4",
            len(sec_labels) >= 5 and g4_bad["ok"] is False and g4_good["ok"] is True,
            f"labels={sec_labels} bad={g4_bad['ok']} good={g4_good['ok']}",
        )

    # 3. 4 new MCP Control Center tools + path-traversal guard
    reqs = [
        {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "office_token_audit", "arguments": {"workspace_path": str(ROOT)}}},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "office_test_guard", "arguments": {"workspace_path": str(ROOT), "command": "git push --mirror"}}},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "office_read_artifact", "arguments": {"workspace_path": str(ROOT), "name": "PROGRESS.md"}}},
        {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "office_read_artifact", "arguments": {"workspace_path": str(ROOT), "name": "../.env"}}},
    ]
    with tempfile.TemporaryDirectory() as tmp_ho_mcp:
        ho_ws = Path(tmp_ho_mcp)
        (ho_ws / "harness" / "state").mkdir(parents=True)
        (ho_ws / "harness" / "state" / "PROGRESS.md").write_text("---\nproject: demo\nslug: demo\nphase: 1\n---\n", encoding="utf-8")
        reqs.append(
            {"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "office_generate_handoff", "arguments": {"workspace_path": str(ho_ws)}}}
        )
        reqs.append(
            {"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": "office_copy_text", "arguments": {"text": "Lanza critic para auditar."}}}
        )
        p_mcp = subprocess.run(
            [sys.executable, str(mcp_srv)],
            input="\n".join(json.dumps(r) for r in reqs) + "\n",
            capture_output=True, text=True, timeout=30,
            env={**os.environ, "IT_ENGINE_LAB_CLIPBOARD_DRYRUN": "1"},
        )
        mres = {json.loads(ln)["id"]: json.loads(ln) for ln in p_mcp.stdout.splitlines() if ln.strip()}
        tnames = {t["name"] for t in mres.get(1, {}).get("result", {}).get("tools", [])}
        ta_sc = mres.get(2, {}).get("result", {}).get("structuredContent", {})
        gd_sc = mres.get(3, {}).get("result", {}).get("structuredContent", {})
        ar_ok = mres.get(4, {}).get("result", {}).get("structuredContent", {})
        ar_bad = mres.get(5, {}).get("result", {})
        ho_sc = mres.get(6, {}).get("result", {}).get("structuredContent", {})
        cp_sc = mres.get(7, {}).get("result", {}).get("structuredContent", {})
        check(
            "v6.0.0 MCP Control Center exposes 11 tools (incl. office_copy_text/switch/report), runs actions & blocks traversal",
            len(tnames) == 11
            and {"office_token_audit", "office_generate_handoff", "office_test_guard", "office_read_artifact", "office_copy_text", "office_switch_project", "office_export_report"} <= tnames
            and int(ta_sc.get("total_tokens_per_turn", 0)) > 0
            and gd_sc.get("decision") == "deny"
            and ar_ok.get("ok") is True and "project:" in ar_ok.get("content", "") and str(ar_ok.get("file_uri", "")).startswith("file://")
            and ar_bad.get("isError") is True
            and ho_sc.get("ok") is True and "# Session Handoff" in ho_sc.get("content", "")
            and cp_sc.get("ok") is True and cp_sc.get("length") == 26,
            f"tools={len(tnames)} gd={gd_sc.get('decision')} ar_ok={ar_ok.get('ok')} ar_bad={ar_bad.get('isError')} ho={ho_sc.get('ok')} cp={cp_sc}",
        )

    # 4. Live HTTP --serve Control Center endpoints
    port = _free_port()
    with tempfile.TemporaryDirectory() as tmp_srv:
        srv_ws = Path(tmp_srv)
        (srv_ws / "harness" / "state").mkdir(parents=True)
        (srv_ws / "harness" / "state" / "PROGRESS.md").write_text("---\nproject: http-demo\nslug: http-demo\nphase: 2\n---\n", encoding="utf-8")
        proc_srv = subprocess.Popen(
            [sys.executable, str(cli), "office", "--serve", "--port", str(port), "--workspace", str(srv_ws)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            env={**os.environ, "IT_ENGINE_LAB_CLIPBOARD_DRYRUN": "1"},
        )
        try:
            ready = False
            last_err = ""
            for _ in range(40):
                try:
                    st_code, _ = _http_req(port, "/api/state")
                    if st_code == 200:
                        ready = True
                        break
                except Exception as exc:
                    last_err = str(exc)
                    time.sleep(0.15)
            c_ta, j_ta = _http_req(port, "/api/token-audit") if ready else (0, {})
            c_ho, j_ho = _http_req(port, "/api/handoff", method="POST", body={}) if ready else (0, {})
            c_gd, j_gd = _http_req(port, "/api/guard", method="POST", body={"command": "rm -rf /"}) if ready else (0, {})
            c_ga, j_ga = _http_req(port, "/api/guard", method="POST", body={"command": "git status"}) if ready else (0, {})
            c_cp, j_cp = _http_req(port, "/api/copy", method="POST", body={"text": "/protocol status"}) if ready else (0, {})
            c_ar, j_ar = _http_req(port, "/api/artifact?name=PROGRESS.md") if ready else (0, {})
            c_tr, _ = _http_req(port, "/api/artifact?name=../.env") if ready else (0, {})
            check(
                "v6.0.0 HTTP --serve Control Center endpoints (/api/token-audit, /handoff, /guard, /copy, /artifact)",
                ready and c_ta == 200 and "sources" in j_ta
                and c_ho == 200 and j_ho.get("ok") is True and "# Session Handoff" in j_ho.get("content", "")
                and c_gd == 200 and j_gd.get("decision") == "deny"
                and c_ga == 200 and j_ga.get("decision") == "allow"
                and c_cp == 200 and j_cp.get("ok") is True
                and c_ar == 200 and j_ar.get("ok") is True
                and c_tr == 400,
                f"ready={ready} err={last_err} codes={(c_ta, c_ho, c_gd, c_ga, c_cp, c_ar, c_tr)} gd={j_gd.get('decision')}",
            )
        finally:
            proc_srv.terminate()
            try:
                proc_srv.wait(timeout=5)
            except Exception:
                proc_srv.kill()

    # 5. Extended exec-test runners + real saved_bytes telemetry + ASCII-safe audit.jsonl
    env_no_aud = {**os.environ, "IT_ENGINE_LAB_AUDIT": "0"}
    ext_cmds = ["uv run pytest -q", "npx vitest run", "playwright test", "bun test", "flutter test", "python scripts/install_antigravity.py --test"]
    def _chk_ext(ec: str) -> bool:
        pr = subprocess.run(
            [sys.executable, str(ws_hook), "guard-command"],
            input=json.dumps({"cwd": str(ROOT), "toolCall": {"name": "run_command", "args": {"CommandLine": ec}}}),
            capture_output=True, text=True, env=env_no_aud, timeout=15,
        )
        res = json.loads(pr.stdout) if pr.returncode == 0 and pr.stdout.strip() else {}
        return "exec-test" in (res.get("overwrite") or {}).get("CommandLine", "")
    with ThreadPoolExecutor(max_workers=6) as ex_t:
        ext_wrapped = list(ex_t.map(_chk_ext, ext_cmds))

    with tempfile.TemporaryDirectory() as tmp_ex:
        ex_ws = Path(tmp_ex)
        ex_log = ex_ws / "harness" / "state" / "last-test-output.log"
        big_cmd = f'"{sys.executable}" -c "for i in range(180): print(\'PASS case\', i)"'
        b64 = base64.b64encode(big_cmd.encode("utf-8")).decode("ascii")
        p_ex = subprocess.run(
            [sys.executable, str(ws_hook), "exec-test", "--log", str(ex_log), "--cwd", str(ex_ws), "--cmd-b64", b64],
            capture_output=True, text=True, env={**os.environ, "IT_ENGINE_LAB_AUDIT": "1"}, timeout=15,
        )
        aud_f = ex_ws / "harness" / "state" / "audit.jsonl"
        aud_raw = aud_f.read_text(encoding="utf-8") if aud_f.is_file() else ""
        aud_ev = json.loads(aud_raw.splitlines()[-1]) if aud_raw.strip() else {}
        check(
            "v6.0.0 extended exec-test runners (uv/vitest/playwright/bun/flutter) + real saved_bytes in ASCII audit.jsonl",
            all(ext_wrapped) and p_ex.returncode == 0
            and aud_ev.get("event") == "test-filter" and int(aud_ev.get("saved_bytes", 0)) > 500
            and all(ord(ch) < 128 for ch in aud_raw),
            f"wrapped={ext_wrapped} rc={p_ex.returncode} saved={aud_ev.get('saved_bytes')}",
        )

    # 6. CLI projects [--switch], pyproject.toml, .vscode/tasks.json, CHANGELOG.md & 19-file Office
    with tempfile.TemporaryDirectory() as tmp_pr:
        pws = Path(tmp_pr)
        (pws / "harness" / "state").mkdir(parents=True)
        (pws / "harness" / "specs" / "projects" / "alpha-app").mkdir(parents=True)
        (pws / "harness" / "specs" / "projects" / "beta-api").mkdir(parents=True)
        (pws / "harness" / "specs" / "projects" / "alpha-app" / "spec.md").write_text("# alpha\n", encoding="utf-8")
        (pws / "harness" / "specs" / "projects" / "beta-api" / "spec.md").write_text("# beta\n", encoding="utf-8")
        (pws / "harness" / "state" / "PROGRESS.md").write_text("---\nproject: alpha-app\nslug: alpha-app\nphase: 2\n---\n", encoding="utf-8")
        p_ls = subprocess.run([sys.executable, str(cli), "projects", "--workspace", str(pws), "--json"], capture_output=True, text=True, timeout=15)
        j_ls = json.loads(p_ls.stdout) if p_ls.returncode == 0 else {}
        p_sw = subprocess.run([sys.executable, str(cli), "projects", "--workspace", str(pws), "--switch", "beta-api", "--json"], capture_output=True, text=True, timeout=15)
        j_sw = json.loads(p_sw.stdout) if p_sw.returncode == 0 else {}

    pyproj = (ROOT / "pyproject.toml").read_text(encoding="utf-8") if (ROOT / "pyproject.toml").is_file() else ""
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8") if (ROOT / "CHANGELOG.md").is_file() else ""
    vs_tasks = json.loads((ROOT / ".vscode" / "tasks.json").read_text(encoding="utf-8")) if (ROOT / ".vscode" / "tasks.json").is_file() else {}
    task_labels = [t.get("label", "") for t in vs_tasks.get("tasks", [])]
    ui_act = ROOT / "assets" / "office" / "js" / "ui-actions.js"
    ui_act_txt = ui_act.read_text(encoding="utf-8") if ui_act.is_file() else ""
    ui_pan_txt = (ROOT / "assets" / "office" / "js" / "ui-panels.js").read_text(encoding="utf-8")
    mcp_b_txt = (ROOT / "assets" / "office" / "js" / "mcp-bridge.js").read_text(encoding="utf-8")
    base_css_txt = (ROOT / "assets" / "office" / "styles" / "base.css").read_text(encoding="utf-8")
    check(
        "v6.0.0 CLI projects --switch, pyproject.toml (it-engine), CHANGELOG.md, VS Code tasks & ui-actions.js",
        j_ls.get("count") == 2 and j_sw.get("active") == "beta-api"
        and 'it-engine = "scripts.harness_cli:main"' in pyproj and "dependencies = []" in pyproj
        and "## [6.0.0]" in changelog
        and len(task_labels) >= 14 and any("drift" in lbl.lower() for lbl in task_labels)
        and ui_act.is_file() and len(ui_act_txt.splitlines()) < 220
        and "copyTextSafe" in ui_act_txt and "_legacyCopy" in ui_act_txt and "_UI_CACHE" in ui_act_txt
        and "renderStaffList" in ui_pan_txt and "typingInInspector" in mcp_b_txt
        and "user-select: text" in base_css_txt,
        f"ls={j_ls.get('count')} sw={j_sw.get('active')} tasks={len(task_labels)} ui_act_lines={len(ui_act_txt.splitlines())}",
    )

    # 7. Real Node.js E2E execution of bundled Office JS: buttons, sandbox clipboard fallback, polling persistence, staff search & Flow 2D
    import shutil  # noqa: E402
    node_bin = shutil.which("node")
    if node_bin:
        import render_office_snapshot as ros  # noqa: E402
        html_txt, _ = ros.render_office_html(str(ROOT), compact=False)
        import re as _re  # noqa: E402
        scripts_blocks = _re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", html_txt, flags=_re.S | _re.I)
        bundled_js = "\n".join(scripts_blocks)
        harness_js = r'''
const els = {};
function makeEl(id, tag) {
  const classes = new Set();
  const attrs = {};
  const el = {
    id, tagName: (tag || "DIV").toUpperCase(), innerHTML: "", textContent: "", value: "", title: "", style: {},
    classList: {
      add: c => classes.add(c),
      remove: c => classes.delete(c),
      toggle: (c, force) => { if (force === undefined) { if (classes.has(c)) classes.delete(c); else classes.add(c); } else if (force) classes.add(c); else classes.delete(c); },
      contains: c => classes.has(c),
    },
    setAttribute: (k, v) => { attrs[k] = String(v); },
    getAttribute: k => attrs[k] || "",
    addEventListener: () => {},
    getBoundingClientRect: () => ({ left: 0, top: 0, width: 1200, height: 700 }),
    getContext: () => ({
      setTransform: () => {}, save: () => {}, restore: () => {}, clearRect: () => {}, fillRect: () => {},
      strokeRect: () => {}, beginPath: () => {}, moveTo: () => {}, lineTo: () => {}, closePath: () => {},
      arc: () => {}, ellipse: () => {}, fill: () => {}, stroke: () => {}, fillText: () => {},
      createLinearGradient: () => ({ addColorStop: () => {} }), createRadialGradient: () => ({ addColorStop: () => {} }),
      measureText: t => ({ width: String(t).length * 6 }), quadraticCurveTo: () => {},
    }),
    focus: () => { global.document.activeElement = el; },
    select: () => {}, setSelectionRange: () => {},
    contains: child => child === el || (id === "inspector" && (child && (child.id === "staff-search-input" || child.id === "guard-cmd-input"))),
  };
  if (id) els[id] = el;
  return el;
}
["app","topbar","stage","canvas","flow-view","room-bar","hud-bottom","cam-dock","inspector","ins-body",
 "btn-theme","btn-focus","btn-follow","btn-view","btn-inspector","btn-copy-prompt","btn-copy-ho","btn-copy-reset",
 "hud-project","hud-phase","hud-model","hud-live","hud-phases","live-step-line","ticker-text","live-dot","live-model-pill",
 "gate-check-out","doctor-check-out","token-audit-out","handoff-out","artifact-preview-out","guard-cmd-input","guard-test-out",
 "staff-search-input","staff-list"].forEach(id => makeEl(id, id.includes("input") ? "INPUT" : "DIV"));

let execCopyCount = 0;
let lastCopiedViaLegacy = "";
global.window = {
  innerWidth: 1280, devicePixelRatio: 1, location: { protocol: "about:" },
  addEventListener: () => {}, parent: null,
};
global.window.parent = global.window;
global.performance = { now: () => 1000 };
global.requestAnimationFrame = () => 1;
global.setInterval = () => 1;
global.setTimeout = fn => { fn(); return 1; };
global.clearTimeout = () => {};
// Simulate sandboxed MCP iframe where navigator.clipboard.writeText REJECTS!
Object.defineProperty(global, "navigator", {
  value: { clipboard: { writeText: () => Promise.reject(new Error("NotAllowedError")) } },
  configurable: true,
});
global.document = {
  body: Object.assign(makeEl("body", "BODY"), {
    appendChild: el => { lastCopiedViaLegacy = el.value || ""; },
    removeChild: () => {},
  }),
  activeElement: null,
  getElementById: id => els[id] || null,
  querySelectorAll: () => [],
  createElement: tag => makeEl("", tag),
  execCommand: cmd => { if (cmd === "copy") { execCopyCount++; return true; } return false; },
};
''' + bundled_js + r'''
async function runChecks() {
  const results = {};
  // 1. Theme cycle
  cycleTheme(); results.themeSunset = CURRENT_THEME === "sunset";
  cycleTheme(); results.themeNight = CURRENT_THEME === "night";
  cycleTheme(); results.themeDay = CURRENT_THEME === "day";

  // 2. Focus & Auto-follow & Cam
  toggleFocusMode(); results.focusOff = FOCUS_MODE === false && els["btn-focus"].textContent === "Todos (51)";
  toggleFocusMode(); results.focusOn = FOCUS_MODE === true && els["btn-focus"].textContent === "Enfoque";
  toggleAutoFollow(); results.followOff = AUTO_FOLLOW === false;
  rotateCam(1); zoomCam(4); results.camMoved = CAM.targetAngle > 0 && CAM.targetZoom > 25;
  resetCamAngle(); results.camReset = CAM.targetAngle === 0;

  // 3. Sandboxed Clipboard fallback (Copy prompt, Copy reset CLI, Copy handoff)
  const beforeCopy = execCopyCount;
  copySelectedPrompt(els["btn-copy-prompt"]);
  await new Promise(r => process.nextTick(r));
  await new Promise(r => process.nextTick(r));
  results.copyPromptFallback = execCopyCount > beforeCopy && lastCopiedViaLegacy.length > 5;

  const beforeReset = execCopyCount;
  copyResetCli(els["btn-copy-reset"]);
  await new Promise(r => process.nextTick(r));
  await new Promise(r => process.nextTick(r));
  results.copyResetFallback = execCopyCount > beforeReset && lastCopiedViaLegacy.includes("harness_cli.py reset");

  // 4. Local guardrail fallback + persistence across 1.5s polling (applyIncomingState)
  const gDeny = _localGuardFallback("rm -rf /");
  const gAsk = _localGuardFallback("terraform apply tfplan");
  const gAllow = _localGuardFallback("git status");
  results.localGuard = gDeny.decision === "deny" && gAsk.decision === "force_ask" && gAllow.decision === "allow";

  // 5. Polling persistence: populate _UI_CACHE via actions, then simulate 1.5s poll tick
  runOfficeGateCheck();
  await new Promise(r => process.nextTick(r));
  runOfficeDoctor();
  await new Promise(r => process.nextTick(r));
  const savedGates = _UI_CACHE.gatesHtml;
  const savedDoc = _UI_CACHE.doctorHtml;
  applyIncomingState(STATE, "mcp");
  results.pollPreservesOutputs = Boolean(savedGates && savedDoc && els["ins-body"].innerHTML.includes(savedGates) && els["ins-body"].innerHTML.includes(savedDoc));

  // 6. Active input focus protection during 1.5s polling + Staff search without losing input
  setTab("staff");
  els["staff-search-input"].focus();
  STAFF_SEARCH = "architect";
  renderStaffList();
  const listBeforePoll = els["staff-list"].innerHTML;
  const bodyMarker = "KEEP_INPUT_ALIVE";
  els["ins-body"].innerHTML = bodyMarker;
  applyIncomingState(STATE, "mcp");
  results.pollSkipsWhileTyping = els["ins-body"].innerHTML === bodyMarker && listBeforePoll.includes("Architect");

  // 7. Flow 2D view hides cam-dock & renders pipeline
  global.document.activeElement = null;
  toggleViewMode();
  results.flowHidesCamDock = VIEW_MODE === "flow" && els["cam-dock"].classList.contains("hidden") && els["flow-view"].innerHTML.includes("Pipeline /protocol");
  toggleViewMode();
  results.flowRestoresStudio = VIEW_MODE === "studio" && !els["cam-dock"].classList.contains("hidden");

  // 8. Antigravity MCP iframe on https: origin MUST still run MCP handshake & call office_copy_text
  const postedMsgs = [];
  global.window.location = { protocol: "https:" };
  global.window.parent = { postMessage: m => postedMsgs.push(m) };
  results.iframeNotHttp = isStandaloneHttp() === false;
  initMcpBridge();
  results.iframeSendsInit = postedMsgs.some(m => m && m.method === "ui/initialize");
  _MCP_READY = true;
  copySelectedPrompt(els["btn-copy-prompt"]);
  results.iframeCallsMcpCopy = postedMsgs.some(m => m && m.method === "tools/call" && m.params && m.params.name === "office_copy_text");

  console.log(JSON.stringify(results));
}
runChecks().catch(err => { console.error(err); process.exit(1); });
'''
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as tf:
            tf.write(harness_js)
            js_e2e_path = Path(tf.name)
        try:
            p_e2e = subprocess.run([node_bin, str(js_e2e_path)], capture_output=True, text=True, timeout=20)
            e2e_res = json.loads(p_e2e.stdout.strip().splitlines()[-1]) if (p_e2e.returncode == 0 and p_e2e.stdout.strip()) else {}
            all_ok = p_e2e.returncode == 0 and bool(e2e_res) and all(bool(v) for v in e2e_res.values())
            check(
                "v6.0.0 Office JS E2E: themes, focus, cam, sandboxed clipboard fallback, 1.5s poll persistence, typing focus & Flow 2D",
                all_ok,
                f"rc={p_e2e.returncode} res={e2e_res} err={p_e2e.stderr.strip()[:220]}",
            )
        finally:
            js_e2e_path.unlink(missing_ok=True)

    # 8. v6.1.0 FinOps USD + replay CLI, custom .harness-profile.json, project switch/report endpoints, toggle-aux-pane & release.yml
    p_rp = subprocess.run([sys.executable, str(cli), "replay", "--limit", "10", "--workspace", str(ROOT), "--json"], capture_output=True, text=True, timeout=15)
    j_rp = json.loads(p_rp.stdout) if p_rp.returncode == 0 else {}
    usd = j_rp.get("finops_usd") or {}
    with tempfile.TemporaryDirectory() as tmp61:
        t61 = Path(tmp61)
        (t61 / ".harness-profile.json").write_text(
            json.dumps({"skills": ["protocol", "role-developer", "harness-doctor"], "agents": ["planner", "implementer"]}),
            encoding="utf-8",
        )
        p_cp = subprocess.run([sys.executable, str(ROOT / "scripts" / "install_antigravity.py"), "--into", str(t61)], capture_output=True, text=True, timeout=30)
        sk_cnt = len([p for p in (t61 / ".agents" / "skills").iterdir() if p.is_dir()]) if (t61 / ".agents" / "skills").is_dir() else 0
        ag_cnt = len(list((t61 / ".agents" / "agents").glob("*.md"))) if (t61 / ".agents" / "agents").is_dir() else 0
        (t61 / "harness" / "specs" / "projects" / "proj-a").mkdir(parents=True, exist_ok=True)
        (t61 / "harness" / "specs" / "projects" / "proj-b").mkdir(parents=True, exist_ok=True)
        (t61 / "harness" / "specs" / "projects" / "proj-b" / "spec.md").write_text("# b\n", encoding="utf-8")
        import office_mcp_server as oms  # noqa: E402
        sw_res = oms.switch_office_project(t61, "proj-b")
        rep_res = oms.export_office_report(t61, ROOT)
        rep_exists = bool(rep_res.get("path")) and Path(rep_res["path"]).is_file()

    rel_yml = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8") if (ROOT / ".github" / "workflows" / "release.yml").is_file() else ""
    mcp_js = (ROOT / "assets" / "office" / "js" / "mcp-bridge.js").read_text(encoding="utf-8")
    check(
        "v6.1.0 FinOps USD + replay CLI, custom .harness-profile.json, project switcher/report, toggle-aux-pane & release.yml",
        p_rp.returncode == 0 and "est_saved_usd" in usd and "routing_saved_pct" in usd
        and p_cp.returncode == 0 and sk_cnt == 3 and ag_cnt == 2
        and sw_res.get("ok") is True and sw_res.get("active") == "proj-b"
        and rep_res.get("ok") is True and rep_exists
        and "it-engine-lab-plugin-" in rel_yml and "softprops/action-gh-release" in rel_yml
        and "com.google.antigravity/toggle-aux-pane" in mcp_js,
        f"rp={p_rp.returncode} custom={p_cp.returncode}/{sk_cnt}/{ag_cnt} sw={sw_res} rep={rep_res.get('ok')}/{rep_exists}",
    )


if __name__ == "__main__":
    p = f = 0

    def _chk(name: str, cond: bool, detail: str = "") -> None:
        global p, f
        if cond:
            p += 1
            print(f"PASS {name}")
        else:
            f += 1
            print(f"FAIL {name} — {detail}")

    run_v6_checks(_chk)
    print(f"== v6.0 feature checks: {p} passed, {f} failed ==")
    raise SystemExit(1 if f > 0 else 0)

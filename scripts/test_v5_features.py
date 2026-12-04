#!/usr/bin/env python3
"""IT Engine Lab — Contract tests for v5.1-v5.3 features (calibrated routing, lean/dedup, gate check, map, budget, sync-issues, upgrade)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Callable


ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import routing_engine  # noqa: E402


def run_v5_checks(check: Callable[[str, bool, str], None]) -> None:
    cli = ROOT / "scripts" / "harness_cli.py"
    installer = ROOT / "scripts" / "install_antigravity.py"
    ws_hook = ROOT / ".agents" / "scripts" / "agy_hooks.py"
    mcp_srv = ROOT / "scripts" / "office_mcp_server.py"

    # 1. Calibrated routing (no unnecessary T2 escalation on casual Spanish UI / ack prompts)
    r_ack = routing_engine.classify_task_effort("vale ok", "orquestador", 7)[0]
    r_fix = routing_engine.classify_task_effort("arregla no se ve la oficina", "orquestador", 7)[0]
    r_sec = routing_engine.classify_task_effort("/role-developer audita seguridad en readme", "role-developer", 5)[0]
    r_cri = routing_engine.classify_task_effort("prod iam destroy urgent", "orquestador", 5)[0]
    check(
        "v5.1 calibrated routing classifies ack->T0, casual UI fix->T1, sec->T2, prod/IAM->T3",
        r_ack == "T0" and r_fix == "T1" and r_sec == "T2" and r_cri == "T3",
        f"ack={r_ack} fix={r_fix} sec={r_sec} cri={r_cri}",
    )

    # 2. --profile lean & --no-duplicate + dedup + upgrade + budget + gate check + map + sync-issues
    with tempfile.TemporaryDirectory() as tmp:
        tmp_p = Path(tmp)
        lean_dir = tmp_p / "lean_repo"
        lean_dir.mkdir(parents=True, exist_ok=True)
        rc_lean = subprocess.run(
            [sys.executable, str(installer), "--into", str(lean_dir), "--profile", "lean"],
            capture_output=True, text=True, timeout=25,
        ).returncode
        lean_sk = len([p for p in (lean_dir / ".agents" / "skills").iterdir() if p.is_dir()]) if (lean_dir / ".agents" / "skills").is_dir() else 0
        lean_ag = len(list((lean_dir / ".agents" / "agents").glob("*.md"))) if (lean_dir / ".agents" / "agents").is_dir() else 0

        dedup_dir = tmp_p / "dedup_repo"
        dedup_dir.mkdir(parents=True, exist_ok=True)
        env_plug = os.environ.copy()
        env_plug["IT_ENGINE_LAB_ASSUME_PLUGIN"] = "1"
        rc_nd = subprocess.run(
            [sys.executable, str(installer), "--into", str(dedup_dir), "--profile", "lean", "--no-duplicate"],
            capture_output=True, text=True, env=env_plug, timeout=25,
        ).returncode
        has_sk = (dedup_dir / ".agents" / "skills").exists()
        has_ag = (dedup_dir / ".agents" / "agents").exists()
        imode = (dedup_dir / "harness" / ".install-mode").read_text(encoding="utf-8").strip() if (dedup_dir / "harness" / ".install-mode").is_file() else ""
        check(
            "v5.1 --profile lean (10 skills, 6 agents) & --no-duplicate (plugin-dedup)",
            rc_lean == 0 and lean_sk == 10 and lean_ag == 6 and rc_nd == 0 and not has_sk and not has_ag and imode == "plugin-dedup",
            f"rc_lean={rc_lean} sk={lean_sk} ag={lean_ag} rc_nd={rc_nd} has_sk={has_sk} mode={imode}",
        )

        # CLI gate check, map, sync-issues (dry-run), dedup safety & upgrade preservation
        p_start = subprocess.run(
            [sys.executable, str(cli), "start", "demo-pm", "--template", "saas", "--workspace", str(lean_dir), "Demo PM"],
            capture_output=True, text=True, timeout=15,
        )
        p_gate = subprocess.run([sys.executable, str(cli), "gate", "check", "--workspace", str(lean_dir), "--json"], capture_output=True, text=True, timeout=15)
        gate_j = json.loads(p_gate.stdout) if p_gate.returncode == 0 else {}
        map_out = lean_dir / "harness" / "state" / "CODEBASE-MAP.md"
        p_map = subprocess.run([sys.executable, str(cli), "map", "--workspace", str(lean_dir), "--out", str(map_out)], capture_output=True, text=True, timeout=15)
        p_sync = subprocess.run([sys.executable, str(cli), "sync-issues", "--workspace", str(lean_dir), "--json"], capture_output=True, text=True, timeout=15)
        sync_j = json.loads(p_sync.stdout) if p_sync.returncode == 0 else {}

        # Pre-invocation budget warning at >= 25 events in audit.jsonl
        st_dir = lean_dir / "harness" / "state"
        st_dir.mkdir(parents=True, exist_ok=True)
        (st_dir / "audit.jsonl").write_text(
            "\n".join(json.dumps({"ts": "2026-12-04T00:00:00Z", "event": "route", "session": "bgt-1", "tier": "T2"}) for _ in range(26)) + "\n",
            encoding="utf-8",
        )
        p_bgt = subprocess.run([sys.executable, str(cli), "budget", "--workspace", str(lean_dir), "--json"], capture_output=True, text=True, timeout=15)
        bgt_j = json.loads(p_bgt.stdout) if p_bgt.returncode == 0 else {}
        hk_env = os.environ.copy()
        hk_env["IT_ENGINE_LAB_AUDIT"] = "0"
        hk_env["PLUGIN_DATA"] = str(tmp_p / "_pd")
        p_pre = subprocess.run(
            [sys.executable, str(ws_hook), "pre-invocation"],
            input=json.dumps({"cwd": str(lean_dir), "conversationId": "bgt-1", "lastUserInput": "cambia estilo boton"}),
            capture_output=True, text=True, env=hk_env, timeout=15,
        )
        pre_txt = p_pre.stdout
        p_dd_src = subprocess.run([sys.executable, str(cli), "dedup", "--target", str(ROOT), "--apply", "--json"], capture_output=True, text=True, timeout=15)
        dd_src_j = json.loads(p_dd_src.stdout) if p_dd_src.returncode == 0 else {}
        (lean_dir / ".agents" / "scripts" / "harness_cli.py").write_text("# stale\n", encoding="utf-8")
        p_upg = subprocess.run([sys.executable, str(cli), "upgrade", str(lean_dir), "--apply", "--json"], capture_output=True, text=True, timeout=15)
        upg_j = json.loads(p_upg.stdout) if p_upg.returncode == 0 else {}

        check(
            "v5.2/v5.3 gate check, CODEBASE-MAP.md, budget + PreInvocation /compact alert, sync-issues dry-run, dedup & upgrade",
            p_start.returncode == 0
            and len(gate_j.get("gates", [])) == 7
            and p_map.returncode == 0 and map_out.is_file() and 5 <= len(map_out.read_text(encoding="utf-8").splitlines()) <= 110
            and sync_j.get("dry_run") is True and len(sync_j.get("issues", [])) >= 1
            and bgt_j.get("latest_session_events", 0) >= 26
            and "/compact" in pre_txt
            and dd_src_j.get("skipped_source_repo") is True and (ROOT / ".agents" / "skills").is_dir()
            and ".agents/scripts/harness_cli.py" in upg_j.get("updated", []),
            f"gates={len(gate_j.get('gates', []))} map={map_out.is_file()} sync={len(sync_j.get('issues', []))} compact={'/compact' in pre_txt} upg={upg_j.get('updated')}",
        )

    # 3. MCP server exposes office_run_gate_check and executes it cleanly
    mcp_reqs = "\n".join([
        json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}),
        json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "office_run_gate_check", "arguments": {"workspace_path": str(ROOT)}}}),
    ]) + "\n"
    p_mcp = subprocess.run([sys.executable, str(mcp_srv)], input=mcp_reqs, capture_output=True, text=True, timeout=15)
    mcp_resps = [json.loads(ln) for ln in p_mcp.stdout.splitlines() if ln.strip()]
    tools_names = [t.get("name") for t in mcp_resps[0].get("result", {}).get("tools", [])] if len(mcp_resps) >= 1 else []
    g_sc = mcp_resps[1].get("result", {}).get("structuredContent", {}) if len(mcp_resps) >= 2 else {}
    check(
        "v5.3 MCP server exposes and executes office_run_gate_check cleanly",
        "office_run_gate_check" in tools_names and len(g_sc.get("gates", [])) == 7,
        f"tools={tools_names} gates={len(g_sc.get('gates', []))}",
    )

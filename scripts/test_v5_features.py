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

    # 4. v5.4.0 Strict gate check (7/7 PASS incl. backticked verify:), concurrent write_atomic_json, profile upgrade & docs freshness
    import concurrent.futures
    import importlib.util
    import office_data as od_mod  # noqa: E402
    import harness_gates as hg_mod  # noqa: E402

    hk_spec = importlib.util.spec_from_file_location("agy_hooks_atom", str(ws_hook))
    hk_mod = importlib.util.module_from_spec(hk_spec)  # type: ignore[arg-type]
    assert hk_spec is not None and hk_spec.loader is not None
    hk_spec.loader.exec_module(hk_mod)

    with tempfile.TemporaryDirectory() as tmp_atom:
        gate_ws = Path(tmp_atom) / "gate_clean"
        g_spec = gate_ws / "harness" / "specs" / "projects" / "clean-demo"
        g_spec.mkdir(parents=True, exist_ok=True)
        (gate_ws / "harness" / "state").mkdir(parents=True, exist_ok=True)
        (gate_ws / "harness" / "feedback").mkdir(parents=True, exist_ok=True)
        (g_spec / "spec.md").write_text("# Spec\nOK\n", encoding="utf-8")
        (g_spec / "plan.md").write_text("# Plan\nOK\n", encoding="utf-8")
        (g_spec / "tasks.md").write_text("# Tasks\n- [x] **T1** `S` — Demo\n  - `verify`: `pytest -q`\n", encoding="utf-8")
        (g_spec / "credentials.md").write_text("# Creds\nOK\n", encoding="utf-8")
        (gate_ws / "harness" / "feedback" / "LESSONS.md").write_text("# Lessons\n- LESSON: ok\n", encoding="utf-8")
        (gate_ws / "README.md").write_text("# Demo\n", encoding="utf-8")
        (gate_ws / "harness" / "state" / "PROGRESS.md").write_text(
            "---\nproject: clean-demo\nslug: clean-demo\nphase: 7\nphase_status: completed\n"
            "gates: {G1: passed, G2: passed, G3: passed, G4: passed, G5: passed, G6: passed, G7: passed}\n---\n",
            encoding="utf-8",
        )
        p_strict = subprocess.run(
            [sys.executable, str(cli), "gate", "check", "--workspace", str(gate_ws), "--strict", "--json"],
            capture_output=True, text=True, timeout=15,
        )
        strict_j = json.loads(p_strict.stdout) if p_strict.returncode == 0 else {}
        parsed_tasks = od_mod.parse_tasks(ROOT / "harness" / "specs" / "projects" / "enterprise-v5-pack" / "tasks.md")
        all_have_verify = bool(parsed_tasks) and all(t.get("verify") for t in parsed_tasks)

        atom_f = Path(tmp_atom) / "race.json"
        def _spam(tid: int) -> None:
            for k in range(15):
                hk_mod.write_atomic_json(atom_f, {"tid": tid, "seq": k})
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(_spam, range(8)))
        atom_ok = atom_f.is_file() and isinstance(json.loads(atom_f.read_text(encoding="utf-8")), dict)
        leftover_tmps = [p.name for p in Path(tmp_atom).glob("*.tmp.*")]

        lean_upg_ws = Path(tmp_atom) / "lean_upg"
        lean_upg_ws.mkdir(parents=True, exist_ok=True)
        subprocess.run([sys.executable, str(installer), "--into", str(lean_upg_ws), "--profile", "lean"], capture_output=True, text=True, timeout=25)
        (lean_upg_ws / ".agents" / "rules" / "python.md").write_text("# stale rule\n", encoding="utf-8")
        upg_lean = hg_mod.upgrade_target_repo(ROOT, lean_upg_ws, apply=True)
        lean_sk_after = len([p for p in (lean_upg_ws / ".agents" / "skills").iterdir() if p.is_dir()]) if (lean_upg_ws / ".agents" / "skills").is_dir() else 0
        lean_ag_after = len(list((lean_upg_ws / ".agents" / "agents").glob("*.md"))) if (lean_upg_ws / ".agents" / "agents").is_dir() else 0

    ov_doc = (ROOT / "docs" / "OFICINA-VIRTUAL.md").read_text(encoding="utf-8")
    ci_yml = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    check(
        "v5.4.0 gate check --strict 7/7 PASS, Win32 write_atomic_json concurrency, lean upgrade & CI/docs sync",
        p_strict.returncode == 0 and strict_j.get("ok") is True and strict_j.get("passed") == 7 and all_have_verify
        and atom_ok and not leftover_tmps
        and ".agents/rules/python.md" in upg_lean.get("updated", []) and lean_sk_after == 10 and lean_ag_after == 6
        and "Warm Editorial Craft" in ov_doc and "Forest Teal" not in ov_doc and "windows-latest" in ci_yml and "setup-node" in ci_yml,
        f"strict_rc={p_strict.returncode} passed={strict_j.get('passed')} verify={all_have_verify} tmps={leftover_tmps} sk={lean_sk_after} ag={lean_ag_after}",
    )

    # 5. v5.5.0 Warm Editorial Craft unification, Office minimap/hotkeys/replay, CLI scaffolds, report & _POLICY_CACHE
    import re as _re

    logo_svg = (ROOT / "assets" / "logo.svg").read_text(encoding="utf-8")
    banner_svg = (ROOT / "assets" / "banner.svg").read_text(encoding="utf-8")
    office_root = ROOT / "assets" / "office"
    office_files = sorted(p for p in office_root.rglob("*") if p.is_file())
    over_limit = [(str(p.relative_to(ROOT)), len(p.read_text(encoding="utf-8").splitlines())) for p in office_files if len(p.read_text(encoding="utf-8").splitlines()) >= 220]
    emoji_rx = _re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")
    emoji_hits = [str(p.relative_to(ROOT)) for p in office_files if emoji_rx.search(p.read_text(encoding="utf-8"))]
    main_js = (office_root / "js" / "main.js").read_text(encoding="utf-8")
    panels_js = (office_root / "js" / "ui-panels.js").read_text(encoding="utf-8")
    world_js = (office_root / "js" / "renderer-world.js").read_text(encoding="utf-8")
    topbar_html = (office_root / "components" / "topbar.html").read_text(encoding="utf-8")
    check(
        "v5.5.0 Lumire visual unification + Office minimap, hotkeys, replay & <220 lines / 0 emoji hygiene",
        "#3B2818" in logo_svg and "#2dd4bf" not in logo_svg
        and ("RELEASE v5." in banner_svg or "RELEASE v6." in banner_svg or "RELEASE v7." in banner_svg or "RELEASE v8." in banner_svg) and "#3B2818" in banner_svg and "#2dd4bf" not in banner_svg
        and "#0f766e" not in panels_js and "rgba(15,118,110" not in world_js
        and "drawMiniMap" in main_js and "ROOM_HOTKEYS" in main_js and "previewFeedItem" in panels_js
        and ("5.6" in topbar_html or "6.0" in topbar_html or "6.1" in topbar_html or "6.2" in topbar_html or "6.3" in topbar_html or "6.4" in topbar_html or "6.5" in topbar_html or "6.6" in topbar_html or "7.0" in topbar_html or "7.1" in topbar_html or "7.2" in topbar_html or "7.3" in topbar_html or "7.4" in topbar_html or "7.5" in topbar_html or "8.0" in topbar_html) and len(office_files) >= 18 and not over_limit and not emoji_hits,
        f"files={len(office_files)} over={over_limit} emoji={emoji_hits}",
    )

    with tempfile.TemporaryDirectory() as tmp_v55:
        ws55 = Path(tmp_v55) / "repo55"
        ws55.mkdir(parents=True, exist_ok=True)
        subprocess.run([sys.executable, str(installer), "--into", str(ws55), "--profile", "enterprise"], capture_output=True, text=True, timeout=25)
        p_ns = subprocess.run([sys.executable, str(cli), "new-skill", "role-rust-systems", "--description", "Rust async systems specialist", "--workspace", str(ws55), "--json"], capture_output=True, text=True, timeout=15)
        p_ns_bad = subprocess.run([sys.executable, str(cli), "new-skill", "credentials", "--workspace", str(ws55), "--json"], capture_output=True, text=True, timeout=15)
        p_na = subprocess.run([sys.executable, str(cli), "new-agent", "data-auditor", "--tier", "T2", "--readonly", "--workspace", str(ws55), "--json"], capture_output=True, text=True, timeout=15)
        p_na_bad = subprocess.run([sys.executable, str(cli), "new-agent", "bad-agent", "--tools", "nonexistent_tool", "--workspace", str(ws55), "--json"], capture_output=True, text=True, timeout=15)
        val_script = ws55 / ".agents" / "skills" / "harness-doctor" / "scripts" / "validate.py"
        p_val = subprocess.run([sys.executable, str(val_script), str(ws55)], capture_output=True, text=True, timeout=25)
        rep_out = ws55 / "PROJECT-REPORT.md"
        p_rep = subprocess.run([sys.executable, str(cli), "report", "--workspace", str(ws55), "--out", str(rep_out), "--json"], capture_output=True, text=True, timeout=15)
        rep_txt = rep_out.read_text(encoding="utf-8") if rep_out.is_file() else ""

        # _POLICY_CACHE verification
        pol_file = Path(tmp_v55) / "crit.txt"
        pol_file.write_text("deny ::: rm -rf / ::: wipe root\n", encoding="utf-8")
        r1 = hk_mod.load_compiled_policy(pol_file)
        r2 = hk_mod.load_compiled_policy(pol_file)
        pol_file.write_text("deny ::: rm -rf / ::: wipe root\nask ::: deploy prod ::: prod deploy\n", encoding="utf-8")
        r3 = hk_mod.load_compiled_policy(pol_file)

        check(
            "v5.5.0 CLI new-skill, new-agent (validate.py PASS), report (PROJECT-REPORT.md) & _POLICY_CACHE",
            p_ns.returncode == 0 and p_ns_bad.returncode != 0
            and p_na.returncode == 0 and p_na_bad.returncode != 0
            and p_val.returncode == 0 and "0 fail" in p_val.stdout and "0 warn" in p_val.stdout
            and p_rep.returncode == 0 and "## Gates Summary" in rep_txt and "## FinOps & Gemini 4 Routing Budget" in rep_txt
            and r1 is r2 and len(r1) == 1 and len(r3) == 2,
            f"ns={p_ns.returncode}/{p_ns_bad.returncode} na={p_na.returncode}/{p_na_bad.returncode} val={p_val.returncode} rep={p_rep.returncode} cache={r1 is r2}/{len(r1)}/{len(r3)}",
        )

    # 6. v5.6.0 Ultra-Eco Token Engine: >=68% static savings, extended exec-test filter, token-audit, handoff & pause/resume plugin
    p_bench = subprocess.run([sys.executable, str(ROOT / "scripts" / "benchmark_tokens.py"), "--json"], capture_output=True, text=True, timeout=20)
    b56 = json.loads(p_bench.stdout) if p_bench.returncode == 0 else {}
    static_pct56 = float(((b56.get("static") or {}).get("total") or {}).get("saved_pct", 0.0))

    env_hk56 = os.environ.copy()
    env_hk56["IT_ENGINE_LAB_AUDIT"] = "0"
    def _guard_cmd(cmd_str: str) -> dict:
        pr = subprocess.run(
            [sys.executable, str(ws_hook), "guard-command"],
            input=json.dumps({"cwd": str(ROOT), "toolCall": {"name": "run_command", "args": {"CommandLine": cmd_str}}}),
            capture_output=True, text=True, env=env_hk56, timeout=15,
        )
        return json.loads(pr.stdout) if pr.returncode == 0 and pr.stdout.strip() else {}

    g_ruff = _guard_cmd("ruff check .")
    g_build = _guard_cmd("npm run build")
    g_pipe = _guard_cmd("ruff check . | Select-Object -First 5")

    with tempfile.TemporaryDirectory() as tmp56:
        t56 = Path(tmp56)
        fake_plugins = t56 / ".gemini" / "config" / "plugins"
        # Fake enabled duplicate it-engine-lab + heavy third-party plugin
        p_it = fake_plugins / "it-engine-lab"
        (p_it / "skills" / "demo-a").mkdir(parents=True, exist_ok=True)
        (p_it / "skills" / "demo-a" / "SKILL.md").write_text("---\nname: demo-a\ndescription: demo\n---\n", encoding="utf-8")
        (p_it / "plugin.json").write_text(json.dumps({"name": "it-engine-lab", "version": "5.6.0"}), encoding="utf-8")
        p_sci = fake_plugins / "heavy-sci"
        for idx in range(12):
            sd = p_sci / "skills" / f"sci-{idx}"
            sd.mkdir(parents=True, exist_ok=True)
            (sd / "SKILL.md").write_text(f"---\nname: sci-{idx}\ndescription: Scientific analyzer number {idx}\n---\n", encoding="utf-8")
        (p_sci / "plugin.json").write_text(json.dumps({"name": "heavy-sci", "version": "1.0.0"}), encoding="utf-8")

        p_ta = subprocess.run(
            [sys.executable, str(cli), "token-audit", "--workspace", str(ROOT), "--plugins-dir", str(fake_plugins), "--json"],
            capture_output=True, text=True, timeout=15,
        )
        ta_j = json.loads(p_ta.stdout) if p_ta.returncode == 0 else {}
        ho_out = t56 / "HANDOFF.md"
        p_ho = subprocess.run(
            [sys.executable, str(cli), "handoff", "--workspace", str(ROOT), "--out", str(ho_out), "--json"],
            capture_output=True, text=True, timeout=15,
        )
        ho_j = json.loads(p_ho.stdout) if p_ho.returncode == 0 else {}
        ho_txt = ho_out.read_text(encoding="utf-8") if ho_out.is_file() else ""

        env_home = os.environ.copy()
        env_home["USERPROFILE"] = str(t56)
        env_home["HOME"] = str(t56)
        rc_pause = subprocess.run([sys.executable, str(installer), "--pause-plugin"], capture_output=True, text=True, env=env_home, timeout=15).returncode
        paused_flag = json.loads((p_it / "plugin.json").read_text(encoding="utf-8")).get("disabled") is True
        rc_resume = subprocess.run([sys.executable, str(installer), "--resume-plugin"], capture_output=True, text=True, env=env_home, timeout=15).returncode
        resumed_flag = "disabled" not in json.loads((p_it / "plugin.json").read_text(encoding="utf-8"))

    fin_js = (office_root / "js" / "ui-finops.js").read_text(encoding="utf-8")
    check(
        "v5.6.0 Ultra-Eco: >=68% static savings, extended exec-test (ruff/build), token-audit, handoff <=35L & --pause-plugin",
        static_pct56 >= 68.0
        and "exec-test" in str((g_ruff.get("overwrite") or {}).get("CommandLine", ""))
        and "exec-test" in str((g_build.get("overwrite") or {}).get("CommandLine", ""))
        and "overwrite" not in g_pipe
        and ta_j.get("duplicate_it_engine_lab") is True and "heavy-sci" in (ta_j.get("heavy_third_party_plugins") or [])
        and p_ho.returncode == 0 and ho_j.get("lines", 99) <= 35 and "## Recent Commits" in ho_txt
        and rc_pause == 0 and paused_flag and rc_resume == 0 and resumed_flag
        and "static_tokens_per_turn" in fin_js,
        f"static_pct={static_pct56} ruff={bool(g_ruff.get('overwrite'))} build={bool(g_build.get('overwrite'))} pipe={'overwrite' not in g_pipe} dup={ta_j.get('duplicate_it_engine_lab')} ho={ho_j.get('lines')} toggle={paused_flag}/{resumed_flag}",
    )

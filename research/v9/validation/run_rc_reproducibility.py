#!/usr/bin/env python3
"""IT-ENGINE v9.0 RC Reproducibility & Compatibility Suite.

1. Runs `scripts/install_antigravity.py --test` 3 consecutive times and diffs PASS/FAIL sets.
2. Runs 3x deterministic AST scan & AdaptiveIntelligenceRouter selection checks.
3. Validates clean isolated installs (lean 10/6, enterprise 59/17, plugin --ide-into/ZIP).
4. Runs v8.3.0 continuity checks (--check, offline evals, docs audit, audit /80, drift,
   test_v9_suite.py, Office HTML <220L, HTTP /api/v9/* & MCP 4/20 contracts).

Saves full structured JSON to research/v9/evidence/rc/reproducibility-3x.json.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
OUT_JSON = REPO_ROOT / "research" / "v9" / "evidence" / "rc" / "reproducibility-3x.json"
sys.path.insert(0, str(REPO_ROOT / "scripts"))

ENV = dict(os.environ)
ENV["PYTHONDONTWRITEBYTECODE"] = "1"
ENV["PYTHONUTF8"] = "1"
ENV["IT_ENGINE_LAB_AUTO_HANDOFF"] = "0"


def _run(argv: list[str], *, cwd: Path = REPO_ROOT, timeout: int = 900) -> dict[str, Any]:
    t0 = time.perf_counter()
    try:
        r = subprocess.run(argv, cwd=str(cwd), env=ENV, capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace")
        dt = round(time.perf_counter() - t0, 2)
        return {"rc": r.returncode, "duration_s": dt, "stdout": r.stdout, "stderr": r.stderr, "timed_out": False}
    except subprocess.TimeoutExpired as exc:
        dt = round(time.perf_counter() - t0, 2)
        return {"rc": 124, "duration_s": dt, "stdout": str(exc.stdout or ""), "stderr": str(exc.stderr or ""), "timed_out": True}


def _extract_test_lines(stdout: str) -> tuple[list[str], list[str]]:
    passes: list[str] = []
    fails: list[str] = []
    for ln in stdout.splitlines():
        s = ln.strip()
        if s.startswith("PASS "):
            passes.append(s)
        elif s.startswith("FAIL "):
            fails.append(s)
    return passes, fails


def _run_suite_3x() -> dict[str, Any]:
    runs: list[dict[str, Any]] = []
    pass_sets: list[set[str]] = []
    for idx in range(1, 4):
        print(f"[repro] Running full suite {idx}/3 ...", flush=True)
        res = _run([sys.executable, "-B", "scripts/install_antigravity.py", "--test"], timeout=900)
        passes, fails = _extract_test_lines(res["stdout"])
        pass_sets.append(set(passes))
        m_sum = re.search(r"(\d+)\s+passed,\s*(\d+)\s+failed", res["stdout"])
        summary_passed = int(m_sum.group(1)) if m_sum else len(passes)
        summary_failed = int(m_sum.group(2)) if m_sum else len(fails)
        entry = {
            "run": idx,
            "rc": res["rc"],
            "timed_out": res["timed_out"],
            "duration_s": res["duration_s"],
            "passed": summary_passed,
            "failed": summary_failed,
            "pass_line_count": len(passes),
            "fail_lines": fails,
            "stderr_tail": res["stderr"][-400:] if res["stderr"] else "",
        }
        runs.append(entry)
        print(f"[repro] Run {idx}/3: rc={res['rc']} passed={summary_passed} failed={summary_failed} duration_s={res['duration_s']}", flush=True)

    diff_1_2 = sorted(pass_sets[0] ^ pass_sets[1])
    diff_2_3 = sorted(pass_sets[1] ^ pass_sets[2])
    diff_1_3 = sorted(pass_sets[0] ^ pass_sets[2])
    all_pass = all(r["rc"] == 0 and r["failed"] == 0 and not r["timed_out"] for r in runs)
    zero_flaky = (len(diff_1_2) == 0 and len(diff_2_3) == 0 and len(diff_1_3) == 0)
    return {
        "all_3_passed": all_pass,
        "zero_flaky_diff": zero_flaky,
        "symmetric_diffs": {"r1_vs_r2": diff_1_2, "r2_vs_r3": diff_2_3, "r1_vs_r3": diff_1_3},
        "runs": runs,
    }


def _check_determinism_3x() -> dict[str, Any]:
    from v9_intelligence import ProjectIntelligence
    from v9_router import AdaptiveIntelligenceRouter

    ast_runs: list[dict[str, Any]] = []
    router_runs: list[dict[str, Any]] = []
    for _ in range(3):
        pi = ProjectIntelligence(REPO_ROOT)
        scan = pi.scan(force_refresh=True)
        ctx = pi.retrieve_relevant_context("dag orchestrator security verifier", max_chars=2500, top_k=5)
        ast_runs.append({
            "fingerprint": scan["fingerprint"],
            "file_count": scan["file_count"],
            "cycles": len(scan["cycles"]),
            "exact_repo_chars": ctx.get("exact_repo_chars"),
            "selected_files_full_chars": ctx.get("selected_files_full_chars"),
            "summary_index_chars": ctx.get("summary_index_chars"),
            "file_selection_reduction_pct": ctx.get("file_selection_reduction_pct"),
            "summary_index_reduction_pct": ctx.get("summary_index_reduction_pct"),
        })
        rt = AdaptiveIntelligenceRouter()
        sel = rt.select(task_kind="code", complexity=2, deterministic_capable=True).to_dict()
        router_runs.append({
            "route_id": sel.get("route_id"),
            "kind": sel.get("kind"),
            "cost_per_1k_usd": sel.get("cost_per_1k_usd"),
            "local": sel.get("local"),
            "fallback_chain": sel.get("fallback_chain"),
        })
    ast_det = all(r == ast_runs[0] for r in ast_runs) and ast_runs[0]["cycles"] == 0
    rt_det = all(r == router_runs[0] for r in router_runs)
    return {
        "ast_deterministic": ast_det,
        "router_deterministic": rt_det,
        "ast_runs": ast_runs,
        "router_runs": router_runs,
    }


def _check_isolated_installs() -> dict[str, Any]:
    results: dict[str, Any] = {}
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        # Lean install
        lean_dir = tmp / "lean_ws"
        lean_dir.mkdir(parents=True, exist_ok=True)
        r_lean = _run([sys.executable, "-B", "scripts/install_antigravity.py", "--into", str(lean_dir), "--profile", "lean"], timeout=120)
        lean_skills = len(list((lean_dir / ".agents" / "skills").glob("*/SKILL.md"))) if (lean_dir / ".agents" / "skills").is_dir() else 0
        lean_agents = len(list((lean_dir / ".agents" / "agents").glob("*.md"))) if (lean_dir / ".agents" / "agents").is_dir() else 0
        r_lean_val = _run([sys.executable, "-B", str(lean_dir / ".agents" / "skills" / "harness-doctor" / "scripts" / "validate.py")], cwd=lean_dir, timeout=60) if lean_skills else {"rc": 1}
        r_lean_v9 = _run([sys.executable, "-B", str(lean_dir / ".agents" / "scripts" / "harness_cli.py"), "v9", "status"], cwd=lean_dir, timeout=60) if (lean_dir / ".agents" / "scripts" / "harness_cli.py").is_file() else {"rc": 1}
        results["lean"] = {
            "install_rc": r_lean["rc"],
            "skills": lean_skills,
            "agents": lean_agents,
            "validate_rc": r_lean_val["rc"],
            "v9_status_rc": r_lean_v9["rc"],
            "ok": r_lean["rc"] == 0 and lean_skills == 10 and lean_agents == 6 and r_lean_val["rc"] == 0 and r_lean_v9["rc"] == 0,
        }

        # Enterprise install
        ent_dir = tmp / "ent_ws"
        ent_dir.mkdir(parents=True, exist_ok=True)
        r_ent = _run([sys.executable, "-B", "scripts/install_antigravity.py", "--into", str(ent_dir), "--profile", "enterprise"], timeout=120)
        ent_skills = len(list((ent_dir / ".agents" / "skills").glob("*/SKILL.md"))) if (ent_dir / ".agents" / "skills").is_dir() else 0
        ent_agents = len(list((ent_dir / ".agents" / "agents").glob("*.md"))) if (ent_dir / ".agents" / "agents").is_dir() else 0
        r_ent_val = _run([sys.executable, "-B", str(ent_dir / ".agents" / "skills" / "harness-doctor" / "scripts" / "validate.py")], cwd=ent_dir, timeout=60) if ent_skills else {"rc": 1}
        r_ent_v9c = _run([sys.executable, "-B", str(ent_dir / ".agents" / "scripts" / "harness_cli.py"), "v9", "cycles"], cwd=ent_dir, timeout=60) if (ent_dir / ".agents" / "scripts" / "harness_cli.py").is_file() else {"rc": 1}
        results["enterprise"] = {
            "install_rc": r_ent["rc"],
            "skills": ent_skills,
            "agents": ent_agents,
            "validate_rc": r_ent_val["rc"],
            "v9_cycles_rc": r_ent_v9c["rc"],
            "ok": r_ent["rc"] == 0 and ent_skills == 59 and ent_agents == 17 and r_ent_val["rc"] == 0 and r_ent_v9c["rc"] == 0,
        }

        # Plugin ZIP inspection & --ide-into
        zips = sorted((REPO_ROOT / "release").glob("it-engine-lab-plugin-*.zip")) if (REPO_ROOT / "release").is_dir() else []
        if zips:
            zp = zips[-1]
            ext_dir = tmp / "zip_ext"
            with zipfile.ZipFile(zp, "r") as zf:
                names = zf.namelist()
                zf.extractall(ext_dir)
            has_pyc = any("__pycache__" in n or n.endswith(".pyc") for n in names)
            ide_dir = tmp / "ide_ws"
            ide_dir.mkdir(parents=True, exist_ok=True)
            r_ide = _run([sys.executable, "-B", "scripts/install_antigravity.py", "--ide-into", str(ide_dir), "--profile", "enterprise"], timeout=120)
            results["plugin_zip"] = {
                "zip": str(zp.name),
                "entries": len(names),
                "has_pyc": has_pyc,
                "ide_into_rc": r_ide["rc"],
                "ok": (not has_pyc) and r_ide["rc"] == 0,
            }
        else:
            ide_dir = tmp / "ide_ws"
            ide_dir.mkdir(parents=True, exist_ok=True)
            r_ide = _run([sys.executable, "-B", "scripts/install_antigravity.py", "--ide-into", str(ide_dir), "--profile", "enterprise"], timeout=120)
            results["plugin_zip"] = {"zip": None, "ide_into_rc": r_ide["rc"], "note": "no release/*.zip present locally", "ok": r_ide["rc"] == 0}

    return results


def _check_v83_and_v9_continuity() -> dict[str, Any]:
    checks: dict[str, Any] = {}
    r_doc = _run([sys.executable, "-B", "scripts/install_antigravity.py", "--check"], timeout=120)
    checks["doctor_check"] = {"rc": r_doc["rc"], "duration_s": r_doc["duration_s"], "ok": r_doc["rc"] == 0}

    r_eval = _run([sys.executable, "-B", "scripts/run_evals_offline.py"], timeout=120)
    checks["evals_offline"] = {"rc": r_eval["rc"], "duration_s": r_eval["duration_s"], "ok": r_eval["rc"] == 0}

    r_docs = _run([sys.executable, "-B", "scripts/harness_cli.py", "docs", "audit", "--json"], timeout=120)
    docs_ok = r_docs["rc"] == 0
    docs_meta: dict[str, Any] = {}
    try:
        docs_meta = json.loads(r_docs["stdout"])
        docs_ok = docs_ok and bool(docs_meta.get("ok", True))
    except Exception:
        pass
    checks["docs_audit"] = {"rc": r_docs["rc"], "ok": docs_ok, "issues": docs_meta.get("issue_count", docs_meta.get("issues"))}

    r_aud = _run([sys.executable, "-B", "scripts/harness_cli.py", "audit", "--json"], timeout=120)
    aud_score = None
    try:
        aud_json = json.loads(r_aud["stdout"])
        aud_score = f"{aud_json.get('overall_score')}/{aud_json.get('max_score')} ({aud_json.get('grade')})"
    except Exception:
        pass
    checks["harness_audit"] = {"rc": r_aud["rc"], "score": aud_score, "ok": r_aud["rc"] == 0}

    r_drift = _run([sys.executable, "-B", "scripts/harness_cli.py", "drift", "--json"], timeout=120)
    drift_cnt = None
    checked_cnt = None
    try:
        dj = json.loads(r_drift["stdout"])
        drift_cnt = dj.get("drift_count")
        checked_cnt = dj.get("checked_files")
    except Exception:
        pass
    checks["drift"] = {"rc": r_drift["rc"], "checked_files": checked_cnt, "drift_count": drift_cnt, "ok": r_drift["rc"] == 0 and drift_cnt == 0}

    r_v9 = _run([sys.executable, "-B", "research/v9/prototype/tests/test_v9_suite.py"], timeout=120)
    checks["test_v9_suite"] = {"rc": r_v9["rc"], "duration_s": r_v9["duration_s"], "ok": r_v9["rc"] == 0}

    # Office assets <220L check
    office_dir = REPO_ROOT / "scripts" / "office_web"
    if not office_dir.is_dir():
        office_dir = REPO_ROOT / ".agents" / "assets" / "office"
    office_files = sorted(office_dir.rglob("*")) if office_dir.is_dir() else []
    office_files = [f for f in office_files if f.is_file() and f.suffix in {".html", ".js", ".css"}]
    max_lines = 0
    over_220: list[str] = []
    for f in office_files:
        lc = len(f.read_text(encoding="utf-8", errors="replace").splitlines())
        max_lines = max(max_lines, lc)
        if lc >= 220:
            over_220.append(f"{f.name}:{lc}")
    checks["office_hygiene"] = {"files": len(office_files), "max_lines": max_lines, "over_220": over_220, "ok": len(office_files) > 0 and len(over_220) == 0}

    # MCP compact tools (4) & internal/dispatch handlers + HTTP /api/v9/ endpoints
    import office_mcp_schema
    import office_mcp_handlers
    tools = office_mcp_schema.tools_definition()
    surface = office_mcp_schema.measure_mcp_surface()
    legacy = office_mcp_handlers._OP_DISPATCH
    http_src = (REPO_ROOT / "scripts" / "office_http_server.py").read_text(encoding="utf-8")
    v9_routes = sorted(set(re.findall(r"/api/v9/[a-zA-Z0-9_/-]+", http_src)))
    checks["mcp_http_contracts"] = {
        "compact_mcp_tools": len(tools),
        "internal_handlers_declared": surface.get("handlers_internal"),
        "schema_bytes": surface.get("schema_bytes"),
        "dispatch_ops": len(legacy) if isinstance(legacy, dict) else 0,
        "v9_http_routes": v9_routes,
        "ok": len(tools) == 4 and len(v9_routes) >= 1 and len(legacy) >= 20,
    }
    return checks


def main() -> int:
    print("[repro] Starting IT-ENGINE v9.0 RC Reproducibility & Compatibility Suite", flush=True)
    det = _check_determinism_3x()
    print(f"[repro] Determinism 3x: ast={det['ast_deterministic']} router={det['router_deterministic']}", flush=True)
    iso = _check_isolated_installs()
    print(f"[repro] Isolated installs: lean={iso['lean']['ok']} ent={iso['enterprise']['ok']} zip={iso['plugin_zip']['ok']}", flush=True)
    cont = _check_v83_and_v9_continuity()
    print(f"[repro] Continuity checks: { {k: v.get('ok') for k, v in cont.items()} }", flush=True)
    suite = _run_suite_3x()

    overall_ok = (
        suite["all_3_passed"]
        and suite["zero_flaky_diff"]
        and det["ast_deterministic"]
        and det["router_deterministic"]
        and all(v.get("ok") for v in iso.values())
        and all(v.get("ok") for v in cont.values())
    )
    payload = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "python": sys.version,
        "platform": sys.platform,
        "overall_ok": overall_ok,
        "suite_3x": suite,
        "determinism_3x": det,
        "isolated_installs": iso,
        "continuity": cont,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"== RC Reproducibility Complete: overall_ok={overall_ok} ==", flush=True)
    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

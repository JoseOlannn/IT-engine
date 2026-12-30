#!/usr/bin/env python3
"""Standalone Linux regression & compatibility runner for IT-ENGINE v9.0 RC gate.

Executes all 12 required checks in the live environment (never reusing cached Windows results):
1. test_v9_suite.py
2. install_antigravity.py --test (full 293-test suite)
3. install_antigravity.py --check (doctor)
4. run_evals_offline.py
5. harness_cli.py docs audit --json
6. harness_cli.py gate check --strict
7. harness_cli.py drift --json
8. harness_cli.py audit --json
9. CLI (v9 status, v9 cycles)
10. HTTP (/api/v9/*) & MCP (4 compact / 20 internal / 27 dispatch ops)
11. Office web hygiene (<220L)
12. Isolated lean (10/6) & enterprise (59/17) installs
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_OUT = REPO_ROOT / "research" / "v9" / "evidence" / "rc" / "compat-linux.json"
sys.path.insert(0, str(REPO_ROOT / "scripts"))

ENV = dict(os.environ)
ENV["PYTHONDONTWRITEBYTECODE"] = "1"
ENV["PYTHONUTF8"] = "1"
ENV["IT_ENGINE_LAB_AUTO_HANDOFF"] = "0"


def _run(argv: list[str], *, cwd: Path = REPO_ROOT, timeout: int = 900) -> dict[str, Any]:
    t0 = time.perf_counter()
    try:
        r = subprocess.run(argv, cwd=str(cwd), env=ENV, capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace")
        return {"rc": r.returncode, "duration_s": round(time.perf_counter() - t0, 2), "stdout": r.stdout, "stderr": r.stderr, "timed_out": False}
    except subprocess.TimeoutExpired:
        return {"rc": 124, "duration_s": round(time.perf_counter() - t0, 2), "stdout": "", "stderr": "timeout", "timed_out": True}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    args = ap.parse_args()

    run_id = os.environ.get("GITHUB_RUN_ID") or datetime.now(timezone.utc).strftime("local-%Y%m%dT%H%M%SZ")
    checks: dict[str, Any] = {}

    def rec(name: str, res: dict[str, Any], *, extra: dict[str, Any] | None = None, ok_override: bool | None = None) -> None:
        ok = (res["rc"] == 0 and not res["timed_out"]) if ok_override is None else ok_override
        entry = {"ok": bool(ok), "rc": res["rc"], "duration_s": res["duration_s"]}
        if extra:
            entry.update(extra)
        checks[name] = entry
        print(f"[compat] {name}: ok={entry['ok']} rc={res['rc']} ({res['duration_s']}s)", flush=True)

    rec("1_test_v9_suite", _run([sys.executable, "-B", "research/v9/prototype/tests/test_v9_suite.py"], timeout=180))
    r_full = _run([sys.executable, "-B", "scripts/install_antigravity.py", "--test"], timeout=900)
    m_sum = re.search(r"(\d+)\s+passed,\s*(\d+)\s+failed", r_full["stdout"])
    rec("2_full_harness_suite", r_full, extra={"passed": int(m_sum.group(1)) if m_sum else None, "failed": int(m_sum.group(2)) if m_sum else None})
    rec("3_doctor_check", _run([sys.executable, "-B", "scripts/install_antigravity.py", "--check"], timeout=120))
    rec("4_evals_offline", _run([sys.executable, "-B", "scripts/run_evals_offline.py"], timeout=120))
    rec("5_docs_audit", _run([sys.executable, "-B", "scripts/harness_cli.py", "docs", "audit", "--json"], timeout=120))
    rec("6_strict_gate", _run([sys.executable, "-B", "scripts/harness_cli.py", "gate", "check", "--strict"], timeout=120))

    r_drift = _run([sys.executable, "-B", "scripts/harness_cli.py", "drift", "--json"], timeout=120)
    d_cnt = None
    try:
        dj = json.loads(r_drift["stdout"])
        d_cnt = dj.get("drift_count")
    except Exception:
        pass
    rec("7_drift_audit", r_drift, extra={"drift_count": d_cnt}, ok_override=(r_drift["rc"] == 0 and d_cnt == 0))

    r_aud = _run([sys.executable, "-B", "scripts/harness_cli.py", "audit", "--json"], timeout=120)
    aud_score = None
    try:
        aj = json.loads(r_aud["stdout"])
        aud_score = f"{aj.get('overall_score')}/{aj.get('max_score')} ({aj.get('grade')})"
    except Exception:
        pass
    rec("8_harness_audit", r_aud, extra={"score": aud_score})

    r_cli_s = _run([sys.executable, "-B", "scripts/harness_cli.py", "v9", "status"], timeout=60)
    r_cli_c = _run([sys.executable, "-B", "scripts/harness_cli.py", "v9", "cycles"], timeout=60)
    rec("9_cli_v9", r_cli_s, extra={"cycles_rc": r_cli_c["rc"]}, ok_override=(r_cli_s["rc"] == 0 and r_cli_c["rc"] == 0))

    import office_mcp_handlers
    import office_mcp_schema
    tools = office_mcp_schema.tools_definition()
    surf = office_mcp_schema.measure_mcp_surface()
    legacy = office_mcp_handlers._OP_DISPATCH
    http_src = (REPO_ROOT / "scripts" / "office_http_server.py").read_text(encoding="utf-8")
    routes = sorted(set(re.findall(r"/api/v9/[a-zA-Z0-9_/-]+", http_src)))
    checks["10_http_mcp_contracts"] = {
        "ok": len(tools) == 4 and len(legacy) >= 20 and len(routes) >= 3,
        "compact_tools": len(tools),
        "internal_handlers": surf.get("handlers_internal"),
        "dispatch_ops": len(legacy),
        "v9_http_routes": routes,
    }
    print(f"[compat] 10_http_mcp_contracts: ok={checks['10_http_mcp_contracts']['ok']}", flush=True)

    office_dir = REPO_ROOT / ".agents" / "assets" / "office"
    ofiles = [f for f in sorted(office_dir.rglob("*")) if f.is_file() and f.suffix in {".html", ".js", ".css"}] if office_dir.is_dir() else []
    over_220 = [f.name for f in ofiles if len(f.read_text(encoding="utf-8", errors="replace").splitlines()) >= 220]
    checks["11_office_hygiene"] = {"ok": len(ofiles) > 0 and len(over_220) == 0, "files": len(ofiles), "over_220": over_220}
    print(f"[compat] 11_office_hygiene: ok={checks['11_office_hygiene']['ok']}", flush=True)

    iso_ok = True
    iso_detail: dict[str, Any] = {}
    with tempfile.TemporaryDirectory() as td:
        for prof, exp_s, exp_a in [("lean", 10, 6), ("enterprise", 59, 17)]:
            tgt = Path(td) / prof
            tgt.mkdir(parents=True, exist_ok=True)
            ri = _run([sys.executable, "-B", "scripts/install_antigravity.py", "--into", str(tgt), "--profile", prof], timeout=120)
            ns = len(list((tgt / ".agents" / "skills").glob("*/SKILL.md"))) if (tgt / ".agents" / "skills").is_dir() else 0
            na = len(list((tgt / ".agents" / "agents").glob("*.md"))) if (tgt / ".agents" / "agents").is_dir() else 0
            rv = _run([sys.executable, "-B", str(tgt / ".agents" / "skills" / "harness-doctor" / "scripts" / "validate.py")], cwd=tgt, timeout=60) if ns else {"rc": 1}
            ok_p = ri["rc"] == 0 and ns == exp_s and na == exp_a and rv["rc"] == 0
            iso_detail[prof] = {"ok": ok_p, "skills": ns, "agents": na, "install_rc": ri["rc"], "validate_rc": rv["rc"]}
            iso_ok = iso_ok and ok_p
    checks["12_isolated_installs"] = {"ok": iso_ok, **iso_detail}
    print(f"[compat] 12_isolated_installs: ok={iso_ok}", flush=True)

    overall = all(v.get("ok") is True for v in checks.values())
    payload = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "run_id": run_id,
        "host_os": platform.platform(),
        "kernel": platform.release(),
        "python": platform.python_version(),
        "overall_ok": overall,
        "checks": checks,
    }
    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"== Linux Compatibility Complete: overall_ok={overall} ==", flush=True)
    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())

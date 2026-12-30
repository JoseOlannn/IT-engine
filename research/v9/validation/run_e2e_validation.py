#!/usr/bin/env python3
"""End-to-end integration validation across CLI, HTTP, MCP, Memory, Router & Checkpoints."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
OUT_JSON = REPO_ROOT / "research" / "v9" / "evidence" / "e2e-validation.json"
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import office_http_server  # noqa: E402
import office_mcp_server  # noqa: E402
from v9_core import DagOrchestrator, EngineeringControlCenter, TaskSpec  # noqa: E402
from v9_router import AdaptiveIntelligenceRouter, OutcomeTracker  # noqa: E402


def main() -> int:
    flows: list[dict[str, Any]] = []

    def add(name: str, ok: bool, detail: dict[str, Any]) -> None:
        flows.append({"flow": name, "passed": bool(ok), "detail": detail})
        print(f"{'PASS' if ok else 'FAIL'} [e2e] {name}")

    with tempfile.TemporaryDirectory() as td:
        ws = Path(td) / "ws"
        (ws / "harness" / "state").mkdir(parents=True)
        (ws / "harness" / "state" / "PROGRESS.md").write_text("---\nproject: e2e-v9\nslug: e2e-v9\nphase: 1\n---\n", encoding="utf-8", newline="\n")
        (ws / "sample.py").write_text("def greet(): return 'hi'\n", encoding="utf-8", newline="\n")
        (ws / "tests").mkdir()
        (ws / "tests" / "test_sample.py").write_text("import unittest\nfrom sample import greet\nclass T(unittest.TestCase):\n    def test_g(self): self.assertEqual(greet(), 'hi')\n", encoding="utf-8", newline="\n")

        # 1. CLI -> Core -> Planner -> Execution -> Verifier
        cli = REPO_ROOT / "scripts" / "harness_cli.py"
        r_pl = subprocess.run([sys.executable, "-B", str(cli), "v9", "plan", "sample greet", "--workspace", str(ws), "--state-dir", str(ws / "st")], capture_output=True, text=True)
        r_vr = subprocess.run([sys.executable, "-B", str(cli), "v9", "verify", "sample.py", "--workspace", str(ws), "--state-dir", str(ws / "st")], capture_output=True, text=True)
        pl_j = json.loads(r_pl.stdout) if r_pl.returncode == 0 else {}
        vr_j = json.loads(r_vr.stdout) if r_vr.returncode == 0 else {}
        cc = EngineeringControlCenter(ws, state_dir=ws / "st")
        specs = [TaskSpec("E1", "verify sample", ["sample.py"], ["tests pass"])]
        run_res = cc.orchestrator.run("e2e-cli", specs, lambda sp: {"ok": True, "workspace_root": ws, "test_argv": [sys.executable, "-B", "-m", "unittest", "tests/test_sample.py"], "protected_tests": ["tests/test_sample.py"]})
        add("cli_core_planner_exec_verifier", r_pl.returncode == 0 and r_vr.returncode == 0 and vr_j.get("ok") is True and run_res["ok"] is True and run_res["tasks"]["E1"]["state"] == "COMPLETED", {"plan_tasks": pl_j.get("task_count"), "static_ok": vr_j.get("ok"), "run_status": run_res["status"]})

        # 2. HTTP -> Core -> result + CSRF guard
        srv = office_http_server.create_office_http_server(str(ws), port=0)
        port = int(srv.server_port)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            st = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/api/v9/status", timeout=15).read().decode("utf-8"))
            req_pl = urllib.request.Request(f"http://127.0.0.1:{port}/api/v9/plan", data=json.dumps({"objective": "sample greet"}).encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
            h_pl = json.loads(urllib.request.urlopen(req_pl, timeout=15).read().decode("utf-8"))
            csrf_code = 0
            try:
                req_bad = urllib.request.Request(f"http://127.0.0.1:{port}/api/v9/plan", data=b'{"objective":"evil"}', headers={"Content-Type": "application/json", "Origin": "https://evil.example"}, method="POST")
                urllib.request.urlopen(req_bad, timeout=5)
            except urllib.error.HTTPError as he:
                csrf_code = he.code
            add("http_core_and_csrf", st.get("ok") is True and h_pl.get("ok") is True and h_pl.get("task_count") == 3 and csrf_code == 403, {"status_ok": st.get("ok"), "plan_tasks": h_pl.get("task_count"), "csrf_http_code": csrf_code})
        finally:
            srv.shutdown()
            srv.server_close()

        # 3. MCP compact dispatcher -> Core -> result + invalid param check
        m_st = office_mcp_server.handle_tool_call("office_audit", {"op": "v9_status", "workspace_path": str(ws)})
        m_pl = office_mcp_server.handle_tool_call("office_action", {"op": "v9_plan", "objective": "sample", "workspace_path": str(ws)})
        m_vf = office_mcp_server.handle_tool_call("office_audit", {"op": "v9_verify", "files": ["sample.py"], "workspace_path": str(ws)})
        add("mcp_core_dispatch", (not m_st.get("isError")) and (not m_pl.get("isError")) and (not m_vf.get("isError")), {"status_err": m_st.get("isError"), "plan_err": m_pl.get("isError"), "verify_err": m_vf.get("isError")})

        # 4. Memory -> persistence -> retrieval
        cc.memory.put("verified_solution", "greet-fix", {"summary": "sample greet verified"}, source="qa", evidence_id="EV-E2E", tags=["greet"])
        cc_reload = EngineeringControlCenter(ws, state_dir=ws / "st")
        hits = cc_reload.memory.query("verified_solution", text="greet")
        add("memory_persist_and_retrieve", len(hits) == 1 and hits[0]["provenance"]["evidence_id"] == "EV-E2E", {"hits": len(hits)})

        # 5. Router -> failure tracking -> fallback
        tr = OutcomeTracker(ws / "outcomes.jsonl")
        tr.record("coding", "economy_model", ok=False)
        tr.record("coding", "economy_model", ok=False)
        rt = AdaptiveIntelligenceRouter(tr)
        choice = rt.select(task_kind="coding", complexity=3, env={})
        add("router_outcome_fallback", choice.route_id != "economy_model" and len(choice.fallback_chain) >= 1, {"chosen": choice.route_id, "chain": choice.fallback_chain})

        # 6. Checkpoint -> interruption -> resume
        cnt = {"A": 0, "B": 0}
        def _exec_ck(sp: TaskSpec) -> dict[str, Any]:
            cnt[sp.id] += 1
            if sp.id == "B" and cnt["B"] == 1:
                return {"ok": False, "error": "interrupted"}
            return {"ok": True, "evidence_verified": True}

        o1 = DagOrchestrator(ws, checkpoint_path=ws / "e2e_ckpt.json")
        r_f = o1.run("e2e-ck", [TaskSpec("A", "a", ["a.py"], ["ok"]), TaskSpec("B", "b", ["b.py"], ["ok"], depends_on=["A"], max_retries=0)], _exec_ck)
        o2 = DagOrchestrator(ws, checkpoint_path=ws / "e2e_ckpt.json")
        r_s = o2.run("e2e-ck", [TaskSpec("A", "a", ["a.py"], ["ok"]), TaskSpec("B", "b", ["b.py"], ["ok"], depends_on=["A"], max_retries=0)], _exec_ck, resume_from_checkpoint=True)
        add("checkpoint_interrupt_resume", (not r_f["ok"]) and r_s["ok"] and r_s["skipped_resumed_tasks"] == ["A"] and cnt["A"] == 1, {"counts": cnt, "skipped": r_s["skipped_resumed_tasks"]})

    passed = sum(1 for f in flows if f["passed"])
    total = len(flows)
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps({"passed": passed, "failed": total - passed, "total": total, "flows": flows}, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"== E2E Validation: {passed}/{total} passed ==")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())

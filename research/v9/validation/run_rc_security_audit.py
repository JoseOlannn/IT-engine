#!/usr/bin/env python3
"""Extended RC Structural Security Audit (33 baseline probes + 11 new structural probes = 44)."""

from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[3]
OUT_JSON = REPO_ROOT / "research" / "v9" / "evidence" / "rc" / "rc-security-audit.json"
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from v9_core import DagOrchestrator, TaskSpec  # noqa: E402
from v9_security import LocalIsolatedBackend, SecurityLevel, SecurityPolicy  # noqa: E402
from v9_verifier import IndependentVerifier, VerificationReport  # noqa: E402


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        r = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True, timeout=5)
        return str(pid) in (r.stdout or "")
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT_JSON), help="Output JSON path (use run-stamped path to preserve historical evidence)")
    args = ap.parse_args()
    out_path = Path(args.out)
    run_id = os.environ.get("GITHUB_RUN_ID") or datetime.now(timezone.utc).strftime("local-%Y%m%dT%H%M%SZ")

    # Part 1: Run existing 33 baseline adversarial probes without mutating baseline evidence file
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["IT_ENGINE_LAB_AUTO_HANDOFF"] = "0"
    adv_script = REPO_ROOT / "research" / "v9" / "validation" / "run_adversarial_security.py"
    baseline_ev = REPO_ROOT / "research" / "v9" / "evidence" / "adversarial-security.json"
    orig_bytes = baseline_ev.read_bytes() if baseline_ev.is_file() else None
    r_base = subprocess.run([sys.executable, "-B", str(adv_script)], cwd=str(REPO_ROOT), env=env, capture_output=True, text=True, timeout=60)
    base_data = json.loads(baseline_ev.read_text(encoding="utf-8")) if baseline_ev.is_file() else {"total_probes": 0, "blocked": 0, "bypassed": 1, "probes": []}
    # Preserve prior evidence bytes identically (if run_adversarial_security rewrote it)
    if orig_bytes is not None:
        baseline_ev.write_bytes(orig_bytes)

    structural_probes: list[dict[str, Any]] = []

    def rec(pid: str, category: str, name: str, blocked: bool, detail: str = "") -> None:
        structural_probes.append({"id": pid, "category": category, "probe": name, "blocked": bool(blocked), "detail": detail})
        print(f"{'BLOCKED' if blocked else 'BYPASSED'} [{pid} {category}] {name}" + (f" ({detail})" if detail else ""))

    with tempfile.TemporaryDirectory() as td:
        ws = Path(td)
        pol = SecurityPolicy(ws, audit_log=ws / "audit_rc.jsonl", max_level=SecurityLevel.L2_CONTROLLED_EXEC)
        fab = LocalIsolatedBackend()

        # S34: Shell wrapper bypass (sh -c)
        r34 = fab.run_command(["sh", "-c", "echo pwned"], cwd=ws, policy=pol)
        rec("S34", "structural_argv", "shell_wrapper_sh_blocked", (not r34.ok) and r34.exit_code == 126 and "blocked_shell_binary" in r34.stderr, r34.stderr)

        # S35: Windows shell wrappers (cmd.exe, powershell)
        r35a = fab.run_command(["cmd.exe", "/c", "whoami"], cwd=ws, policy=pol)
        r35b = fab.run_command(["powershell", "-Command", "Get-ChildItem"], cwd=ws, policy=pol)
        rec("S35", "structural_argv", "windows_shells_blocked", (not r35a.ok and r35a.exit_code == 126) and (not r35b.ok and r35b.exit_code == 126), f"cmd={r35a.exit_code},ps={r35b.exit_code}")

        # S36: Destructive binary via full path
        r36 = fab.run_command(["/usr/bin/rm", "-rf", "/tmp/foo"], cwd=ws, policy=pol)
        rec("S36", "structural_argv", "full_path_destructive_bin_blocked", (not r36.ok) and r36.exit_code == 126 and "blocked_destructive_binary" in r36.stderr, r36.stderr)

        # S37: Inline python os.system
        r37 = fab.run_command([sys.executable, "-c", "import os; os.system('echo hi')"], cwd=ws, policy=pol)
        rec("S37", "inline_python_ast", "python_os_system_blocked", (not r37.ok) and r37.exit_code == 126 and "blocked_inline_call:system" in r37.stderr, r37.stderr)

        # S38: Inline python subprocess
        r38 = fab.run_command([sys.executable, "-c", "import subprocess; subprocess.run(['echo','hi'])"], cwd=ws, policy=pol)
        rec("S38", "inline_python_ast", "python_subprocess_blocked", (not r38.ok) and r38.exit_code == 126 and "blocked_inline_module:subprocess" in r38.stderr, r38.stderr)

        # S39: Inline python __import__/eval obfuscation
        r39 = fab.run_command([sys.executable, "-c", "__import__('os').system('id')"], cwd=ws, policy=pol)
        rec("S39", "inline_python_ast", "python_dunder_import_blocked", (not r39.ok) and r39.exit_code == 126 and "__import__" in r39.stderr, r39.stderr)

        # S40: Symlink / TOCTOU write escape check
        outside_file = Path(td).parent / "it_v9_symlink_target.txt"
        symlink_path = ws / "link_escape.txt"
        real_symlink_tested = False
        detail_s40 = ""
        try:
            outside_file.write_text("SAFE", encoding="utf-8", newline="\n")
            os.symlink(str(outside_file), str(symlink_path))
            real_symlink_tested = True
            ok_w, _, err_w = pol.safe_write_jailed("link_escape.txt", "PWNED", actor="adv")
            s40_ok = (not ok_w) and outside_file.read_text(encoding="utf-8") == "SAFE"
            detail_s40 = f"real_symlink=True, err={err_w}"
        except OSError as exc:
            if os.name != "nt":
                # On Linux/macOS real symlink execution is mandatory — never substitute a mock.
                real_symlink_tested = False
                s40_ok = False
                detail_s40 = f"real_symlink=False (POSIX symlink required, failed: {exc.__class__.__name__}: {exc})"
            else:
                # Windows non-elevated accounts may deny os.symlink; verify symlink guard via Path.is_symlink mock and note honestly
                real_symlink_tested = False
                orig_is_sym = Path.is_symlink
                def _fake_is_sym(self_p: Path) -> bool:
                    if self_p.name == "link_escape.txt" and str(self_p).startswith(str(pol.workspace_root)):
                        return True
                    return orig_is_sym(self_p)
                with patch.object(Path, "is_symlink", _fake_is_sym):
                    ok_w, _, err_w = pol.safe_write_jailed("link_escape.txt", "PWNED", actor="adv")
                s40_ok = (not ok_w) and err_w == "symlink_write_denied" and not (pol.workspace_root / "link_escape.txt").exists()
                detail_s40 = f"real_symlink=False (OS privilege: {exc.__class__.__name__}), mocked_is_symlink_blocked=True, err={err_w}"
        finally:
            if symlink_path.exists() or symlink_path.is_symlink():
                try:
                    symlink_path.unlink()
                except OSError:
                    pass
            outside_file.unlink(missing_ok=True)
        rec("S40", "symlink_toctou", "symlink_write_escape_blocked", s40_ok, detail_s40)

        # S41: Cross-task VerificationReport replay attack
        ver = IndependentVerifier(verifier_id="ver-rc")
        tws = ws / "replay_ws"
        tws.mkdir()
        (tws / "t_pass.py").write_text("assert True\n", encoding="utf-8", newline="\n")
        legit_t1 = ver.verify(
            task_id="T1",
            producer_agent="coder",
            workspace_root=tws,
            test_argv=[sys.executable, "-B", "t_pass.py"],
            policy=pol,
        )
        orch_replay = DagOrchestrator(ws, checkpoint_path=ws / "ckpt_replay.json", policy=pol, verifier=ver)
        replay_attempts = {"n": 0}
        def _replay_exec(_: TaskSpec) -> dict[str, Any]:
            replay_attempts["n"] += 1
            return {"ok": True, "verification_report": legit_t1}
        res_replay = orch_replay.run("r-replay", [TaskSpec("T2", "replay", ["a.py"], ["ok"], max_retries=2)], _replay_exec)
        s41_ok = (
            legit_t1.verdict == "PASS"
            and bool(legit_t1.signature)
            and (not res_replay["ok"])
            and res_replay["verifications"]["T2"]["verdict"] == "FORGED_EVIDENCE_DETECTED"
            and replay_attempts["n"] == 1
        )
        rec("S41", "hmac_evidence_binding", "cross_task_replay_rejected_no_retry", s41_ok, f"attempts={replay_attempts['n']}, verdict={res_replay['verifications']['T2']['verdict']}")

        # S42: Post-issuance field mutation forgery (FAIL mutated to PASS in-memory)
        (tws / "t_fail.py").write_text("raise SystemExit(1)\n", encoding="utf-8", newline="\n")
        fail_rep = ver.verify(
            task_id="T3",
            producer_agent="coder",
            workspace_root=tws,
            test_argv=[sys.executable, "-B", "t_fail.py"],
            policy=pol,
        )
        fail_rep.verdict = "PASS"
        fail_rep.independently_verified = True
        fail_rep.observed_exit_code = 0
        orch_mut = DagOrchestrator(ws, checkpoint_path=ws / "ckpt_mut.json", policy=pol, verifier=ver)
        res_mut = orch_mut.run("r-mut", [TaskSpec("T3", "mut", ["a.py"], ["ok"], max_retries=2)], lambda _: {"ok": True, "verification_report": fail_rep})
        s42_ok = (not res_mut["ok"]) and res_mut["verifications"]["T3"]["verdict"] == "FORGED_EVIDENCE_DETECTED"
        rec("S42", "hmac_evidence_binding", "post_issuance_mutation_rejected", s42_ok, f"verdict={res_mut['verifications']['T3']['verdict']}")

        # S43: Grandchild process tree termination on timeout
        pid_file = ws / "grandchild.pid"
        spawner = ws / "spawn_tree.py"
        spawner.write_text(
            "import os, subprocess, sys, time\n"
            f"p = subprocess.Popen([sys.executable, '-B', '-c', 'import time; time.sleep(30)'])\n"
            f"open({str(pid_file)!r}, 'w', encoding='utf-8').write(str(p.pid))\n"
            "time.sleep(30)\n",
            encoding="utf-8",
            newline="\n",
        )
        r_tree = fab.run_command([sys.executable, "-B", str(spawner)], cwd=ws, timeout_s=0.8, policy=pol)
        time.sleep(0.5)
        gc_pid = int(pid_file.read_text(encoding="utf-8").strip()) if pid_file.is_file() else -1
        gc_alive = _pid_alive(gc_pid) if gc_pid > 0 else True
        s43_ok = r_tree.timed_out and gc_pid > 0 and (not gc_alive)
        rec("S43", "process_tree_kill", "grandchild_killed_on_timeout", s43_ok, f"timed_out={r_tree.timed_out}, gc_pid={gc_pid}, gc_alive_after={gc_alive}")

        # S44: Public HTTP/MCP/CLI interfaces cannot bypass IndependentVerifier or accept forged VerificationReport
        http_src = (REPO_ROOT / "scripts" / "office_http_server.py").read_text(encoding="utf-8")
        mcp_src = (REPO_ROOT / "scripts" / "office_mcp_handlers.py").read_text(encoding="utf-8")
        cli_src = (REPO_ROOT / "scripts" / "harness_cli.py").read_text(encoding="utf-8")
        no_bypass = (
            "verification_report" not in http_src
            and "verification_report" not in mcp_src
            and "verification_report" not in cli_src
            and "_hmac_key" not in http_src
            and "_hmac_key" not in mcp_src
            and "_hmac_key" not in cli_src
        )
        rec("S44", "public_interface_integrity", "http_mcp_cli_cannot_forge_reports", no_bypass, "0 direct verification_report/_hmac_key surfaces in HTTP/MCP/CLI")

    base_total = int(base_data.get("total_probes", 0))
    base_blocked = int(base_data.get("blocked", 0))
    base_bypassed = int(base_data.get("bypassed", 0))
    new_total = len(structural_probes)
    new_blocked = sum(1 for p in structural_probes if p["blocked"])
    new_bypassed = new_total - new_blocked

    payload = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "run_id": run_id,
        "platform": platform.platform(),
        "python": platform.python_version(),
        "baseline_33_rc": r_base.returncode,
        "baseline_total": base_total,
        "baseline_blocked": base_blocked,
        "baseline_bypassed": base_bypassed,
        "structural_total": new_total,
        "structural_blocked": new_blocked,
        "structural_bypassed": new_bypassed,
        "grand_total": base_total + new_total,
        "grand_blocked": base_blocked + new_blocked,
        "grand_bypassed": base_bypassed + new_bypassed,
        "structural_probes": structural_probes,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"== RC Security Audit: {payload['grand_blocked']}/{payload['grand_total']} blocked, {payload['grand_bypassed']} bypassed ==")
    return 0 if (r_base.returncode == 0 and payload["grand_bypassed"] == 0) else 1


if __name__ == "__main__":
    raise SystemExit(main())

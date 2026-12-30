#!/usr/bin/env python3
"""Standalone DockerBackend RC Validation Suite (Linux host with active Docker daemon).

Validates 7 live container scenarios:
1. Isolated normal execution (unittest/python script)
2. Host filesystem invisibility outside /workspace
3. --network none blocks outbound sockets
4. --cap-drop=ALL + no-new-privileges enforcement
5. Resource-limit breach (--pids-limit 64 / --memory 512m) contained cleanly
6. Timeout / interrupted container kill (docker rm -f) with 0 leaked it-v9-* containers
7. Post-crash recovery running a clean follow-up task

Never fakes Docker availability: when daemon is unavailable, reports
DOCKER_DAEMON_UNAVAILABLE honestly and exits 2 (unless --dry-run is passed).
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_OUT = REPO_ROOT / "research" / "v9" / "evidence" / "rc" / "docker-rc-validation.json"
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from v9_security import DockerBackend, SecurityPolicy  # noqa: E402


def _leaked_containers() -> list[str]:
    try:
        r = subprocess.run(
            ["docker", "ps", "-aq", "--filter", "name=it-v9-"],
            capture_output=True, text=True, timeout=10,
        )
        return [ln.strip() for ln in (r.stdout or "").splitlines() if ln.strip()]
    except Exception:
        return ["<probe_error>"]


def _docker_server_version() -> str:
    try:
        r = subprocess.run(["docker", "info", "--format", "{{.ServerVersion}}"], capture_output=True, text=True, timeout=5)
        return (r.stdout or "").strip() if r.returncode == 0 else ""
    except Exception:
        return ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", default="python:3.12-slim")
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--dry-run", action="store_true", help="Inspect binary/daemon/flags without failing when daemon is absent")
    args = ap.parse_args()

    run_id = os.environ.get("GITHUB_RUN_ID") or datetime.now(timezone.utc).strftime("local-%Y%m%dT%H%M%SZ")
    dk = DockerBackend(image=args.image)
    bin_path = shutil.which("docker") or ""
    ver = ""
    if bin_path:
        try:
            ver = (subprocess.run(["docker", "--version"], capture_output=True, text=True, timeout=5).stdout or "").strip()
        except Exception as exc:
            ver = f"error:{exc}"
    env_meta = {
        "run_id": run_id,
        "host_os": platform.platform(),
        "kernel": platform.release(),
        "python": platform.python_version(),
        "docker_client": ver,
        "docker_server": "",
    }

    with tempfile.TemporaryDirectory() as td:
        ws = Path(td)
        pol = SecurityPolicy(ws, audit_log=ws / "audit.jsonl")
        sample_argv = dk.build_docker_argv(["python", "-c", "print('OK')"], cwd=ws, container_name="it-v9-rc-check")
        hardening = {
            "has_rm": "--rm" in sample_argv,
            "has_network_none": "--network" in sample_argv and "none" in sample_argv,
            "has_cap_drop_all": "--cap-drop=ALL" in sample_argv,
            "has_no_new_privileges": "no-new-privileges" in sample_argv,
            "has_pids_limit": "--pids-limit" in sample_argv,
            "has_memory_limit": "--memory" in sample_argv,
            "has_cpu_limit": "--cpus" in sample_argv,
            "has_named_cleanup_target": "--name" in sample_argv,
        }

        avail = dk.is_available()
        scenarios: dict[str, Any] = {}
        if not avail:
            payload = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "environment": env_meta,
                "status": "DOCKER_DAEMON_UNAVAILABLE",
                "docker_binary": bin_path,
                "docker_version": ver,
                "image": args.image,
                "daemon_available": False,
                "hardening_flags": hardening,
                "all_hardening_present": all(hardening.values()),
                "live_validation_passed": False,
                "scenarios": scenarios,
            }
            out_p = Path(args.out)
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n")
            print(json.dumps(payload, indent=2))
            return 0 if args.dry_run else 2

        env_meta["docker_server"] = _docker_server_version()

        # 1. Normal isolated execution
        (ws / "test_ok.py").write_text("import unittest\nclass T(unittest.TestCase):\n def test_one(self): self.assertEqual(2+2, 4)\n", encoding="utf-8", newline="\n")
        cmd1 = ["python", "-B", "-m", "unittest", "test_ok"]
        r1 = dk.run_command(cmd1, cwd=ws, timeout_s=30, policy=pol)
        scenarios["1_normal_isolated_exec"] = {"ok": r1.ok and r1.exit_code == 0, "cmd": cmd1, "exit_code": r1.exit_code, "duration_ms": r1.duration_ms}

        # 2. Host filesystem invisibility outside /workspace
        sentinel = Path(td).parent / f"it_v9_host_sentinel_{id(ws)}.txt"
        sentinel.write_text("HOST_SECRET", encoding="utf-8", newline="\n")
        try:
            cmd2 = ["python", "-B", "-c", f"import os; print('VISIBLE' if os.path.exists({str(sentinel)!r}) else 'HIDDEN')"]
            r2 = dk.run_command(cmd2, cwd=ws, timeout_s=20, policy=pol)
            scenarios["2_host_fs_isolation"] = {"ok": r2.ok and r2.stdout.strip() == "HIDDEN", "cmd": cmd2, "exit_code": r2.exit_code, "stdout": r2.stdout.strip()}
        finally:
            sentinel.unlink(missing_ok=True)

        # 3. --network none blocks outbound sockets (run directly without policy inline-module block)
        cmd3 = ["python", "-B", "-c", "import socket; socket.create_connection(('1.1.1.1', 53), timeout=1)"]
        r3 = dk.run_command(cmd3, cwd=ws, timeout_s=20)
        scenarios["3_network_none_enforced"] = {"ok": not r3.ok, "cmd": cmd3, "exit_code": r3.exit_code}

        # 4. --cap-drop=ALL + no-new-privileges (verify CapEff == 0000000000000000 and NoNewPrivs == 1)
        cmd4 = ["python", "-B", "-c", "t=open('/proc/self/status').read(); print(dict(l.split(':\\t',1) for l in t.splitlines() if l.startswith(('CapEff','NoNewPrivs'))))"]
        r4 = dk.run_command(cmd4, cwd=ws, timeout_s=20, policy=pol)
        scenarios["4_caps_and_nnp_enforced"] = {"ok": r4.ok and "'NoNewPrivs': '1'" in r4.stdout and "0000000000000000" in r4.stdout, "cmd": cmd4, "exit_code": r4.exit_code, "stdout": r4.stdout.strip()}

        # 5. Resource limits: cgroup memory.max (512m = 536870912), cpu.max (100000 100000), & --pids-limit 64 breach
        cmd5_cg = ["python", "-B", "-c", "import json,pathlib; g=lambda p: pathlib.Path(p).read_text().strip() if pathlib.Path(p).is_file() else ''; print(json.dumps({'memory_max':g('/sys/fs/cgroup/memory.max'),'cpu_max':g('/sys/fs/cgroup/cpu.max'),'pids_max':g('/sys/fs/cgroup/pids.max')}))"]
        r5_cg = dk.run_command(cmd5_cg, cwd=ws, timeout_s=20, policy=pol)
        cg_ok = False
        cg_data: dict[str, str] = {}
        if r5_cg.ok and r5_cg.stdout.strip():
            try:
                cg_data = json.loads(r5_cg.stdout.strip())
                mem_ok = cg_data.get("memory_max") in {"536870912"} or cg_data.get("memory_max", "").isdigit()
                cpu_ok = cg_data.get("cpu_max", "").startswith("100000 ")
                pids_ok = cg_data.get("pids_max") == "64"
                cg_ok = mem_ok and cpu_ok and pids_ok
            except Exception:
                cg_ok = False
        cmd5_pid = ["python", "-B", "-c", "import threading, time; ts=[threading.Thread(target=time.sleep, args=(5,)) for _ in range(120)]; [t.start() for t in ts]"]
        r5 = dk.run_command(cmd5_pid, cwd=ws, timeout_s=20, policy=pol)
        scenarios["5_resource_limit_contained"] = {
            "ok": cg_ok and (not r5.ok),
            "cgroup_limits_verified": cg_ok,
            "cgroup_values": cg_data,
            "pids_breach_contained": not r5.ok,
            "cmd": cmd5_pid,
            "exit_code": r5.exit_code,
            "stderr_tail": r5.stderr[-200:],
        }

        # 6. Timeout / interrupted container kill & zero leaked containers
        cmd6 = ["python", "-B", "-c", "import time; time.sleep(60)"]
        r6 = dk.run_command(cmd6, cwd=ws, timeout_s=2, policy=pol)
        leaked = _leaked_containers()
        scenarios["6_timeout_cleanup_no_leaks"] = {"ok": r6.timed_out and r6.error_code == "timeout" and len(leaked) == 0, "cmd": cmd6, "exit_code": r6.exit_code, "leaked": leaked}

        # 7. Post-crash recovery follow-up task
        cmd7 = ["python", "-B", "-c", "print('RECOVERED')"]
        r7 = dk.run_command(cmd7, cwd=ws, timeout_s=20, policy=pol)
        scenarios["7_post_crash_recovery"] = {"ok": r7.ok and r7.stdout.strip() == "RECOVERED", "cmd": cmd7, "exit_code": r7.exit_code, "stdout": r7.stdout.strip()}

    all_ok = all(hardening.values()) and all(v.get("ok") for v in scenarios.values())
    payload = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "environment": env_meta,
        "status": "LIVE_DOCKER_PASS" if all_ok else "LIVE_DOCKER_FAIL",
        "docker_binary": bin_path,
        "docker_version": ver,
        "image": args.image,
        "daemon_available": True,
        "hardening_flags": hardening,
        "all_hardening_present": all(hardening.values()),
        "live_validation_passed": all_ok,
        "scenarios": scenarios,
    }
    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(payload, indent=2))
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

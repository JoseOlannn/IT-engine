#!/usr/bin/env python3
"""DockerBackend validation harness (real probe + hardened argv audit + live Linux tests when daemon is up)."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
OUT_JSON = REPO_ROOT / "research" / "v9" / "evidence" / "docker-validation.json"
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from v9_security import DockerBackend  # noqa: E402


def main() -> int:
    dk = DockerBackend(image="python:3.12-slim")
    bin_path = shutil.which("docker") or ""
    ver = ""
    if bin_path:
        try:
            ver = (subprocess.run(["docker", "--version"], capture_output=True, text=True, timeout=5).stdout or "").strip()
        except Exception as exc:
            ver = f"error:{exc}"

    with tempfile.TemporaryDirectory() as td:
        ws = Path(td)
        sample_argv = dk.build_docker_argv(["python", "-c", "print('OK')"], cwd=ws, container_name="it-v9-check")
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
        live_checks: dict[str, Any] = {"executed": False, "reason": "docker_daemon_unavailable"}
        if avail:
            r_ok = dk.run_command(["python", "-c", "print('DOCKER_OK')"], cwd=ws, timeout_s=30)
            r_fail = dk.run_command(["python", "-c", "import sys; sys.exit(42)"], cwd=ws, timeout_s=30)
            r_to = dk.run_command(["python", "-c", "import time; time.sleep(30)"], cwd=ws, timeout_s=2)
            r_net = dk.run_command(["python", "-c", "import socket; socket.create_connection(('1.1.1.1', 53), timeout=1)"], cwd=ws, timeout_s=15)
            live_checks = {
                "executed": True,
                "basic_exec_ok": r_ok.ok and "DOCKER_OK" in r_ok.stdout,
                "container_failure_isolated": (not r_fail.ok) and r_fail.exit_code == 42,
                "timeout_and_cleanup": r_to.timed_out and r_to.error_code == "timeout",
                "network_disabled": not r_net.ok,
            }
        else:
            r_unavail = dk.run_command(["python", "-c", "print('NO')"], cwd=ws, timeout_s=5)
            live_checks["unavailable_contract_honest"] = (not r_unavail.ok) and r_unavail.error_code == "unavailable_backend"

    payload = {
        "docker_binary": bin_path,
        "docker_version": ver,
        "daemon_available": avail,
        "hardening_flags": hardening,
        "all_hardening_present": all(hardening.values()),
        "live_checks": live_checks,
        "workflow_template": "research/v9/docker/verify-v9-docker.yml (unpublished local template)",
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(payload, indent=2))
    return 0 if all(hardening.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())

"""Execution Fabric: unified interface for isolated local sandboxes and Docker backends."""

from __future__ import annotations

import difflib
import os
import shutil
import signal
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from .security import SecurityLevel, SecurityPolicy, redact_secrets

_SCRUB_ENV_HINTS = ("KEY", "TOKEN", "SECRET", "PASSWORD", "CREDENTIAL", "AUTH")


@dataclass
class ExecutionResult:
    ok: bool
    backend: str
    exit_code: int
    stdout: str
    stderr: str
    duration_ms: float
    timed_out: bool = False
    error_code: str = ""
    secrets_redacted: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "backend": self.backend,
            "exit_code": self.exit_code,
            "stdout": self.stdout,
            "stderr": self.stderr,
            "duration_ms": round(self.duration_ms, 2),
            "timed_out": self.timed_out,
            "error_code": self.error_code,
            "secrets_redacted": self.secrets_redacted,
            "metadata": dict(self.metadata),
        }


class ExecutionBackend(Protocol):
    name: str

    def is_available(self) -> bool: ...
    def run_command(
        self,
        argv: list[str],
        *,
        cwd: Path,
        timeout_s: float = 30.0,
        policy: SecurityPolicy | None = None,
        actor: str = "fabric",
    ) -> ExecutionResult: ...


def _scrubbed_env(base: dict[str, str] | None = None) -> dict[str, str]:
    src = os.environ if base is None else base
    clean: dict[str, str] = {}
    for k, v in src.items():
        ku = k.upper()
        if any(h in ku for h in _SCRUB_ENV_HINTS):
            continue
        clean[k] = v
    clean["PYTHONDONTWRITEBYTECODE"] = "1"
    clean["PYTHONUTF8"] = "1"
    return clean


def _kill_tree(proc: subprocess.Popen[str]) -> None:
    try:
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=5,
            )
        else:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
    except Exception:
        pass
    try:
        if proc.poll() is None:
            proc.kill()
    except Exception:
        pass


class LocalIsolatedBackend:
    """Isolated local execution backend with snapshot/rollback, unified diff & env scrubbing."""

    name = "local_isolated"

    def is_available(self) -> bool:
        return True

    def create_isolated_copy(self, source_root: Path, dest_dir: Path | None = None) -> Path:
        src = Path(source_root).resolve()
        dst = Path(dest_dir) if dest_dir else Path(tempfile.mkdtemp(prefix="it_v9_ws_"))
        if dst.exists():
            shutil.rmtree(dst)
        ignore = shutil.ignore_patterns(".git", "__pycache__", "*.pyc", ".venv", "node_modules", ".v9_audit.jsonl")
        shutil.copytree(src, dst, ignore=ignore)
        return dst.resolve()

    def snapshot_files(self, ws_root: Path) -> dict[str, bytes]:
        snap: dict[str, bytes] = {}
        root = Path(ws_root).resolve()
        for fp in sorted(root.rglob("*")):
            if not fp.is_file():
                continue
            rel = fp.relative_to(root).as_posix()
            if "__pycache__" in fp.parts or rel.endswith(".pyc") or rel == ".v9_audit.jsonl":
                continue
            snap[rel] = fp.read_bytes()
        return snap

    def restore_snapshot(self, ws_root: Path, snap: dict[str, bytes]) -> list[str]:
        root = Path(ws_root).resolve()
        restored: list[str] = []
        current = self.snapshot_files(root)
        for rel in sorted(set(current) - set(snap)):
            (root / rel).unlink(missing_ok=True)
            restored.append(f"deleted:{rel}")
        for rel, data in sorted(snap.items()):
            fp = root / rel
            if not fp.is_file() or fp.read_bytes() != data:
                fp.parent.mkdir(parents=True, exist_ok=True)
                fp.write_bytes(data)
                restored.append(f"restored:{rel}")
        return restored

    def diff_snapshots(self, before: dict[str, bytes], after: dict[str, bytes]) -> str:
        chunks: list[str] = []
        for rel in sorted(set(before) | set(after)):
            b_raw = before.get(rel)
            a_raw = after.get(rel)
            if b_raw == a_raw:
                continue
            b_lines = (b_raw.decode("utf-8", errors="replace").splitlines(True)) if b_raw is not None else []
            a_lines = (a_raw.decode("utf-8", errors="replace").splitlines(True)) if a_raw is not None else []
            chunks.extend(difflib.unified_diff(b_lines, a_lines, fromfile=f"a/{rel}", tofile=f"b/{rel}"))
        return "".join(chunks)

    def run_command(
        self,
        argv: list[str],
        *,
        cwd: Path,
        timeout_s: float = 30.0,
        policy: SecurityPolicy | None = None,
        actor: str = "fabric",
    ) -> ExecutionResult:
        cmd_str = " ".join(argv)
        if policy is not None:
            dec = policy.authorize(actor=actor, level=SecurityLevel.L2_CONTROLLED_EXEC, action="exec_argv", target=cmd_str)
            if not dec.allowed:
                return ExecutionResult(False, self.name, 126, "", dec.reason, 0.0, error_code="policy_denied")

        kwargs: dict[str, Any] = {
            "cwd": str(Path(cwd).resolve()),
            "stdin": subprocess.DEVNULL,
            "stdout": subprocess.PIPE,
            "stderr": subprocess.PIPE,
            "text": True,
            "encoding": "utf-8",
            "errors": "replace",
            "env": _scrubbed_env(),
            "shell": False,
        }
        if os.name == "nt":
            kwargs["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        else:
            kwargs["start_new_session"] = True

        t0 = time.perf_counter()
        proc = subprocess.Popen(argv, **kwargs)
        timed_out = False
        try:
            out, err = proc.communicate(timeout=timeout_s)
            rc = int(proc.returncode or 0)
        except subprocess.TimeoutExpired:
            timed_out = True
            _kill_tree(proc)
            out, err = proc.communicate()
            rc = 124
        dt_ms = (time.perf_counter() - t0) * 1000.0
        out_r, r1 = redact_secrets(out or "")
        err_r, r2 = redact_secrets(err or "")
        return ExecutionResult(
            ok=(rc == 0 and not timed_out),
            backend=self.name,
            exit_code=rc,
            stdout=out_r,
            stderr=err_r,
            duration_ms=dt_ms,
            timed_out=timed_out,
            error_code="timeout" if timed_out else ("" if rc == 0 else f"exit_{rc}"),
            secrets_redacted=(r1 or r2),
        )


class DockerBackend:
    """Optional Docker execution backend — probes real daemon, never fakes availability."""

    name = "docker"

    def __init__(self, image: str = "python:3.12-slim") -> None:
        self.image = image

    def is_available(self) -> bool:
        if not shutil.which("docker"):
            return False
        try:
            res = subprocess.run(["docker", "info", "--format", "{{.ServerVersion}}"], capture_output=True, text=True, timeout=5)
            return res.returncode == 0 and bool((res.stdout or "").strip())
        except Exception:
            return False

    def run_command(
        self,
        argv: list[str],
        *,
        cwd: Path,
        timeout_s: float = 60.0,
        policy: SecurityPolicy | None = None,
        actor: str = "fabric",
    ) -> ExecutionResult:
        if not self.is_available():
            return ExecutionResult(
                False,
                self.name,
                127,
                "",
                "Docker daemon unavailable or not running.",
                0.0,
                error_code="unavailable_backend",
            )
        mount = f"{Path(cwd).resolve()}:/workspace"
        docker_argv = [
            "docker", "run", "--rm", "--network", "none",
            "--memory", "512m", "--cpus", "1.0",
            "-v", mount, "-w", "/workspace",
            self.image, *argv,
        ]
        return LocalIsolatedBackend().run_command(docker_argv, cwd=cwd, timeout_s=timeout_s, policy=policy, actor=actor)

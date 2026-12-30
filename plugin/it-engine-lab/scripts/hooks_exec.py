#!/usr/bin/env python3
"""IT Engine Lab — Hook `exec-test` Subprocess Runner, Job Object & Output Compactor.

Handles Win32 Job Object (`JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`), POSIX process-group
termination, inherited-pipe safety, stacktrace collapse, and large git diff compaction.
Pure Python 3 stdlib. Depends only on `hooks_core.utc_now` (and lazy G5 evidence hook).
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import signal
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any

try:
    from hooks_core import utc_now
except ImportError:
    from .hooks_core import utc_now


TEST_ERR_RE = re.compile(r"(FAIL|ERROR|Error:|error:|failed|panic|Traceback|AssertionError|FAILED)")
ANSI_ESCAPE_RE = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")


def _count_lines_capped(path: Path, cap: int = 401) -> int:
    """Count newlines up to `cap` in O(1) memory without reading whole large files."""
    count = 0
    try:
        with path.open("rb") as fh:
            for _ in fh:
                count += 1
                if count >= cap:
                    return cap
    except OSError:
        return 0
    return count


def _collapse_stacktraces(lines: list[str]) -> list[str]:
    """Collapse >=3 consecutive stdlib/vendor traceback frames while keeping project frames & errors."""
    vendor_re = re.compile(
        r"(?:site-packages|dist-packages|node_modules|node:internal|Python\d+[/\\]Lib[/\\]|/usr/lib/python)",
        re.IGNORECASE,
    )
    frame_re = re.compile(r"^\s*(?:File\s+\"|at\s+)")
    out: list[str] = []
    i = 0
    n = len(lines)
    while i < n:
        if frame_re.search(lines[i]) and vendor_re.search(lines[i]):
            j = i
            count = 0
            while j < n:
                if frame_re.search(lines[j]) and vendor_re.search(lines[j]):
                    count += 1
                    j += 1
                    # Include Python source-snippet line immediately following File "..."
                    if j < n and lines[j].startswith("    ") and not frame_re.search(lines[j]):
                        j += 1
                else:
                    break
            if count >= 3:
                out.append(f"  ... ({count} vendor/stdlib frames omitted) ...")
                i = j
                continue
        out.append(lines[i])
        i += 1
    return out


def _compact_large_diff(output: str, log_path: Path) -> str | None:
    """Summarize large `git diff` (>12KB) into per-file +/- counts plus first 60 diff lines."""
    if len(output) <= 12_000 or "diff --git " not in output:
        return None
    stats: list[str] = []
    cur_file = ""
    adds = dels = 0
    for ln in output.splitlines():
        if ln.startswith("diff --git "):
            if cur_file:
                stats.append(f"  {cur_file}: +{adds}/-{dels}")
            parts = ln.split()
            cur_file = parts[-1].removeprefix("b/") if len(parts) >= 4 else ln[11:]
            adds = dels = 0
        elif ln.startswith("+") and not ln.startswith("+++"):
            adds += 1
        elif ln.startswith("-") and not ln.startswith("---"):
            dels += 1
    if cur_file:
        stats.append(f"  {cur_file}: +{adds}/-{dels}")
    preview = output.splitlines()[:60]
    out_lines = [
        f"[it-engine-lab] large git diff compacted ({len(output):,} B) — full diff saved to: {log_path}",
        f"--- files changed ({len(stats)}) ---",
        *stats[:30],
        "--- preview (first 60 lines) ---",
        *preview,
    ]
    return "\n".join(out_lines) + "\n"


def _compact_raw_output(output: str) -> list[str]:
    """Strip ANSI codes, collapse \\r progress updates, dedup consecutive lines & collapse vendor frames."""
    clean_lines: list[str] = []
    for raw_ln in output.splitlines():
        if "\r" in raw_ln:
            raw_ln = raw_ln.rsplit("\r", 1)[-1]
        ln = ANSI_ESCAPE_RE.sub("", raw_ln).rstrip()
        clean_lines.append(ln)
    clean_lines = _collapse_stacktraces(clean_lines)
    deduped: list[str] = []
    prev: str | None = None
    run = 0
    for ln in clean_lines:
        if ln == prev:
            run += 1
            continue
        if prev is not None:
            deduped.append(f"{prev} (x{run})" if run > 1 else prev)
        prev = ln
        run = 1
    if prev is not None:
        deduped.append(f"{prev} (x{run})" if run > 1 else prev)
    return deduped


class _Win32JobObject:
    """Best-effort Win32 Job Object with KILL_ON_JOB_CLOSE so descendants cannot hold pipes open."""

    def __init__(self) -> None:
        self.handle: Any = None
        self._k32: Any = None
        if os.name != "nt":
            return
        try:
            import ctypes
            import ctypes.wintypes as wt

            class _IoCounters(ctypes.Structure):
                _fields_ = [
                    (name, ctypes.c_uint64)
                    for name in (
                        "ReadOperationCount",
                        "WriteOperationCount",
                        "OtherOperationCount",
                        "ReadTransferCount",
                        "WriteTransferCount",
                        "OtherTransferCount",
                    )
                ]

            class _BasicLimitInfo(ctypes.Structure):
                _fields_ = [
                    ("PerProcessUserTimeLimit", ctypes.c_int64),
                    ("PerJobUserTimeLimit", ctypes.c_int64),
                    ("LimitFlags", wt.DWORD),
                    ("MinimumWorkingSetSize", ctypes.c_size_t),
                    ("MaximumWorkingSetSize", ctypes.c_size_t),
                    ("ActiveProcessLimit", wt.DWORD),
                    ("Affinity", ctypes.c_size_t),
                    ("PriorityClass", wt.DWORD),
                    ("SchedulingClass", wt.DWORD),
                ]

            class _ExtendedLimitInfo(ctypes.Structure):
                _fields_ = [
                    ("BasicLimitInformation", _BasicLimitInfo),
                    ("IoInfo", _IoCounters),
                    ("ProcessMemoryLimit", ctypes.c_size_t),
                    ("JobMemoryLimit", ctypes.c_size_t),
                    ("PeakProcessMemoryUsed", ctypes.c_size_t),
                    ("PeakJobMemoryUsed", ctypes.c_size_t),
                ]

            k32 = ctypes.windll.kernel32
            k32.CreateJobObjectW.restype = wt.HANDLE
            k32.CreateJobObjectW.argtypes = [wt.LPVOID, wt.LPCWSTR]
            k32.SetInformationJobObject.restype = wt.BOOL
            k32.SetInformationJobObject.argtypes = [wt.HANDLE, wt.INT, wt.LPVOID, wt.DWORD]
            k32.AssignProcessToJobObject.restype = wt.BOOL
            k32.AssignProcessToJobObject.argtypes = [wt.HANDLE, wt.HANDLE]
            k32.TerminateJobObject.restype = wt.BOOL
            k32.TerminateJobObject.argtypes = [wt.HANDLE, wt.UINT]
            k32.CloseHandle.restype = wt.BOOL
            k32.CloseHandle.argtypes = [wt.HANDLE]

            job = k32.CreateJobObjectW(None, None)
            if not job:
                return
            info = _ExtendedLimitInfo()
            info.BasicLimitInformation.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            if not k32.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info)):
                k32.CloseHandle(job)
                return
            self._k32 = k32
            self.handle = job
        except Exception:
            self.handle = None
            self._k32 = None

    def assign(self, proc: "subprocess.Popen[bytes]") -> bool:
        if not self.handle or self._k32 is None:
            return False
        try:
            proc_handle = getattr(proc, "_handle", None)
            if proc_handle is None:
                return False
            return bool(self._k32.AssignProcessToJobObject(self.handle, int(proc_handle)))
        except Exception:
            return False

    def terminate_and_close(self) -> None:
        job = self.handle
        k32 = self._k32
        self.handle = None
        if not job or k32 is None:
            return
        try:
            k32.TerminateJobObject(job, 1)
        except Exception:
            pass
        try:
            k32.CloseHandle(job)
        except Exception:
            pass


def _kill_process_tree(proc: "subprocess.Popen[bytes]") -> None:
    """Terminate a spawned shell command and all descendant processes (Windows + POSIX)."""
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


def _format_exec_output(cmd: str, output: str, rc: int, log_path: Path) -> str:
    cmd_norm = re.sub(r"\s+", " ", cmd.strip().lower())
    if cmd_norm.startswith("git diff") and "--stat" not in cmd_norm:
        diff_summary = _compact_large_diff(output, log_path)
        if diff_summary is not None:
            return diff_summary

    lines = _compact_raw_output(output)
    highlights = [f"{idx}:{line}" for idx, line in enumerate(lines, 1) if TEST_ERR_RE.search(line)][:60]
    tail_limit = 10 if (rc == 0 and not highlights) else 35
    tail = lines[-tail_limit:] if len(lines) > tail_limit else lines

    out_lines = [f"[it-engine-lab] test run exit={rc} — full output saved to: {log_path}"]
    if highlights:
        out_lines.append("--- failure highlights ---")
        out_lines.extend(highlights)
    out_lines.append(f"--- summary tail (last {tail_limit} lines) ---")
    out_lines.extend(tail)
    return "\n".join(out_lines) + "\n"


def _record_exec_audit(cwd: str, cmd: str, rc: int, output: str, filtered_txt: str, log_path: Path) -> None:
    if os.environ.get("IT_ENGINE_LAB_AUDIT", os.environ.get("IT_HARNESS_AUDIT", "1")) != "1":
        return
    raw_bytes = len(output.encode("utf-8", errors="replace"))
    filtered_bytes = len(filtered_txt.encode("utf-8", errors="replace"))
    saved_bytes = max(0, raw_bytes - filtered_bytes)
    try:
        audit_f = log_path.parent / "audit.jsonl"
        audit_f.parent.mkdir(parents=True, exist_ok=True)
        rec = {
            "ts": utc_now(),
            "event": "test-filter",
            "cmd": cmd[:180],
            "rc": rc,
            "raw_bytes": raw_bytes,
            "filtered_bytes": filtered_bytes,
            "saved_bytes": saved_bytes,
        }
        with audit_f.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(rec, ensure_ascii=True) + "\n")
        try:
            from harness_evidence import record_evidence  # noqa: E402

            record_evidence(
                Path(cwd),
                gate="G5",
                verdict="PASS" if rc == 0 else "FAIL",
                source="exec-test",
                command=cmd[:180],
                exit_code=rc,
                summary=f"exit={rc}, raw={raw_bytes}B, saved={saved_bytes}B",
            )
        except Exception:
            pass
    except Exception:
        pass


def handle_exec_test(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="agy_hooks.py exec-test")
    parser.add_argument("--log", required=True)
    parser.add_argument("--cwd", required=True)
    parser.add_argument("--cmd-b64", required=True)
    parser.add_argument(
        "--timeout",
        type=int,
        default=int(os.environ.get("IT_ENGINE_LAB_TEST_TIMEOUT", "600")),
    )
    ns = parser.parse_args(argv)

    cmd = base64.b64decode(ns.cmd_b64.encode("ascii")).decode("utf-8")
    log_path = Path(ns.log)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    popen_kwargs: dict[str, Any] = {
        "shell": True,
        "cwd": ns.cwd,
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.PIPE,
        "stderr": subprocess.STDOUT,
        "bufsize": 0,
    }
    if os.name == "nt":
        popen_kwargs["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    else:
        popen_kwargs["start_new_session"] = True

    chunks: list[bytes] = []

    def _drain_stream(stream: Any) -> None:
        try:
            while True:
                data = stream.read(8192)
                if not data:
                    break
                chunks.append(data)
        except (OSError, ValueError):
            pass

    win_job = _Win32JobObject() if os.name == "nt" else None
    proc = subprocess.Popen(cmd, **popen_kwargs)
    if win_job is not None:
        win_job.assign(proc)
    reader = threading.Thread(target=_drain_stream, args=(proc.stdout,), daemon=True)
    reader.start()

    timed_out = False
    rc = 1
    try:
        rc = proc.wait(timeout=max(1, ns.timeout))
        # Brief grace window for pipe flush; if grandchildren still hold stdout, terminate job/group.
        reader.join(timeout=0.3)
        if reader.is_alive():
            if win_job is not None:
                win_job.terminate_and_close()
            elif os.name != "nt":
                try:
                    os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
                except Exception:
                    pass
            reader.join(timeout=2.0)
    except subprocess.TimeoutExpired:
        timed_out = True
        if win_job is not None:
            win_job.terminate_and_close()
        _kill_process_tree(proc)
        try:
            proc.wait(timeout=3)
        except Exception:
            pass
        reader.join(timeout=2.0)
    finally:
        if win_job is not None:
            win_job.terminate_and_close()
        if proc.stdout is not None and not reader.is_alive():
            try:
                proc.stdout.close()
            except OSError:
                pass

    output = b"".join(chunks).decode("utf-8", errors="replace")
    if timed_out:
        output = output + f"\n[it-engine-lab] TIMEOUT after {ns.timeout}s running: {cmd}\n"
        log_path.write_text(output, encoding="utf-8", errors="replace", newline="\n")
        print(f"[it-engine-lab] TIMEOUT after {ns.timeout}s — partial log saved to: {log_path}")
        return 124

    log_path.write_text(output, encoding="utf-8", errors="replace", newline="\n")
    filtered_txt = _format_exec_output(cmd, output, rc, log_path)
    _record_exec_audit(ns.cwd, cmd, rc, output, filtered_txt, log_path)
    sys.stdout.write(filtered_txt)
    return rc

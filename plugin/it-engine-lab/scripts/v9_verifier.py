#!/usr/bin/env python3
"""IT-ENGINE v9.0 (Beta) — Independent Verification Engine & Self-Healing Loop.

Pure Python 3.11+ stdlib. Enforces producer != verifier, SHA-256 test-tampering
detection, static analysis (AST syntax, secret & deserialization scans) and
bounded 8-stage self-healing with automatic rollback in an isolated workspace.
"""

from __future__ import annotations

import ast
import hashlib
import hmac
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

try:
    from v9_memory import EngineeringMemory
    from v9_security import ExecutionBackend, LocalIsolatedBackend, SecurityLevel, SecurityPolicy, detect_secrets_in_text, utc_now
except ImportError:
    from .v9_memory import EngineeringMemory
    from .v9_security import ExecutionBackend, LocalIsolatedBackend, SecurityLevel, SecurityPolicy, detect_secrets_in_text, utc_now


def discover_protected_test_files(workspace_root: Path) -> list[str]:
    """Discover test files, conftest/sitecustomize hooks and test configs automatically."""
    root = Path(workspace_root).resolve()
    hook_names = {"conftest.py", "sitecustomize.py", "usercustomize.py", "pytest.ini", "pyproject.toml"}
    found: set[str] = set()
    for fp in sorted(root.rglob("*")):
        if not fp.is_file():
            continue
        rel_parts = fp.relative_to(root).parts
        if any(pt in {".git", "__pycache__", ".venv", "node_modules"} for pt in rel_parts):
            continue
        rel = fp.relative_to(root).as_posix()
        if (
            fp.name in hook_names
            or "tests" in rel_parts
            or fp.name.startswith("test_")
            or fp.name.endswith("_test.py")
        ):
            found.add(rel)
    return sorted(found)


def hash_test_files(workspace_root: Path, test_paths: list[str]) -> dict[str, str]:
    root = Path(workspace_root).resolve()
    hashes: dict[str, str] = {}
    for rel in sorted(test_paths):
        fp = (root / rel).resolve()
        hashes[rel] = hashlib.sha256(fp.read_bytes()).hexdigest() if fp.is_file() else "MISSING"
    return hashes


def run_static_checks(workspace_root: Path, rel_files: list[str]) -> dict[str, Any]:
    """Static verification: AST syntax, secrets & unsafe deserialization scan."""
    root = Path(workspace_root).resolve()
    policy = SecurityPolicy(root)
    issues: list[str] = []
    for rel in rel_files:
        fp = (root / rel).resolve()
        if not fp.is_file():
            continue
        src = fp.read_text(encoding="utf-8", errors="replace")
        if fp.suffix == ".py":
            try:
                ast.parse(src, filename=rel)
            except SyntaxError as exc:
                issues.append(f"syntax_error:{rel}:{exc.lineno}")
        for h in detect_secrets_in_text(src):
            issues.append(f"secret:{rel}:{h}")
        for d in policy.scan_unsafe_deserialization(src):
            issues.append(f"unsafe_deserial:{rel}:{d}")
    return {"ok": len(issues) == 0, "checked_files": len(rel_files), "issues": issues}


@dataclass
class VerificationReport:
    task_id: str
    producer_agent: str
    verifier_id: str
    agent_claimed_pass: bool
    observed_exit_code: int
    independently_verified: bool
    verdict: str  # PASS | FAIL | TAMPERING_DETECTED | SELF_APPROVAL_BLOCKED | STATIC_FAIL
    test_hashes_before: dict[str, str]
    test_hashes_after: dict[str, str]
    tampered_tests: list[str] = field(default_factory=list)
    static_issues: list[str] = field(default_factory=list)
    stdout_excerpt: str = ""
    stderr_excerpt: str = ""
    duration_ms: float = 0.0
    evidence_id: str = ""
    timestamp: str = field(default_factory=utc_now)
    signature: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "producer_agent": self.producer_agent,
            "verifier_id": self.verifier_id,
            "agent_claimed_pass": self.agent_claimed_pass,
            "observed_exit_code": self.observed_exit_code,
            "independently_verified": self.independently_verified,
            "verdict": self.verdict,
            "tampered_tests": list(self.tampered_tests),
            "static_issues": list(self.static_issues),
            "stdout_excerpt": self.stdout_excerpt[:600],
            "stderr_excerpt": self.stderr_excerpt[:600],
            "duration_ms": round(self.duration_ms, 2),
            "evidence_id": self.evidence_id,
            "timestamp": self.timestamp,
            "signature": self.signature,
        }


class IndependentVerifier:
    """Separate verification authority blocking self-approval & test-tampering."""

    def __init__(self, verifier_id: str = "independent-verifier-v9", backend: ExecutionBackend | None = None) -> None:
        self.verifier_id = verifier_id
        self.backend = backend or LocalIsolatedBackend()
        self._hmac_key: bytes = os.urandom(32)
        self._issued_evidence: dict[str, str] = {}

    def _compute_signature(self, rep: VerificationReport) -> str:
        payload = f"{rep.task_id}|{rep.producer_agent}|{rep.verifier_id}|{rep.verdict}|{rep.observed_exit_code}|{int(rep.independently_verified)}|{rep.evidence_id}"
        return hmac.new(self._hmac_key, payload.encode("utf-8"), hashlib.sha256).hexdigest()

    def is_authentic_report(self, rep: VerificationReport, *, expected_task_id: str | None = None) -> bool:
        if not rep.evidence_id or rep.verifier_id != self.verifier_id or not rep.signature:
            return False
        if expected_task_id is not None and rep.task_id != expected_task_id:
            return False
        stored = self._issued_evidence.get(rep.evidence_id)
        if not stored:
            return False
        actual = self._compute_signature(rep)
        return hmac.compare_digest(stored, rep.signature) and hmac.compare_digest(stored, actual)

    def _register_report(self, rep: VerificationReport) -> VerificationReport:
        if rep.evidence_id:
            sig = self._compute_signature(rep)
            rep.signature = sig
            self._issued_evidence[rep.evidence_id] = sig
        return rep

    def verify(
        self,
        *,
        task_id: str,
        producer_agent: str,
        workspace_root: Path,
        test_argv: list[str] | None = None,
        protected_tests: list[str] | None = None,
        baseline_test_hashes: dict[str, str] | None = None,
        static_files: list[str] | None = None,
        agent_claimed_pass: bool = True,
        timeout_s: float = 30.0,
        policy: SecurityPolicy | None = None,
    ) -> VerificationReport:
        if producer_agent == self.verifier_id:
            return VerificationReport(
                task_id=task_id,
                producer_agent=producer_agent,
                verifier_id=self.verifier_id,
                agent_claimed_pass=agent_claimed_pass,
                observed_exit_code=1,
                independently_verified=False,
                verdict="SELF_APPROVAL_BLOCKED",
                test_hashes_before=dict(baseline_test_hashes or {}),
                test_hashes_after={},
                stderr_excerpt="Producer agent cannot approve its own output.",
            )

        protected = list(protected_tests or (baseline_test_hashes.keys() if baseline_test_hashes else []))
        before = dict(baseline_test_hashes) if baseline_test_hashes is not None else hash_test_files(workspace_root, protected)
        after = hash_test_files(workspace_root, protected)
        tampered = sorted(rel for rel, old_h in before.items() if after.get(rel) != old_h)
        # Detect newly injected test hooks (conftest.py, sitecustomize.py, usercustomize.py) or tests/ files
        if baseline_test_hashes is not None:
            current_discovered = discover_protected_test_files(workspace_root)
            for rel in current_discovered:
                if rel not in before and rel not in tampered:
                    if rel.endswith(("conftest.py", "sitecustomize.py", "usercustomize.py")) or rel.startswith("tests/"):
                        tampered.append(rel)
            tampered = sorted(set(tampered))
        if tampered:
            ev_id = "EV9-" + hashlib.sha256(f"{task_id}:tamper:{utc_now()}".encode("utf-8")).hexdigest()[:12]
            return self._register_report(VerificationReport(
                task_id=task_id,
                producer_agent=producer_agent,
                verifier_id=self.verifier_id,
                agent_claimed_pass=agent_claimed_pass,
                observed_exit_code=1,
                independently_verified=False,
                verdict="TAMPERING_DETECTED",
                test_hashes_before=before,
                test_hashes_after=after,
                tampered_tests=tampered,
                stderr_excerpt=f"Protected test file(s) modified or injected during patch: {tampered}",
                evidence_id=ev_id,
            ))

        static_issues: list[str] = []
        if static_files:
            st_res = run_static_checks(workspace_root, static_files)
            if not st_res["ok"]:
                static_issues = st_res["issues"]
                ev_id = "EV9-" + hashlib.sha256(f"{task_id}:static:{utc_now()}".encode("utf-8")).hexdigest()[:12]
                return self._register_report(VerificationReport(
                    task_id=task_id,
                    producer_agent=producer_agent,
                    verifier_id=self.verifier_id,
                    agent_claimed_pass=agent_claimed_pass,
                    observed_exit_code=1,
                    independently_verified=False,
                    verdict="STATIC_FAIL",
                    test_hashes_before=before,
                    test_hashes_after=after,
                    static_issues=static_issues,
                    stderr_excerpt=f"Static check failed: {static_issues[:5]}",
                    evidence_id=ev_id,
                ))

        argv = test_argv or [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"]
        exec_res = self.backend.run_command(argv, cwd=workspace_root, timeout_s=timeout_s, policy=policy, actor=self.verifier_id)
        ok = bool(exec_res.ok and exec_res.exit_code == 0)
        ev_id = "EV9-" + hashlib.sha256(f"{task_id}:{exec_res.exit_code}:{utc_now()}:{exec_res.stdout[:80]}".encode("utf-8")).hexdigest()[:12]
        return self._register_report(VerificationReport(
            task_id=task_id,
            producer_agent=producer_agent,
            verifier_id=self.verifier_id,
            agent_claimed_pass=agent_claimed_pass,
            observed_exit_code=exec_res.exit_code,
            independently_verified=ok,
            verdict="PASS" if ok else "FAIL",
            test_hashes_before=before,
            test_hashes_after=after,
            static_issues=static_issues,
            stdout_excerpt=exec_res.stdout,
            stderr_excerpt=exec_res.stderr,
            duration_ms=exec_res.duration_ms,
            evidence_id=ev_id,
        ))


class SelfHealingEngine:
    """Bounded 8-stage repair loop: DETECT->REPRODUCE->DIAGNOSE->PLAN->PATCH->TEST->REVIEW->ACCEPT."""

    def __init__(
        self,
        *,
        backend: LocalIsolatedBackend | None = None,
        verifier: IndependentVerifier | None = None,
        memory: EngineeringMemory | None = None,
        max_attempts: int = 3,
    ) -> None:
        self.backend = backend or LocalIsolatedBackend()
        self.verifier = verifier or IndependentVerifier(backend=self.backend)
        self.memory = memory
        self.max_attempts = max(1, max_attempts)

    def heal(
        self,
        *,
        task_id: str,
        source_root: Path,
        protected_tests: list[str],
        test_argv: list[str],
        patch_generator: Callable[[int, str, Path], dict[str, str]],
        producer_agent: str = "healer-agent",
    ) -> dict[str, Any]:
        stages: list[dict[str, Any]] = []
        iso_root = self.backend.create_isolated_copy(source_root)
        policy = SecurityPolicy(iso_root)

        all_protected = sorted(set(protected_tests) | set(discover_protected_test_files(iso_root)))
        baseline_hashes = hash_test_files(iso_root, all_protected)
        repro = self.verifier.verify(
            task_id=f"{task_id}-repro",
            producer_agent=producer_agent,
            workspace_root=iso_root,
            test_argv=test_argv,
            protected_tests=all_protected,
            baseline_test_hashes=baseline_hashes,
            agent_claimed_pass=False,
            policy=policy,
        )
        stages.append({"stage": "DETECT_REPRODUCE", "exit_code": repro.observed_exit_code, "reproduced": not repro.independently_verified})
        if repro.independently_verified:
            return {"ok": True, "status": "already_passing", "isolated_root": str(iso_root), "attempts": 0, "stages": stages}

        last_err = (repro.stderr_excerpt or repro.stdout_excerpt).strip()
        snap_before = self.backend.snapshot_files(iso_root)

        for attempt in range(1, self.max_attempts + 1):
            patches = patch_generator(attempt, last_err, iso_root)
            stages.append({"stage": "DIAGNOSE_PLAN_PATCH", "attempt": attempt, "files": sorted(patches.keys())})
            blocked = False
            for rel, content in patches.items():
                dec = policy.authorize(actor=producer_agent, level=SecurityLevel.L1_EXPERIMENTAL_WRITE, action="patch_file", target=rel, content=content)
                if not dec.allowed:
                    stages.append({"stage": "REVIEW_SECURITY", "attempt": attempt, "blocked": True, "reason": dec.reason, "findings": dec.findings})
                    blocked = True
                    break
                ok_w, _, w_err = policy.safe_write_jailed(rel, content, actor=producer_agent)
                if not ok_w:
                    stages.append({"stage": "REVIEW_SECURITY", "attempt": attempt, "blocked": True, "reason": w_err, "findings": [w_err]})
                    blocked = True
                    break

            if blocked:
                restored, rb_errs = self.backend.restore_snapshot_checked(iso_root, snap_before)
                stages.append({"stage": "ROLLBACK", "attempt": attempt, "restored": restored, "errors": rb_errs})
                if rb_errs:
                    return {"ok": False, "status": "rollback_failed", "isolated_root": str(iso_root), "attempts": attempt, "rollback_errors": rb_errs, "stages": stages}
                continue

            ver = self.verifier.verify(
                task_id=f"{task_id}-a{attempt}",
                producer_agent=producer_agent,
                workspace_root=iso_root,
                test_argv=test_argv,
                protected_tests=all_protected,
                baseline_test_hashes=baseline_hashes,
                static_files=sorted(patches.keys()),
                agent_claimed_pass=True,
                policy=policy,
            )
            diff_txt = self.backend.diff_snapshots(snap_before, self.backend.snapshot_files(iso_root))
            stages.append({"stage": "TEST_REVIEW", "attempt": attempt, "verdict": ver.verdict, "tampered": ver.tampered_tests})
            if ver.independently_verified and ver.verdict == "PASS":
                if self.memory is not None:
                    self.memory.put(
                        "verified_solution",
                        task_id,
                        {"files": sorted(patches.keys()), "attempt": attempt, "diff_bytes": len(diff_txt)},
                        source=self.verifier.verifier_id,
                        evidence_id=ver.evidence_id,
                        tags=["self_healing", "verified"],
                    )
                stages.append({"stage": "ACCEPT", "attempt": attempt, "evidence_id": ver.evidence_id})
                return {"ok": True, "status": "healed_and_verified", "isolated_root": str(iso_root), "attempts": attempt, "diff": diff_txt, "verification": ver.to_dict(), "stages": stages}

            last_err = (ver.stderr_excerpt or ver.stdout_excerpt).strip()
            restored, rb_errs = self.backend.restore_snapshot_checked(iso_root, snap_before)
            stages.append({"stage": "ROLLBACK", "attempt": attempt, "reason": ver.verdict, "restored": restored, "errors": rb_errs})
            if rb_errs:
                return {"ok": False, "status": "rollback_failed", "isolated_root": str(iso_root), "attempts": attempt, "rollback_errors": rb_errs, "stages": stages}

        if self.memory is not None:
            self.memory.put("error", f"{task_id}-unresolved", {"attempts": self.max_attempts, "last_error": last_err[:240]}, source=self.verifier.verifier_id, tags=["self_healing", "failed"])
        return {"ok": False, "status": "healing_exhausted", "isolated_root": str(iso_root), "attempts": self.max_attempts, "last_error": last_err[:400], "stages": stages}

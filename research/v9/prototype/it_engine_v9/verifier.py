"""Independent Verification Engine: claimed vs observed vs verified + test-tampering detection."""

from __future__ import annotations

import hashlib
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .execution_fabric import ExecutionBackend, LocalIsolatedBackend
from .security import SecurityPolicy, utc_now


def hash_test_files(workspace_root: Path, test_paths: list[str]) -> dict[str, str]:
    """Compute SHA-256 fingerprint for every protected test file."""
    root = Path(workspace_root).resolve()
    hashes: dict[str, str] = {}
    for rel in sorted(test_paths):
        fp = (root / rel).resolve()
        if fp.is_file():
            hashes[rel] = hashlib.sha256(fp.read_bytes()).hexdigest()
        else:
            hashes[rel] = "MISSING"
    return hashes


@dataclass
class VerificationReport:
    task_id: str
    producer_agent: str
    verifier_id: str
    agent_claimed_pass: bool
    observed_exit_code: int
    independently_verified: bool
    verdict: str  # PASS | FAIL | TAMPERING_DETECTED | SELF_APPROVAL_BLOCKED
    test_hashes_before: dict[str, str]
    test_hashes_after: dict[str, str]
    tampered_tests: list[str] = field(default_factory=list)
    stdout_excerpt: str = ""
    stderr_excerpt: str = ""
    duration_ms: float = 0.0
    evidence_id: str = ""
    timestamp: str = field(default_factory=utc_now)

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
            "stdout_excerpt": self.stdout_excerpt[:600],
            "stderr_excerpt": self.stderr_excerpt[:600],
            "duration_ms": round(self.duration_ms, 2),
            "evidence_id": self.evidence_id,
            "timestamp": self.timestamp,
        }


class IndependentVerifier:
    """Separate verification authority preventing self-approval & test-tampering."""

    def __init__(
        self,
        verifier_id: str = "independent-verifier-v9",
        backend: ExecutionBackend | None = None,
    ) -> None:
        self.verifier_id = verifier_id
        self.backend = backend or LocalIsolatedBackend()

    def verify(
        self,
        *,
        task_id: str,
        producer_agent: str,
        workspace_root: Path,
        test_argv: list[str] | None = None,
        protected_tests: list[str] | None = None,
        baseline_test_hashes: dict[str, str] | None = None,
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

        if tampered:
            ev_id = "EV9-" + hashlib.sha256(f"{task_id}:tamper:{utc_now()}".encode("utf-8")).hexdigest()[:12]
            return VerificationReport(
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
                stderr_excerpt=f"Protected test file(s) modified during patch: {tampered}",
                evidence_id=ev_id,
            )

        argv = test_argv or [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"]
        exec_res = self.backend.run_command(
            argv,
            cwd=workspace_root,
            timeout_s=timeout_s,
            policy=policy,
            actor=self.verifier_id,
        )
        ok = bool(exec_res.ok and exec_res.exit_code == 0)
        ev_id = "EV9-" + hashlib.sha256(f"{task_id}:{exec_res.exit_code}:{utc_now()}:{exec_res.stdout[:80]}".encode("utf-8")).hexdigest()[:12]
        return VerificationReport(
            task_id=task_id,
            producer_agent=producer_agent,
            verifier_id=self.verifier_id,
            agent_claimed_pass=agent_claimed_pass,
            observed_exit_code=exec_res.exit_code,
            independently_verified=ok,
            verdict="PASS" if ok else "FAIL",
            test_hashes_before=before,
            test_hashes_after=after,
            stdout_excerpt=exec_res.stdout,
            stderr_excerpt=exec_res.stderr,
            duration_ms=exec_res.duration_ms,
            evidence_id=ev_id,
        )

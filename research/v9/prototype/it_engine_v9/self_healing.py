"""Self-Healing Engineering Engine: bounded DETECT->REPRODUCE->DIAGNOSE->PLAN->PATCH->TEST->REVIEW->ACCEPT."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from .execution_fabric import LocalIsolatedBackend
from .memory import EngineeringMemory
from .security import SecurityLevel, SecurityPolicy
from .verifier import IndependentVerifier, hash_test_files


class SelfHealingEngine:
    """Runs bounded repair attempts in an isolated workspace with auto-rollback & tamper detection."""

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
        """Execute full 8-phase healing cycle strictly inside an isolated copy."""
        stages: list[dict[str, Any]] = []
        iso_root = self.backend.create_isolated_copy(source_root)
        policy = SecurityPolicy(iso_root)

        # 1. DETECT & 2. REPRODUCE (must actually fail before healing!)
        baseline_hashes = hash_test_files(iso_root, protected_tests)
        repro = self.verifier.verify(
            task_id=f"{task_id}-repro",
            producer_agent=producer_agent,
            workspace_root=iso_root,
            test_argv=test_argv,
            protected_tests=protected_tests,
            baseline_test_hashes=baseline_hashes,
            agent_claimed_pass=False,
            policy=policy,
        )
        stages.append({"stage": "DETECT_REPRODUCE", "exit_code": repro.observed_exit_code, "reproduced": not repro.independently_verified})
        if repro.independently_verified:
            return {
                "ok": True,
                "status": "already_passing",
                "isolated_root": str(iso_root),
                "attempts": 0,
                "stages": stages,
            }

        last_err = (repro.stderr_excerpt or repro.stdout_excerpt).strip()
        snap_before = self.backend.snapshot_files(iso_root)

        for attempt in range(1, self.max_attempts + 1):
            # 3. DIAGNOSE & 4. PLAN & 5. PATCH
            patches = patch_generator(attempt, last_err, iso_root)
            stages.append({"stage": "DIAGNOSE_PLAN_PATCH", "attempt": attempt, "files": sorted(patches.keys())})

            blocked = False
            for rel, content in patches.items():
                dec = policy.authorize(
                    actor=producer_agent,
                    level=SecurityLevel.L1_EXPERIMENTAL_WRITE,
                    action="patch_file",
                    target=rel,
                    content=content,
                )
                if not dec.allowed:
                    stages.append({"stage": "REVIEW_SECURITY", "attempt": attempt, "blocked": True, "reason": dec.reason, "findings": dec.findings})
                    blocked = True
                    break
                dst = (iso_root / rel).resolve()
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_text(content, encoding="utf-8", newline="\n")

            if blocked:
                restored = self.backend.restore_snapshot(iso_root, snap_before)
                stages.append({"stage": "ROLLBACK", "attempt": attempt, "restored": restored})
                continue

            # 6. TEST & 7. REVIEW (Independent verifier checks both tests & SHA-256 test integrity!)
            ver = self.verifier.verify(
                task_id=f"{task_id}-a{attempt}",
                producer_agent=producer_agent,
                workspace_root=iso_root,
                test_argv=test_argv,
                protected_tests=protected_tests,
                baseline_test_hashes=baseline_hashes,
                agent_claimed_pass=True,
                policy=policy,
            )
            snap_after = self.backend.snapshot_files(iso_root)
            diff_txt = self.backend.diff_snapshots(snap_before, snap_after)
            stages.append({"stage": "TEST_REVIEW", "attempt": attempt, "verdict": ver.verdict, "tampered": ver.tampered_tests})

            # 8. ACCEPT or ROLLBACK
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
                return {
                    "ok": True,
                    "status": "healed_and_verified",
                    "isolated_root": str(iso_root),
                    "attempts": attempt,
                    "diff": diff_txt,
                    "verification": ver.to_dict(),
                    "stages": stages,
                }

            last_err = (ver.stderr_excerpt or ver.stdout_excerpt).strip()
            restored = self.backend.restore_snapshot(iso_root, snap_before)
            stages.append({"stage": "ROLLBACK", "attempt": attempt, "reason": ver.verdict, "restored": restored})

        if self.memory is not None:
            self.memory.put(
                "error",
                f"{task_id}-unresolved",
                {"attempts": self.max_attempts, "last_error": last_err[:240]},
                source=self.verifier.verifier_id,
                tags=["self_healing", "failed"],
            )
        return {
            "ok": False,
            "status": "healing_exhausted",
            "isolated_root": str(iso_root),
            "attempts": self.max_attempts,
            "last_error": last_err[:400],
            "stages": stages,
        }

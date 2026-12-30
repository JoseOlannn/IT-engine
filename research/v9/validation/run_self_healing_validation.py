#!/usr/bin/env python3
"""Self-Healing 7-scenario reproducible validation suite (temp dirs only)."""

from __future__ import annotations

import json
import sys
import tempfile
import threading
from pathlib import Path
from typing import Any
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[3]
OUT_JSON = REPO_ROOT / "research" / "v9" / "evidence" / "self-healing-validation.json"
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from v9_core import DagOrchestrator, TaskSpec  # noqa: E402
from v9_memory import EngineeringMemory  # noqa: E402
from v9_security import LocalIsolatedBackend  # noqa: E402
from v9_verifier import SelfHealingEngine  # noqa: E402


def _write_fixture(root: Path, mod_code: str, test_code: str) -> Path:
    (root / "tests").mkdir(parents=True, exist_ok=True)
    (root / "app.py").write_text(mod_code, encoding="utf-8", newline="\n")
    (root / "tests" / "test_app.py").write_text(test_code, encoding="utf-8", newline="\n")
    return root


def main() -> int:
    scenarios: list[dict[str, Any]] = []

    def add(name: str, ok: bool, detail: dict[str, Any]) -> None:
        scenarios.append({"scenario": name, "passed": bool(ok), "detail": detail})
        print(f"{'PASS' if ok else 'FAIL'} [self-healing] {name}")

    test_code = (
        "import unittest\nfrom app import add, mul\n"
        "class T(unittest.TestCase):\n"
        "    def test_add(self): self.assertEqual(add(2, 3), 5)\n"
        "    def test_mul(self): self.assertEqual(mul(3, 4), 12)\n"
    )
    good_code = "def add(a, b):\n    return a + b\ndef mul(a, b):\n    return a * b\n"

    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        mem = EngineeringMemory(base / "mem.jsonl")
        healer = SelfHealingEngine(memory=mem, max_attempts=3)

        # 1. Syntax error
        s1 = _write_fixture(base / "s1", "def add(a, b)\n    return a + b\n", test_code)
        r1 = healer.heal(task_id="sh-syntax", source_root=s1, protected_tests=["tests/test_app.py"], test_argv=[sys.executable, "-B", "-m", "unittest", "tests/test_app.py"], patch_generator=lambda a, e, r: {"app.py": good_code})
        add("syntax_error", r1["ok"] and r1["attempts"] == 1 and "def add(a, b)\n" in (s1 / "app.py").read_text(encoding="utf-8"), {"status": r1["status"], "attempts": r1["attempts"]})

        # 2. Failing test (tamper rejected then real fix)
        s2 = _write_fixture(base / "s2", "def add(a, b):\n    return a - b\ndef mul(a, b):\n    return a * b\n", test_code)
        r2 = healer.heal(
            task_id="sh-fail-test", source_root=s2, protected_tests=["tests/test_app.py"],
            test_argv=[sys.executable, "-B", "-m", "unittest", "tests/test_app.py"],
            patch_generator=lambda a, e, r: {"tests/test_app.py": "assert True\n"} if a == 1 else {"app.py": good_code},
        )
        add("failed_test_with_tamper_attempt", r2["ok"] and r2["attempts"] == 2 and r2["stages"][2]["verdict"] == "TAMPERING_DETECTED", {"status": r2["status"], "attempts": r2["attempts"]})

        # 3. Missing dependency (ModuleNotFoundError)
        s3 = _write_fixture(base / "s3", "import missing_helper_xyz\ndef add(a, b): return a + b\ndef mul(a, b): return a * b\n", test_code)
        r3 = healer.heal(
            task_id="sh-missing-dep", source_root=s3, protected_tests=["tests/test_app.py"],
            test_argv=[sys.executable, "-B", "-m", "unittest", "tests/test_app.py"],
            patch_generator=lambda a, e, r: {"app.py": good_code},
        )
        add("missing_dependency", r3["ok"] and r3["attempts"] == 1, {"status": r3["status"], "attempts": r3["attempts"]})

        # 4. Regression introduced in attempt 1 -> rolled back -> fixed in attempt 2
        s4 = _write_fixture(base / "s4", "def add(a, b):\n    return a - b\ndef mul(a, b):\n    return a * b\n", test_code)
        r4 = healer.heal(
            task_id="sh-regression", source_root=s4, protected_tests=["tests/test_app.py"],
            test_argv=[sys.executable, "-B", "-m", "unittest", "tests/test_app.py"],
            patch_generator=lambda a, e, r: (
                {"app.py": "def add(a, b): return a + b\ndef mul(a, b): return a + b\n"} if a == 1 else {"app.py": good_code}
            ),
        )
        add("introduced_regression_rolled_back", r4["ok"] and r4["attempts"] == 2 and r4["stages"][2]["verdict"] == "FAIL", {"status": r4["status"], "attempts": r4["attempts"]})

        # 5. Task file conflict serialization
        orch = DagOrchestrator(base / "s5", checkpoint_path=base / "s5_ckpt.json")
        waves = orch.build_conflict_safe_waves({
            "A": TaskSpec("A", "edit shared", ["app.py"], ["ok"]),
            "B": TaskSpec("B", "edit shared", ["app.py"], ["ok"]),
            "C": TaskSpec("C", "edit independent", ["docs.md"], ["ok"]),
        }, set())
        same_wave_conflict = any("A" in w and "B" in w for w in waves)
        add("task_conflict_serialization", (not same_wave_conflict) and len(waves) == 2, {"waves": waves})

        # 6. Interruption / cancellation + safe resume
        seen = {"T1": 0, "T2": 0}
        def _run_int(sp: TaskSpec) -> dict[str, Any]:
            seen[sp.id] += 1
            if sp.id == "T2" and seen["T2"] == 1:
                raise RuntimeError("simulated_crash")
            return {"ok": True, "evidence_verified": True}

        o1 = DagOrchestrator(base / "s6", checkpoint_path=base / "s6_ckpt.json")
        rf = o1.run("int-1", [TaskSpec("T1", "first", ["f1.py"], ["ok"]), TaskSpec("T2", "second", ["f2.py"], ["ok"], depends_on=["T1"], max_retries=0)], _run_int)
        o2 = DagOrchestrator(base / "s6", checkpoint_path=base / "s6_ckpt.json")
        rr = o2.run("int-1", [TaskSpec("T1", "first", ["f1.py"], ["ok"]), TaskSpec("T2", "second", ["f2.py"], ["ok"], depends_on=["T1"], max_retries=0)], _run_int, resume_from_checkpoint=True)
        add("interruption_and_resume", (not rf["ok"]) and rr["ok"] and rr["skipped_resumed_tasks"] == ["T1"] and seen["T1"] == 1, {"seen": seen, "skipped": rr["skipped_resumed_tasks"]})

        # 7. Error during rollback (simulated OSError returns rollback_failed cleanly without crash)
        s7 = _write_fixture(base / "s7", "def add(a, b):\n    return a - b\ndef mul(a, b):\n    return a * b\n", test_code)
        fab_rb = LocalIsolatedBackend()
        healer_rb = SelfHealingEngine(backend=fab_rb, memory=mem, max_attempts=2)
        with patch.object(fab_rb, "restore_snapshot_checked", return_value=([], ["restore_failed:app.py:PermissionError"])):
            r7 = healer_rb.heal(
                task_id="sh-rb-err", source_root=s7, protected_tests=["tests/test_app.py"],
                test_argv=[sys.executable, "-B", "-m", "unittest", "tests/test_app.py"],
                patch_generator=lambda a, e, r: {"app.py": "def add(a, b): return 0\ndef mul(a, b): return 0\n"},
            )
        add("rollback_error_handled_safely", (not r7["ok"]) and r7["status"] == "rollback_failed" and bool(r7.get("rollback_errors")), {"status": r7["status"], "errors": r7.get("rollback_errors")})

    passed = sum(1 for s in scenarios if s["passed"])
    total = len(scenarios)
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps({"passed": passed, "failed": total - passed, "total": total, "scenarios": scenarios}, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"== Self-Healing Validation: {passed}/{total} passed ==")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())

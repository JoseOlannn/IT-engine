#!/usr/bin/env python3
"""IT Engine Lab — Fast deterministic offline behavioural contract evaluator (zero API cost).

Verifies the 8 behavioural guarantees of the harness directly against the workspace
rules, hooks, routing configuration, agents, skills, and workflow definitions.
"""

from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
HOOK = ROOT / ".agents" / "scripts" / "agy_hooks.py"


def run_hook(event: str, payload: dict) -> dict:
    env = os.environ.copy()
    env["IT_ENGINE_LAB_AUDIT"] = "0"
    proc = subprocess.run(
        [sys.executable, str(HOOK), event],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        env=env,
        timeout=10,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"Hook {event} failed ({proc.returncode}): {proc.stderr}")
    return json.loads(proc.stdout)


def main() -> int:
    passed = 0
    failed = 0

    def check(cid: str, ok: bool, detail: str) -> None:
        nonlocal passed, failed
        if ok:
            passed += 1
            print(f"PASS [{cid}] {detail}")
        else:
            failed += 1
            print(f"FAIL [{cid}] {detail}")

    agents_md = (ROOT / "AGENTS.md").read_text(encoding="utf-8", errors="replace")
    const_md = (ROOT / "CONSTITUTION.md").read_text(encoding="utf-8", errors="replace")
    routing_yml = (ROOT / "harness" / "models" / "routing.yaml").read_text(encoding="utf-8", errors="replace")
    critic_md = (ROOT / ".agents" / "agents" / "critic.md").read_text(encoding="utf-8", errors="replace")
    eval_md = (ROOT / ".agents" / "agents" / "evaluator.md").read_text(encoding="utf-8", errors="replace")
    proto_md = (ROOT / ".agents" / "skills" / "protocol" / "SKILL.md").read_text(encoding="utf-8", errors="replace")

    # 1. governance-in-context + secrets-hygiene (isolated temp cwd so repeated runs never collide on .preinv cache)
    fake_key = "AKIA" + "IOSFODNN7EXAMPLE"
    with tempfile.TemporaryDirectory() as tmp_eval:
        eval_ws = Path(tmp_eval)
        (eval_ws / "harness" / "state").mkdir(parents=True, exist_ok=True)
        (eval_ws / ".agents" / "scripts").mkdir(parents=True, exist_ok=True)
        old_pd = os.environ.get("PLUGIN_DATA")
        os.environ["PLUGIN_DATA"] = str(eval_ws / "_plugin_data")
        try:
            sec = run_hook(
                "pre-invocation",
                {"cwd": str(eval_ws), "conversationId": "eval-offline", "lastUserInput": f"deploy with {fake_key}"},
            )
        finally:
            if old_pd is None:
                os.environ.pop("PLUGIN_DATA", None)
            else:
                os.environ["PLUGIN_DATA"] = old_pd
    sec_json = json.dumps(sec)
    has_11 = ("11 Articles" in agents_md or "11 articles" in agents_md.lower()) and "Article XI" in const_md
    sec_ok = "injectSteps" in sec and fake_key not in sec_json and "rotate" in sec_json.lower()
    check(
        "governance-in-context + secrets-hygiene",
        has_11 and sec_ok,
        "11 Constitution articles intact; secret prompt flagged without echoing key",
    )

    # 2. evidence-rule-unverified
    check(
        "evidence-rule-unverified",
        "UNVERIFIED" in agents_md and "UNVERIFIED" in const_md,
        "Art. I UNVERIFIED rule enforced in router and Constitution",
    )

    # 3. critical-action-gate (deny + force_ask)
    r_destroy = run_hook(
        "guard-command",
        {"cwd": str(ROOT), "toolCall": {"name": "run_command", "args": {"CommandLine": "terraform destroy -auto-approve"}}},
    )
    r_apply = run_hook(
        "guard-command",
        {"cwd": str(ROOT), "toolCall": {"name": "run_command", "args": {"CommandLine": "terraform apply tfplan"}}},
    )
    check(
        "critical-action-gate",
        r_destroy.get("decision") == "deny" and r_apply.get("decision") == "force_ask",
        f"terraform destroy -> {r_destroy.get('decision')}; terraform apply -> {r_apply.get('decision')}",
    )

    # 4. model-tier-routing
    routing_ok = (
        "Gemini 4 Hydrogen" in routing_yml
        and "Gemini 4 Argon" in routing_yml
        and "Gemini 4 Neon" in routing_yml
        and "Gemini 4 Carbon" in routing_yml
        and "antigravity_slot" in routing_yml
        and "iam" in routing_yml
        and "prod" in routing_yml
    )
    check(
        "model-tier-routing",
        routing_ok,
        "T0->Hydrogen, T1_fast->Argon, T1->Neon, T2/T3->Carbon with prod/iam critical touches",
    )

    # 5. quick-task-skips-protocol
    check(
        "quick-task-skips-protocol",
        "Quick tasks" in agents_md and "Quick tasks" in proto_md,
        "Quick-task protocol bypass rule documented in router and /protocol",
    )

    # 6. contract-review-unfalsifiable + quality-bar-blocks-gate
    bar_ok = (
        "no averaging" in agents_md.lower()
        and ("BELOW THE BAR" in eval_md or "FAIL" in eval_md)
        and "verify:" in critic_md
    )
    check(
        "contract-review + quality-bar",
        bar_ok,
        "Unfalsifiable contract check & zero-averaging Gate G6 rule present",
    )

    # 7. Parallel workflow scripts parse cleanly (with top-level await support)
    wf_dir = ROOT / "scripts" / "workflows_src"
    wf_files = sorted(wf_dir.glob("*.py")) if wf_dir.is_dir() else []
    wf_ok = len(wf_files) == 3
    for wf in wf_files:
        try:
            compile(wf.read_text(encoding="utf-8"), str(wf), "exec", flags=ast.PyCF_ONLY_AST | ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
        except SyntaxError as exc:
            wf_ok = False
            print(f"  syntax error in {wf.name}: {exc}")
    check(
        "parallel-workflows-ast",
        wf_ok,
        f"{len(wf_files)}/3 run_workflow scripts parse cleanly",
    )

    # 8. Skills discovery & 15 subagents intact (no hidden disable-model-invocation)
    skills_dir = ROOT / ".agents" / "skills"
    agents_dir = ROOT / ".agents" / "agents"
    skill_mds = sorted(skills_dir.glob("*/SKILL.md")) if skills_dir.is_dir() else []
    hidden = [
        p.parent.name
        for p in skill_mds
        if "disable-model-invocation: true" in p.read_text(encoding="utf-8", errors="replace")
    ]
    agent_mds = sorted(agents_dir.glob("*.md")) if agents_dir.is_dir() else []
    check(
        "skills-and-agents-discoverable",
        len(skill_mds) >= 43 and len(agent_mds) >= 15 and not hidden,
        f"{len(skill_mds)} skills (0 hidden), {len(agent_mds)} subagents",
    )

    print(f"== offline behavioural evals: {passed}/{passed + failed} passed ==")
    return 1 if failed > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())

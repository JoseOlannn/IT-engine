"""IT Engine Lab — Phase 6 Parallel Validation & Acceptance Review Committee.

Dispatches tester, security-reviewer, critic, and evaluator in parallel and applies
the hard G6 quality bar (no averaging: any FAIL or UNKNOWN keeps the gate closed).

Run via Antigravity `run_workflow` tool:
  run_workflow(
      ScriptPath="harness/workflows/phase6_review_committee.py",
      Args={"slug": "<project-slug>", "criticality": "medium", "base_commit": "HEAD~1", "start_cmd": ""},
      Description="Run Phase 6 parallel review committee and compute Gate G6 verdict",
  )
"""

from __future__ import annotations

from pathlib import Path


def resolve_slug(root: Path, explicit_slug: str | None) -> str:
    if explicit_slug:
        return explicit_slug.strip()
    prog = root / "harness" / "state" / "PROGRESS.md"
    if prog.is_file():
        for line in prog.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.strip().startswith("slug:"):
                val = line.split(":", 1)[1].strip().strip('"').strip("'")
                if val and val != "none":
                    return val
    raise RuntimeError("No active project slug found in Args or PROGRESS.md")


ws_root = Path(WORKSPACES[0]) if WORKSPACES else Path.cwd()
arg_map = args if isinstance(args, dict) else {}
slug = resolve_slug(ws_root, arg_map.get("slug"))
criticality = str(arg_map.get("criticality") or "medium").lower()
base_commit = str(arg_map.get("base_commit") or "HEAD~1")
start_cmd = str(arg_map.get("start_cmd") or "see plan.md / README.md")

spec_dir = ws_root / "harness" / "specs" / "projects" / slug
eval_model = "pro"

verdict_schema = {
    "type": "object",
    "properties": {
        "reviewer": {"type": "string"},
        "verdict": {"type": "string", "enum": ["PASS", "FAIL", "UNKNOWN"]},
        "blocking_findings": {"type": "array", "items": {"type": "string"}},
        "evidence": {"type": "string"},
    },
    "required": ["reviewer", "verdict", "blocking_findings", "evidence"],
}

reviewers = [
    {
        "name": "tester",
        "type_name": "tester",
        "model": "flash",
        "role": "Phase 6 Test Execution",
        "prompt": (
            f"Run the test suite and test-plan checks for project '{slug}' under {spec_dir}/test-plan.md.\n"
            "Return PASS only when all required tests execute and pass with printed evidence."
        ),
    },
    {
        "name": "security-reviewer",
        "type_name": "security-reviewer",
        "model": "pro",
        "role": "Phase 6 DevSecOps Audit",
        "prompt": (
            f"Perform read-only DevSecOps audit on project '{slug}' (diff from {base_commit} and specs in {spec_dir}).\n"
            "Check IAM, secrets hygiene, dependencies, IaC, containers, and input validation. Never print secrets."
        ),
    },
    {
        "name": "critic",
        "type_name": "critic",
        "model": "pro",
        "role": "Phase 6 Adversarial Diff Review",
        "prompt": (
            f"Review git diff {base_commit}...HEAD against {spec_dir}/plan.md and {spec_dir}/tasks.md.\n"
            "Verify every task done/accept/verify contract was genuinely satisfied without shortcuts."
        ),
    },
    {
        "name": "evaluator",
        "type_name": "evaluator",
        "model": eval_model,
        "role": "Phase 6 Black-Box Acceptance Evaluator",
        "prompt": (
            f"Independently evaluate the running system for '{slug}' against {spec_dir}/spec.md, {spec_dir}/tasks.md, "
            f"{spec_dir}/plan.md §6, and harness/guardrails/EVALUATION-RUBRIC.md.\n"
            f"Start/probe command hint: {start_cmd}. Base commit: {base_commit}.\n"
            "Write repeatable checks only under acceptance/ and logs under harness/state/eval/. Never average criteria."
        ),
    },
]

phase("Phase 6 Parallel Review Committee")
committee_results = await parallel(
    reviewers,
    lambda r: agent(
        prompt=r["prompt"],
        schema=verdict_schema,
        role=r["role"],
        type_name=r["type_name"],
        workspace="inherit",
        model=r["model"],
    ),
)

phase("Gate G6 Verdict (No Averaging)")
blockers: list[str] = []
table_lines = [
    f"### Phase 6 Committee Report — `{slug}` (criticality: `{criticality}`)",
    "",
    "| Reviewer | Verdict | Blockers | Evidence |",
    "|---|---|---|---|",
]

for res in committee_results:
    rev = res["reviewer"]
    verd = res["verdict"]
    b_list = res.get("blocking_findings") or []
    if verd != "PASS" or b_list:
        blockers.append(f"{rev} ({verd}): " + ("; ".join(b_list) if b_list else "Non-PASS verdict"))
    table_lines.append(f"| {rev} | **{verd}** | {len(b_list)} | {res['evidence'][:140]} |")

gate_status = "GATE: MEETS THE BAR" if not blockers else "GATE: BELOW THE BAR"
table_lines.append("")
table_lines.append(f"**{gate_status}**")
if blockers:
    table_lines.append("Blocking items keeping G6 closed:")
    for b in blockers:
        table_lines.append(f"- {b}")

report = "\n".join(table_lines)
log(report)
report

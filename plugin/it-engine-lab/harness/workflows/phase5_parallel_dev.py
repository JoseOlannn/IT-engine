"""IT Engine Lab — Phase 5 Parallel Development & Independent Verification workflow.

Run via Antigravity `run_workflow` tool:
  run_workflow(
      ScriptPath="harness/workflows/phase5_parallel_dev.py",
      Args={"slug": "<project-slug>"},
      Description="Run parallel [P] Phase 5 tasks and independent verifications",
  )
"""

from __future__ import annotations

import re
from pathlib import Path


# Maps routing.yaml tiers (Hydrogen / Argon / Neon / Carbon) to Antigravity run_workflow enum slots
TIER_TO_MODEL = {
    "T0": "flash_lite",       # Gemini 4 Hydrogen
    "T1_fast": "flash",       # Gemini 4 Argon
    "T1": "flash",            # Gemini 4 Neon
    "T2": "pro",              # Gemini 4 Carbon
    "T3": "pro",              # Gemini 4 Carbon (escalated/autonomous)
}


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


def extract_parallel_tasks(tasks_file: Path) -> list[dict[str, str]]:
    text = tasks_file.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    blocks: list[list[str]] = []
    cur: list[str] = []
    for line in lines:
        if line.startswith("- [ ]"):
            if cur:
                blocks.append(cur)
            cur = [line]
        elif cur and (line.startswith("  ") or line.strip() == ""):
            cur.append(line)
        else:
            if cur:
                blocks.append(cur)
                cur = []
    if cur:
        blocks.append(cur)

    parsed: list[dict[str, str]] = []
    for blk in blocks:
        header = blk[0]
        body = "\n".join(blk)
        if "[P]" not in header and "[P]" not in body:
            continue
        m_id = re.search(r"\b(T\d+(?:\.\d+)?)\b", header)
        task_id = m_id.group(1) if m_id else f"TASK-{len(parsed) + 1}"
        m_tier = re.search(r"\b(T1_fast|T[0-3])\b", body[len(header):] or header)
        tier = m_tier.group(1) if m_tier else "T1"
        m_role = re.search(r"(role-[a-z-]+)", body)
        role_skill = m_role.group(1) if m_role else "role-developer"
        m_verify = re.search(r"verify:\s*(.+)", body, re.IGNORECASE)
        verify_cmd = m_verify.group(1).strip() if m_verify else ""
        parsed.append(
            {
                "id": task_id,
                "header": header,
                "block": body.strip(),
                "tier": tier,
                "model": TIER_TO_MODEL.get(tier, "flash"),
                "role_skill": role_skill,
                "verify": verify_cmd,
            }
        )
    return parsed


ws_root = Path(WORKSPACES[0]) if WORKSPACES else Path.cwd()
slug = resolve_slug(ws_root, args.get("slug") if isinstance(args, dict) else None)
tasks_path = ws_root / "harness" / "specs" / "projects" / slug / "tasks.md"
if not tasks_path.is_file():
    raise RuntimeError(f"tasks.md not found at {tasks_path}")

parallel_tasks = extract_parallel_tasks(tasks_path)
if not parallel_tasks:
    log(f"No open [P] parallel tasks found in {tasks_path}")
    "No open [P] tasks to execute."
else:
    phase("1. Parallel Implementation (Isolated Workspaces)")
    impl_schema = {
        "type": "object",
        "properties": {
            "task_id": {"type": "string"},
            "files_changed": {"type": "array", "items": {"type": "string"}},
            "verify_cmd": {"type": "string"},
            "summary": {"type": "string"},
        },
        "required": ["task_id", "files_changed", "verify_cmd", "summary"],
    }

    impl_results = await parallel(
        parallel_tasks,
        lambda t: agent(
            prompt=(
                f"Execute ONE parallel task ({t['id']}) for project '{slug}'.\n"
                f"Load role skill '{t['role_skill']}' via read_file on its SKILL.md first.\n"
                f"Follow Constitution Art. I (evidence), IV (no secrets), V (verify before done).\n\n"
                f"Task contract:\n{t['block']}\n"
            ),
            schema=impl_schema,
            role=f"Implement {t['id']} ({t['role_skill']})",
            type_name="implementer",
            workspace="share",
            model=t["model"],
        ),
    )

    phase("2. Independent Verification (Constitution Art. V)")
    verify_schema = {
        "type": "object",
        "properties": {
            "task_id": {"type": "string"},
            "passed": {"type": "boolean"},
            "command_run": {"type": "string"},
            "evidence": {"type": "string"},
        },
        "required": ["task_id", "passed", "command_run", "evidence"],
    }

    verify_results = await parallel(
        impl_results,
        lambda r: agent(
            prompt=(
                f"Independently verify task '{r['task_id']}' for project '{slug}'.\n"
                f"Run its verify command: {r['verify_cmd']}\n"
                f"Changed files reported: {', '.join(r['files_changed'])}\n"
                "Do NOT modify product code. Return passed=true only if the command exited 0 with real output."
            ),
            schema=verify_schema,
            role=f"Verify {r['task_id']}",
            type_name="tester",
            workspace="inherit",
            model="flash",
        ),
    )

    lines = [
        "| Task | Files | Verify Command | Passed | Evidence |",
        "|---|---|---|---|---|",
    ]
    for ir, vr in zip(impl_results, verify_results):
        status = "PASS" if vr["passed"] else "FAIL"
        lines.append(
            f"| {ir['task_id']} | {', '.join(ir['files_changed']) or '-'} | "
            f"`{vr['command_run']}` | {status} | {vr['evidence'][:120]} |"
        )
    summary_md = "\n".join(lines)
    log(summary_md)
    summary_md

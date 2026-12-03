---
name: harness-doctor
description: >-
  Self-check of the IT Engine Lab Antigravity installation — validates AGENTS.md,
  CONSTITUTION.md, hooks.json, agy_hooks.py, 11 glob rules, 15 subagents, 43 skills,
  workflows, modular Virtual Office MCP App, critical-actions.txt regexes, and simulated guardrail decisions.
---

# /harness-doctor — Antigravity installation self-check

Run the Python validator script using `run_command` and report its output directly:

1. In workspace/embedded mode:
   `python .agents/skills/harness-doctor/scripts/validate.py`
2. When validating the installed global plugin:
   `python "$HOME/.gemini/config/plugins/it-engine-lab/skills/harness-doctor/scripts/validate.py"`
   (On Windows PowerShell: `python "$env:USERPROFILE\.gemini\config\plugins\it-engine-lab\skills\harness-doctor\scripts\validate.py"`)
3. For a compact report showing only warnings/failures (always exit 0), pass `--report`.
4. To run the full 150+ assertion hook & MCP contract test suite in the harness repo:
   `python scripts/test_hooks.py`

For each `FAIL`, explain the cause and exact fix in one line. Do not modify governance files
(`CONSTITUTION.md`, `AGENTS.md`, `hooks.json`, `critical-actions.txt`) without explicit user confirmation.

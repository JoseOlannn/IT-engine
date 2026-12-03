---
name: route
description: "Show or override the model tier (T0 Gemini 4 Hydrogen / T1_fast Argon / T1 Neon / T2-T3 Carbon) and effort for a task or a kind of work using harness/models/routing.yaml; explains the rule that matched and records manual overrides. Use when the user asks which model to use, says a task is too slow/expensive/weak, or wants to change routing."
---

# /route — model tier lookup and override

> Harness root (templates, phase files, `routing.yaml`, guardrail documents): check `harness/` in the current workspace first; if absent (global plugin mode), read from `~/.gemini/config/plugins/it-engine-lab/harness/`. Project artifacts (`harness/state/`, `harness/specs/projects/`, `harness/feedback/LESSONS.md`) always live in the active project.


Apply this workflow to the arguments or request provided by the user.

1. Read `harness/models/routing.yaml`. If a task id is given, read its block from the active
   project's `tasks.md` (unknown id → list the existing ids and write nothing); otherwise classify the description by `type`, `size`, `criticality` and
   `touches` (critical touches list).
2. Walk the `rules` in order; the first match gives tier + effort. Show the matched rule id and
   the reason in one line.
3. If a tier/effort override is given: update the task block in `tasks.md` (`tier:`/`effort:`)
   and append a line to `harness/state/DECISIONS.md` (`route override: <task> <from>→<to>:
   <reason>`). Respect `escalation.cap` and `t3_enabled`; T3 requires the user's explicit OK.
4. Remind the escalation ladder when relevant: 2 failed verifications → +1 tier; 3 escalations in a
   project → stop and ask the user (re-plan if the failures point at the plan).
5. Session-level controls (tell the user, do not run them silently): `/model <alias>`,
   `/effort <level>`, `Antigravity Plan/Execute mode (Carbon plan / Neon execute)`, `Model parameter on invoke_subagent / routing.yaml` (warn: it also downgrades the
   planner, critic and security reviewer), `availableModels`.

Output format:
```
TASK/WORK: … · type … · size … · criticality … · touches …
RULE: <id> → tier Tn (<alias>) · effort <level>
OVERRIDE: none | applied (<from>→<to>) recorded in DECISIONS.md
NOTE: <escalation or cost remark if any>
```

---
trigger: glob
description: "Rules for harness project specs, tasks, credentials inventory, and state tracking"
globs: "**/harness/specs/projects/**, **/harness/state/**"
---

# Rules for project artifacts and state files

- `spec.md` never names a stack, library or repository layout — move that to `plan.md`.
- `[NEEDS CLARIFICATION: …]` markers must be resolved (asked, answered, removed) before G1.
- `tasks.md`: WIP = 1 (`[~]`); every task keeps `tier:`, `verify:` and `done:` lines; completed
  tasks keep their evidence pointer; never delete tasks — mark `[!]` blocked or move to
  *Carried over* with the reason.
- `credentials.md` contains names, scopes and status only. If a secret value appears, remove it,
  ask for rotation, and record the incident in `DECISIONS.md`.
- `PROGRESS.md` frontmatter keys are a contract with the hooks (`project`, `slug`, `phase`,
  `phase_status`, `gates`, `next`, `updated`); keep them valid YAML on one line each.
- Log entries are append-only and dated; never rewrite history in `PROGRESS.md` or
  `DECISIONS.md`.

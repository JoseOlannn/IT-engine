---
name: retro
description: "Run the end-of-project retrospective that feeds the harness back — lessons appended to harness/feedback/LESSONS.md and concrete one-file patch proposals (AGENTS.md line, skill reference, hook pattern, routing rule). Use at phase 7, after an incident, or whenever the user says \\\"what should we learn / improve the harness\\\"."
---

# /retro — feedback loop

> Harness root (templates, phase files, `routing.yaml`, guardrail documents): check `harness/` in the current workspace first; if absent (global plugin mode), read from `~/.gemini/config/plugins/it-engine-lab/harness/`. Project artifacts (`harness/state/`, `harness/specs/projects/`, `harness/feedback/LESSONS.md`) always live in the active project.


Target argument provided by the user (slug; defaults to the active project; with no project at all, run the
retro on the session itself: the user's corrections and the audit log). Method:
`harness/loop/FEEDBACK-LOOP.md`.

1. Collect the user corrections you remember from this project (the most valuable input) and
   write them as bullet facts.
2. Dispatch `retro` with: the slug, your bullet facts, and the files to read (`PROGRESS.md`,
   `DECISIONS.md`, `audit.jsonl`, `test-plan.md`, `tasks.md`). It appends the dated entry to
   `LESSONS.md` (the file-protection hook asks for confirmation — approve only if the edit is an
   append) and returns patch proposals.
3. Present the top lessons and the proposals as a numbered list; for each proposal show the
   exact file and the diff-sized change. Apply only the ones the user approves; governance files
   (Constitution, settings, hooks, policies) always ask. A proposal that adds or changes a skill
   includes its page in `docs/skills/<skill-name>.md` (from `docs/skills/TEMPLATE.md`); the doctor
   fails without it.
4. Record applied patches in `CHANGELOG.md` with a version bump (patch for tuning, minor for new
   skills/rules, major for Constitution amendments).
5. Health signals to report: guard ask/deny ratio, escalations, re-opened gates, T2 share of
   tasks, lessons still `proposed` from earlier retros.

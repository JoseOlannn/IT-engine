---
name: protocol
description: "Drive the IT Engine Lab 7-phase protocol for a project (framing → validation → structuring → credentials → development → test → finalization). Use whenever the user starts, resumes, advances, blocks or asks the status of a project, or mentions phases/gates/plan/spec/handover — even if they don't say \\\"protocol\\\"."
---

# /protocol — phase driver

Apply this workflow to the arguments or request provided by the user.

State lives in the **project's** `harness/state/PROGRESS.md` (frontmatter contract in
`harness/protocol/PROTOCOL.md`). Read **only** the file of the phase you are in:
`harness/protocol/phases/0N-*.md`.

Harness root (phase files, templates, `routing.yaml`, guardrail documents): workspace `harness/` or `~/.gemini/config/plugins/it-engine-lab/harness/` in global plugin mode. Project artifacts
(`harness/state/`, `harness/specs/projects/<slug>/`, `harness/feedback/LESSONS.md`) always live in the
project. If `harness/state/PROGRESS.md` does not exist yet (plugin mode, first project), create
`harness/state/` and `harness/specs/projects/` in the project and copy the frontmatter template from
`<harness-root>/harness/protocol/PROTOCOL.md` before running `start`.

## Commands

- `start <slug> "<brief>"` — an active project in `PROGRESS.md`? ask before setting it aside (files
  stay, log the switch). The slug folder exists? open it, never recreate. Else create it from the
  templates (`spec.md` first; others when their phase begins), set `project`, `slug`, `phase: 1`,
  `phase_status: in_progress`, `next: draft spec`, log the start, then run phase 1.
- `status` — frontmatter, gate table, first 5 open tasks, next action. Changes nothing.
- `next` — verify the phase's gate (artifact + checks + confirmation when required). Passed: mark
  `gates.G<n>: passed`, increment `phase`, set `next`, log, run the new phase file. Not passed: set
  `phase_status: gate_pending|blocked` and say exactly what is missing.
- `<phase-number>` — jump to a phase (only backwards, for amendments; record the reason in
  `DECISIONS.md`).
- `block "<reason>"` — set `phase_status: blocked`, `next: <what unblocks>`, log; stop.
- `close` — phase 7 only: checks G7 (docs + runbook from evidence, release artifacts, a dated
  `LESSONS.md` entry) and marks `gates.G7: passed` itself, then — after the user acknowledges the
  hand-over, or by default when the user is absent (state it) — final log line, `project: none`,
  `slug: none`, `phase: 0`, `phase_status: idle`. `next` at phase 7 runs `close`. No or unknown argument → `status` + this list.

## Running a phase

1. Read `harness/protocol/phases/0N-*.md` and follow its steps; dispatch the sub-agents it names
   with complete prompts (task, role skill, paths, done criteria, output contract, model tier).
2. Keep the user informed with short status lines; ask gate questions with `ask_question`
   (recommended option first). If the user is absent, state the default and continue where the
   phase allows it ("default after statement"); never for G4 credentials or production actions.
3. Update `PROGRESS.md` before any risky step and after every task; one dated log line each.
4. Quick tasks (one-sentence diff, no risk) do not use the protocol; say so and proceed with
   the always-on rules.

## Gate checklist (apply at `next`)

The evidence each gate needs is the Gate column of the phase table in `harness/protocol/PROTOCOL.md`
(G1–G7); read the row for the gate you are closing and quote the evidence in `PROGRESS.md`.

## Reinicio de compuertas (`G1..G7`) y `/protocol reset`

- Al iniciar un proyecto nuevo con `/protocol` (o cuando `PROGRESS.md` está en `phase: 7 / completed`), ejecuta siempre `python scripts/harness_cli.py start <slug> "<brief>"` (o `python scripts/harness_cli.py reset`) para reiniciar `phase: 1`, `phase_status: in_progress`, `gates: {G1..G7: pending}` y limpiar `live-activity.json` antes de iniciar `G1`.
- Al retroceder con `/protocol <N>`, devuelve `G(N+1)..G7` a `pending` para exigir nueva verificación.

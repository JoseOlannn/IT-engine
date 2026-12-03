# The agent loop

How the orchestrator and every sub-agent move through a unit of work. The loop is the same at
every scale — a one-line fix, a task from `tasks.md`, or a whole phase — only the depth changes.

```
        ┌──────────────────────────────────────────────────────────────┐
        │  OBSERVE   read state (PROGRESS.md, task, files, outputs)     │
        │     ↓      never act on memory of a file; open it             │
        │  ORIENT    load the role skill / phase file / reference       │
        │     ↓      pick tier & sub-agent (routing.yaml)               │
        │  DECIDE    smallest next action; critical? → dry-run + ask    │
        │     ↓      state assumptions and UNVERIFIED items             │
        │  ACT       one task; edits/commands through hooks             │
        │     ↓                                                         │
        │  VERIFY    run the task's check; read the output              │
        │     ↓      fail → fix (≤2) → escalate tier → ask              │
        │  RECORD    PROGRESS.md log, DECISIONS.md, commit              │
        └───────────────▲──────────────────────────────┬───────────────┘
                        └────────── next task ─────────┘
```

## Observe

- Start from disk: `PROGRESS.md` (phase, next), the task block, `git status`. The session and
  prompt hooks inject the one-line summary; read the files only when the detail is needed.
- Look before asserting: `Grep`/`Read` the code, `describe`/`get` the resource, `--help` the CLI.

## Orient

- Load exactly one role skill for the task (two only when the task is a hand-off between roles).
- Read the current phase file, not the whole protocol. Read one reference file at a time.
- Choose where the work runs: main context (small, interactive, needs history) or a sub-agent
  (noisy, self-contained, parallelizable). Pass the tier from `tasks.md`.

## Decide

- Prefer the reversible version of every action: `plan` before `apply`, `--dry-run` before
  `apply`, `diff` before `push`, `SELECT` before `UPDATE`, a feature flag before a cutover.
- If the next action is critical (`PERMISSIONS-MATRIX.md`), prepare the evidence the user needs
  to decide (what changes, blast radius, rollback) and ask once, precisely.
- If a wrong guess is cheap, decide and write the assumption down; if expensive, ask.

## Act

- One task, one owner, WIP = 1. Touch only the files in the task block.
- All commands and edits pass through hooks; a blocked action is reported with its reason and a
  safe alternative — never retried in a different shape to evade the block.
- Keep outputs filtered (`OUTPUT-VALIDATION.md`).

## Verify

- Run the task's `verify:` command and read the result. Evidence or `UNVERIFIED`. A sub-agent's
  own run does not close its task: the orchestrator re-runs it (the tester from criticality high).
- Failures: fix within the task (max two attempts at the same tier), then escalate one tier, then
  ask. A failure that reveals a spec/plan error goes back to the phase that owns it.
- For risky changes ask `critic` for an adversarial look at the diff against the plan.

## Record

- `PROGRESS.md`: one line with date and time (task id, result, evidence pointer). Update `next:`.
- `DECISIONS.md`: anything a future reader would ask "why?" about.
- Commit (conventional message) when the check passes; never commit secrets or generated files.
- Lessons: if something surprised you, note it for `/retro` (a `LESSON:` line in the log).

## Stop conditions

- Gate reached → report with evidence, ask for the gate confirmation.
- Blocked on the user (credentials, decision) → set `phase_status: blocked`, write `next:`, stop.
- Budget: if a task has consumed more than ~3× its size estimate, stop and re-plan it.
- The Stop hook will nudge once if edits happened without a verification run.

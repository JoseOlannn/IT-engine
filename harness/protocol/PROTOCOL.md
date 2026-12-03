# The 7-phase protocol

Every project the harness runs goes through these phases in order. Each phase produces an
artifact and ends at a **gate**. A gate is passed by evidence (an artifact that exists and a
check that ran) plus, where marked, the user's explicit confirmation. The orchestrator records
the phase and gate status in `harness/state/PROGRESS.md`; hooks re-inject that state on every
prompt and after compaction, so the protocol survives long sessions and context resets.

| # | Phase | Produces | Gate | Who confirms |
|---|---|---|---|---|
| 1 | Framing | `spec.md` | G1 `spec.md` complete, no `[NEEDS CLARIFICATION]`, scope confirmed | user |
| 2 | Validation | critic report appended to `spec.md` | G2 critic PASS / PASS WITH RISKS appended to the spec, risks accepted or mitigated | critic → user |
| 3 | Structuring | `deployment.md` (when deployable), `plan.md`, `tasks.md` (ordered, sized, tiered) | G3 plan gates ticked or justified, `tasks.md` with tiers and contracts, from medium: contract review AGREED (or open items accepted by the user) and quality bar stated; accepted (or default stated) | critic → user (default after statement) |
| 4 | Credentials | `credentials.md` (names, scopes, validation status) | G4 every connection green, or deferred with the blocked tasks marked | credential-checker |
| 5 | Development | code, commits, `PROGRESS.md` log | G5 all tasks `[x]` with a `verify:` run read by someone other than the implementer, tree clean, pushes only under the plan's push rule, log updated | orchestrator |
| 6 | Test & validation | `test-plan.md` results, review findings fixed | G6 every test-plan row resulted, required checks green, coverage at the plan's threshold, no open critical/high findings, rubric criteria at the quality bar (medium+) | tester + evaluator + critic/security-reviewer |
| 7 | Finalization | docs, `runbook.md`, release, `LESSONS.md` entry | G7 docs and runbook from evidence, release artifacts, dated `LESSONS.md` entry, hand-over acknowledged | user |

Phase files: `phases/01-framing.md` … `phases/07-finalization.md`. Read **only** the current
phase's file (Constitution Art. VI). The `/protocol` skill drives transitions.

## Rules that apply to every phase

- The phase number only moves forward when its gate is passed; a failed gate stays in the same
  phase with `phase_status: blocked` and a `next:` line that says what unblocks it.
- A phase may be re-entered (for example, a test failure in phase 6 that needs a spec change sends
  the project back to phase 1 for an amendment, with the reason recorded in `DECISIONS.md`).
- "Default after statement" means: present the proposal, ask for confirmation with
  `ask_question`; if the user is not present or does not answer, state the default taken and
  proceed — never silently.
- Skip the protocol for quick tasks (a one-sentence diff with no risk). Quick tasks still obey the
  Constitution and the always-on rules in `AGENTS.md`.
- Every phase ends with `PROGRESS.md` updated: phase, status, gate result, next action, and a
  one-line log entry with the date.

## PROGRESS.md frontmatter contract (read by hooks)

```yaml
---
project: <human name>        # "none" when idle
slug: <kebab-case>           # folder under harness/specs/projects/
phase: 0..7                  # 0 = idle (no project)
phase_status: idle | in_progress | blocked | gate_pending | done
gates: {G1: pending|passed|waived, ...}
next: <one line, imperative>
updated: YYYY-MM-DD
---
```

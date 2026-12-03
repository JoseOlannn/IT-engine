# The feedback loop (how the harness learns from every project)

A harness that does not change after a project is just a prompt. This loop turns what happened
into durable improvements, in files, with the user's approval.

## Inputs

| Source | What it contains |
|---|---|
| `harness/state/PROGRESS.md` log | what was done, re-done, blocked |
| `harness/state/audit.jsonl` | every command; guard `ask`/`deny` decisions (what nearly went wrong) |
| `harness/state/DECISIONS.md` | why things were chosen |
| `test-plan.md` results | what failed first, what was re-run |
| user corrections in chat | the most valuable signal: "that's not what I meant", "don't do that" |
| `/usage` attribution | which skills/sub-agents consumed tokens |

## The retro (phase 7, `/retro`, sub-agent `retro` on T0)

1. Collect the inputs above (the sub-agent reads files; the orchestrator passes the corrections it
   remembers from the session).
2. Answer six questions, briefly:
   - What did the harness get wrong, and which rule/skill/hook would have prevented it?
   - Where did tokens or time go that did not produce value (re-reads, over-planning, wrong tier)?
   - Which guard decisions were right, which were noise (false `ask`s to tune)?
   - Which tier assignments were wrong (escalations, or T2 work that T1 handled first try)?
   - What knowledge was missing from a role skill or reference (and the source that filled it)?
   - What should the next project of this kind do differently in phase 1?
3. Append to `harness/feedback/LESSONS.md` using the entry format below (append-only, newest last).
4. Produce **patch proposals**, each one concrete and small, targeted at one file:
   - a line for `AGENTS.md` (only if it must be always-on; otherwise a skill reference)
   - a reference file or paragraph for a role skill
   - a pattern for `critical-actions.txt` or a permission rule
   - a routing rule or a sub-agent default in `routing.yaml`
   - a template field in `harness/specs/`
5. The user approves patches (hooks ask for confirmation on governance files). Applied patches are
   listed in `CHANGELOG.md` with the harness version bump.

## LESSONS.md entry format

```
## YYYY-MM-DD · <project slug> · criticality <level>
- LESSON: <one sentence, actionable, general — not project trivia>
  cause: <what happened> · evidence: <file/log/commit> · patch: <file → change> · status: proposed|applied
- LESSON: ...
```

The three most recent `- LESSON:` lines are re-injected at every session start by the session hook,
so the latest learning is always present without loading the whole file. Keep `LESSONS.md` under
~300 lines by consolidating old entries into the skills they improved.

## Harness health signals (check in `/retro` and quarterly)

- Ratio of `deny`/`ask` guard events to total commands (rising noise → tune patterns).
- Escalations per project (rising → planner mis-sizes tasks or T1 lacks context).
- Re-opened gates (spec amendments after phase 3 → phase 1 questions were weak).
- Tokens per task by tier from `/usage` (T2 share rising on routine work → routing drift).
- Lessons marked `proposed` for more than two projects (the loop is open; close it).

## Where learning does NOT go

- Project-specific facts belong in the project's spec/plan/runbook, not in the harness.
- Personal preferences belong in `AGENTS.local.md` or user settings, not in shared files.
- Never weaken a guardrail because it was inconvenient once; tune the pattern instead.

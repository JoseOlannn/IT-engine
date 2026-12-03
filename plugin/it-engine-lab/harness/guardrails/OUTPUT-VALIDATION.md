# Output validation and filters

How outputs are checked before they reach the user, a repository or a running system, and how
noisy outputs are filtered before they reach the context window.

## Layers (cheapest first)

| Layer | What it checks | Mechanism | Cost |
|---|---|---|---|
| L0 Permissions | the action is allowed at all | `permissions.allow/ask/deny` in `.agents/hooks.json` | 0 |
| L1 Deterministic hooks | critical commands, protected files, syntax of edited files | `guard-critical.sh`, `protect-files.sh`, `post-edit-check.sh` | 0 (only errors enter context) |
| L2 Self-verification | the task's own `verify:` command, lint, type check, dry-run | implementer/tester run it and paste the output | low |
| L3 Verify-before-done gate | an edit happened and no check ran | `stop-gate.sh` (one nudge per turn) | 0 |
| L4 Independent review | plan vs. diff, requirements coverage, security | `critic`, `security-reviewer` in fresh contexts | medium (sub-agent run) |
| L5 Human gate | irreversible or external effects | `ask` rules + confirmation in chat | user's time |

## Output contract for every sub-agent and every phase report

```
RESULT: done | partial | blocked
CHANGES: files touched (path), resources created/modified (name, type)
EVIDENCE: command → exit code → key output lines (or log path under harness/state/)
UNVERIFIED: claims that could not be checked, and why
OPEN: questions / decisions needed from the user
NEXT: the single next action
```

A report without `EVIDENCE` is incomplete; the orchestrator sends it back rather than accepting it.

## Filters (keep context small and clean)

- Test runners are rewritten by `filter-test-output.sh`: full output to
  `harness/state/last-test-output.log`, context gets failures + tail + exit code.
- Large reads: never `cat` a log; use `grep -n`, `tail -n`, `jq` selectors, or delegate to a
  sub-agent and ask for a summary with line references.
- Cloud/cluster listings: always filter (`--query`, `-o jsonpath`, `--filter`, `| head`).
- Secrets: hooks deny reading secret files; sub-agents are instructed to redact tokens
  (`****` + last 4) if one appears in output by accident, and to report the leak.
- Diffs over ~300 lines are reviewed file by file by a sub-agent, not pasted whole.

## Structured outputs

When a phase needs machine-readable results (task tables, check matrices), write them as Markdown
tables in the project folder, not only in chat. Sub-agents may be asked for JSON when the
orchestrator will parse it (schema in the dispatch prompt).

## Accepting a result

The orchestrator accepts a result only when: the output contract is complete, evidence matches
the claimed changes (re-run the task's `verify:`; a task never closes on the sub-agent's word), hooks reported no blocked actions that were "worked around",
and `PROGRESS.md` can be updated with a truthful line.

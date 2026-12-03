# Context and memory management

The context window is the harness's scarcest resource: performance degrades as it fills and
every token in it is re-sent (cached or not) on every request. This policy says what lives where,
what loads when, and how the harness survives compaction and new sessions.

## What loads, and what it costs

| Source | When | Approx. cost | Policy |
|---|---|---|---|
| `AGENTS.md` + `@CONSTITUTION.md` | every session | ~3.5K tokens | keep AGENTS.md < 200 lines; everything else is on demand |
| Skill descriptions (27 skills) | every session | ~2.7K | descriptions ≤ 700 chars (the listing truncates at 1,536); `disable-model-invocation` for user-only skills |
| Sub-agent descriptions | every session | ~0.6K | one line each |
| Session hook output | start / resume / compact | ~0.2K | ≤ 25 lines |
| Prompt hook line | each prompt | ~40 | one line, only when a project is active |
| Path-scoped rules | when a matching file is read/edited | 0.3–0.6K each | only `paths:`-scoped rules in `.agents/rules/` |
| Skill bodies and references | when invoked / read | 0.5–3K | body ≤ 150 lines; references read one at a time |
| Phase files | current phase only | ~0.6K | never read all seven |
| Sub-agent work | isolated | 0 in main context | only the summary returns |
| Hooks | on events | 0 unless they output | errors only |

Auto memory (`~/.claude/projects/<project>/memory/`) is machine-local and written by Claude
Code itself; the harness relies on **repo state files** instead so that any machine, teammate or
CI run sees the same state.

## State on disk (the harness's memory)

| File | Holds | Written by |
|---|---|---|
| `harness/state/PROGRESS.md` | active project, phase, gates, next action, dated log | orchestrator at every phase change and task completion |
| `harness/state/DECISIONS.md` | ADR-lite entries (context → decision → consequence) | orchestrator / planner |
| `harness/specs/projects/<slug>/tasks.md` | the queue; `[ ] [~] [x] [!]` | orchestrator / implementer |
| `harness/feedback/LESSONS.md` | append-only lessons; top 3 re-injected at session start | `/retro` |
| `harness/state/audit.jsonl` | every Bash command and guard decision (gitignored) | hooks |
| `harness/state/last-test-output.log` | full output of the last test run | `filter-test-output.sh` |
| `harness/state/compact-snapshot.md` | branch, modified files, phase at compaction time | `pre-compact.sh` |
| `.claude/agent-memory/<agent>/` | per-sub-agent persistent notes (`memory: project`, gitignored) | retro only — critic and security-reviewer stay memoryless (fresh context, read-only) |

Rule: if a fact must survive a `/clear`, a crash or a hand-over, it goes in a file, not in a
message. Write state **before** starting a risky step, not after.

## Session hygiene

- `/clear` between unrelated tasks; `/compact <focus>` when the current task is long and the
  history matters. The compaction instructions in `AGENTS.md` keep the phase, modified files,
  pending confirmations and test commands.
- After two failed corrections on the same issue: `/clear`, re-read `PROGRESS.md` and the task,
  restart with a sharper prompt (`HALLUCINATION-PROTOCOL.md` §3.7).
- Use `/btw` for side questions that must not enter history; `/context` to audit what is loaded;
  `/usage` to see attribution by skill/sub-agent.
- Large reads go to sub-agents (`Explore`, `researcher`) that return line references, not files.
- Never paste whole logs, diffs or JSON into the conversation; filter first (`OUTPUT-VALIDATION.md`).

## Sub-agent context contract

Sub-agents start fresh: they see AGENTS.md, git status, preloaded skills and the dispatch prompt —
nothing else. The dispatch prompt must therefore carry: the task block, file paths, done criteria,
the role skill to load, the output contract and the model tier. They return ≤ 40 lines.

## Long-running work

For multi-session projects follow the initializer/coder pattern: the first session sets up
`PROGRESS.md`, `tasks.md` and an `init.sh` (how to run and test the project); every later session
starts by reading `PROGRESS.md`, running `init.sh` and the smoke test, picking the next task, and
ends with the environment clean and the log updated (Constitution Art. VII).

## Memory anti-patterns

- Re-explaining the project in chat instead of pointing at `spec.md`.
- Loading three role skills "to be safe".
- Keeping a 2,000-line AGENTS.md; move it to skills and path-scoped rules.
- Trusting the conversation history as the record of what was done — `git log` and `PROGRESS.md` are.

# Phase 5 — Development

Goal: execute `tasks.md` one task at a time, each one verified and committed, with the plan as
the source of truth and the environment always mergeable (Constitution Art. VII).

## Loop per task

1. Pick the next task whose dependencies are done (`- [ ]` in `tasks.md`). Mark it `- [~]`
   (in progress) and set `PROGRESS.md: next` to its id. WIP = 1.
2. Dispatch `implementer` with: the task block (id, description, done criteria, verification
   command), the role skill to load (`read_file` tool on the skill's `SKILL.md`), the files it may touch, the relevant
   conventions (`.agents/rules/` load automatically by path), the model tier from `tasks.md` passed
   as `model`, and the task's `effort:` stated in the prompt (the Agent tool has no effort
   parameter; the sub-agent's frontmatter default applies otherwise). With several repositories,
   state the task's `repo:` as the working directory. Ask for the output format: files changed · commands run with results ·
   open questions · evidence for done criteria.
3. Read the summary. The implementer never signs off on its own task: re-run the task's
   `verify:` command yourself and read the output (criticality low and medium — at low, when it cannot run cheaply, spot-check one claim instead
   and say so), or dispatch
   `tester` to re-run it (high and critical). When the command cannot run here (no cluster, no
   credentials), the task stays `[~]` with the reason, or is closed as *unverified* in
   *Carried over* — never `[x]` on the sub-agent's word alone (Art. I, V).
4. Commit with a conventional message (`git-workflow` skill). Mark `- [x]`, append a one-line log
   to `PROGRESS.md`. Record non-obvious choices in `DECISIONS.md`.
5. On failure: fix within the same task (max 2 attempts at the same tier, then escalate one tier,
   see `MODEL-ROUTING.md`). If the failure reveals a spec or plan error, stop, record it, and go
   back to phase 1 or 3 for an amendment instead of patching around it.
6. The contract is frozen at G3. During development a task's `done:`, `accept:` and `verify:`
   change only through an amendment: the reason in `DECISIONS.md`, the new text reviewed by the
   `critic` in contract-review mode from criticality medium. Weakening a criterion to make a task
   pass is never a fix.
7. Milestones (criticality high and critical): when the tasks of a milestone in `plan.md` §5 are
   `[x]`, run the acceptance evaluation of phase 6 (step 5) on what it delivered and fix what is
   below the quality bar before starting the next milestone.
8. Run `[P]` tasks in parallel sub-agents only when they touch disjoint files; use
   `isolation: worktree` for risky refactors.

## Sub-projects and repositories

If the plan has several repositories (IaC, application, architecture), work repository by
repository in the order the plan gives (infrastructure first when the app needs it, contracts
before consumers, migrations before code that uses them: expand → contract). Rollout configuration,
pipeline stages, rollback jobs and release gates follow `deployment.md`. Each repository gets
its own `AGENTS.md` pointer (`templates/project-scaffold/`) so nested context loads on demand.

## Gate G5

- All tasks `- [x]` with a `verify:` run that someone other than the implementer read, working tree clean, commits pushed only if the user confirmed
  the push rule in `plan.md`, `PROGRESS.md` updated. Anything not done is listed under *Carried
  over* with the reason.

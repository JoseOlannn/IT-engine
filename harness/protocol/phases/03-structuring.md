# Phase 3 — Structuring (how the project will be built)

Goal: `plan.md` (architecture, stack, repositories, environments, phases) and `tasks.md`
(ordered, sized, tiered tasks with done criteria) that an implementer can execute one task at a time.

## Steps

1. Load `deploy-advisor` when the project has deployable components and their platform or release
   strategy is not fixed by the spec or the existing system; it runs its discovery questions and
   writes `deployment.md` (its prerequisite tasks in §9, drills in §8, identities in §12) and returns
   the "Compute / hosting" row and the §7 summary for `plan.md` (the planner writes them in step 2). Then load `stack-advisor` and `repo-strategy` only if the
   rest of the stack or the repository layout is not fixed by the spec or the existing codebase. Load the dominant role skill (for example
   `role-solutions-architect` for cloud work, `role-data-engineer` for pipelines).
2. Dispatch `planner` with `spec.md`, the validation report, `deployment.md` and the stack and
   repository decisions already taken, and the templates `TEMPLATE-plan.md` / `TEMPLATE-tasks.md`
   (absolute paths from the harness root). Tell it: import `deployment.md` §9 as tasks and §1 into
   `plan.md` §7; do not run the advisors again. It returns both files written to the project
   folder plus a 10-line summary. Sub-agents receive none of the session-start context: pass the
   Constitution, templates and method files as absolute paths from the harness root (plugin mode:
   the plugin directory).
3. Review the plan against the Constitution gates in the template (simplicity, anti-abstraction,
   integration-first testing, cost). Every failed gate needs a justification under *Complexity
   tracking*.
4. Check `tasks.md`: each task has an id, a role skill, a model tier (T0–T3 from
   `harness/models/routing.yaml`), an effort hint, a size (S ≤ 1h, M ≤ half day, L = split it),
   dependencies, the contract (`done:`, `accept:`, `verify:`) and, with several repositories, the
   `repo:` it runs in. No L tasks (split them).
   Independent tasks are marked `[P]` (parallelizable).
5. **Contract review** (criticality medium and above; skip for low and say so). Before any code
   exists, the side that will judge the work agrees on what "done" means. Dispatch `critic` in
   *contract review* mode with `spec.md` and `tasks.md` only — not your reasoning. It answers, per
   requirement and per task: is every FR/SC covered by an `accept:` line; can each `verify:`
   command fail (which input or missing piece makes it fail); does the criterion test the
   behaviour or only that code exists. Apply its changes to `tasks.md` and repeat once if the
   verdict is CHANGES REQUIRED; a second CHANGES REQUIRED goes to the user with the open items.
   High and critical: repeat this review at each milestone in `plan.md` §5 when the tasks for the
   next milestone are refined; critical: show the agreed contract to the user at G3.
6. Decide repository layout (single repo, split IaC / app / architecture, or existing repos) and
   the git model (`harness/repos/GIT-WORKFLOW.md`). Record it in `plan.md`.
7. Present the plan summary and the first 5 tasks; ask for G3 confirmation. If the user does not
   answer, state the default (proceed with the plan as written) and continue.

## Gate G3

- `plan.md` and `tasks.md` exist, constitution gates are ticked or justified, every task has a
  tier and its contract, and the user confirmed or the default was stated. From criticality
  medium: the contract review returned AGREED, or the user accepted its open items (verdict
  quoted in `PROGRESS.md`, accepted items in `DECISIONS.md`), and `plan.md` §6 states the quality
  bar.

## Model routing in this phase

Tier assignment happens **here, once**, as a lookup in `routing.yaml` while the tasks are being
written. No per-task classification call is made later; dispatch just reads the tier from
`tasks.md`. Escalation rules live in `harness/models/MODEL-ROUTING.md`.

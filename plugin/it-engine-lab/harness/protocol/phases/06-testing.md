# Phase 6 — Test and validation

Goal: prove the system works as specified, with depth proportional to complexity and criticality,
and fix what is found before anything is handed over.

## Steps

1. Load `testing-strategy`. Classify each module/component: **quick** (syntax, lint, dry-run,
   smoke), **unit** (logic with edge cases), **deep** (integration, contract, end-to-end, load,
   chaos) — the skill's matrix decides by criticality × complexity. Write `test-plan.md` from
   `TEMPLATE-test-plan.md` and show it before running the expensive parts.
2. Dispatch `tester` per component with the test plan rows, the commands to run and the
   expected results. The tester writes missing tests (unit first), runs everything, and returns a
   results table with failures and their evidence (log path, assertion, diff).
3. Dispatch `security-reviewer` for anything that touches IAM, networking, secrets, public
   endpoints, dependencies, containers or IaC (checkov/tfsec/trivy/hadolint/semgrep where
   available, plus a manual checklist). Findings are rated critical/high/medium/low.
4. Dispatch `critic` for the diff-vs-plan review with the `req:` mapping from `tasks.md` (which
   task covers which FR/SC): every requirement implemented, listed edge cases tested, nothing
   outside scope changed. Ask it to report gaps that affect correctness or the
   stated requirements only.
5. **Acceptance evaluation** (criticality medium and above; high and critical also at each
   milestone of `plan.md` §5). Dispatch `evaluator` — pass `model: opus` for high and critical —
   with absolute paths to `spec.md`, `tasks.md`, `plan.md`, `EVALUATION-RUBRIC.md`, the command
   that starts the system and the base commit of the work (so it can read the diff for criterion 4). Do **not** pass the implementer's summaries or your own assessment. It
   exercises the running system against every `accept:` line and returns one verdict per rubric
   criterion (`PASS` / `FAIL` / `UNKNOWN`) with evidence. Copy the verdict table and the defects
   into `test-plan.md` → *Acceptance evaluation*. Then run `git status --porcelain`: the only
   changes an evaluation may leave are under `acceptance/` (commit them). Anything else was not
   its to touch — restore it and discard that evaluation (hooks block the ordinary routes; this
   check catches the rest).
   The tester proves the code; the evaluator proves the behaviour — neither replaces the other.
6. Release checks (criticality high/critical): in staging, deploy with the production strategy,
   trigger an abort, and run the rollback drill from `deployment.md` §8 (copy its rollback targets into
   rows 7–8 of `test-plan.md`); record timings against the target.
7. Fix loop: for each failure, critical/high finding or criterion below the quality bar, open a
   fix task (same tier rules as phase 5), fix, re-run **the same check** — an evaluator defect is
   re-checked by the evaluator, never closed by the implementer — and record the before/after
   evidence. Medium/low findings from the tester, the security review and the critic go to `plan.md` →
   *Deferred* with the user's agreement; evaluator defects are deferred only where the quality
   bar allows it (criticality medium, criteria 3 and 4, low severity).
8. Efficiency pass for code that will run at scale (pipelines, hot paths, infra cost): measure
   (profile, explain plan, cost estimate) before optimizing; record numbers in the test report.

## Gate G6

- `test-plan.md` has a result for every row; all required checks green; no open critical or high
  findings; coverage of core modules at or above the threshold in `plan.md`; from criticality
  medium, every rubric criterion meets the quality bar in `plan.md` §6 (no averaging: one
  criterion below its bar keeps the gate closed; the bar itself says which `FAIL` or `UNKNOWN` it
  tolerates, and above medium it tolerates none); at critical the user has read the evaluation
  report; evidence attached (log paths
  under `harness/state/` or CI run URLs).

## Verification is evidence

"Tests pass" is not a sentence the harness accepts without the command and its output (or the CI
URL). When a check cannot run (no cluster, no credentials), say so in the report and mark the row
`not run — <reason>`; never mark it passed.

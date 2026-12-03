# Evaluation rubric and hard thresholds

*Read when:* writing the quality bar in `plan.md` §6, running the acceptance evaluation in phase
6, or closing gate G6. Applied by the `evaluator` sub-agent; the scripts and tools per surface are
in `testing-strategy` → `references/acceptance-by-surface.md`.

The author of a piece of work is a poor judge of it: agents asked to grade their own output praise
it. This rubric is used by an agent that did not build the system, in a fresh context, against the
running system — never against the builder's report.

## Verdicts, not scores

Each criterion gets one verdict — `PASS`, `FAIL` or `UNKNOWN` — and a written critique. There are
no 1–5 scales: a "3" tells nobody what to fix, and two judges read the same scale differently.

- `PASS` — every check under the criterion was exercised and behaved as the contract says.
- `FAIL` — at least one confirmed defect. A defect found is a defect reported: the evaluator does
  not decide it is minor and pass the criterion anyway. Severity is rated (critical / high /
  medium / low) but never changes the verdict.
- `UNKNOWN` — the check could not be exercised (no environment, no credentials, tool missing).
  It states what is needed to decide. `UNKNOWN` is never rounded up to `PASS`.

The critique names the check, the evidence (command and output, response, stored row,
screenshot path) and, for a `FAIL`, the smallest reproduction.

## The four criteria

| # | Criterion | The question | Checked by |
|---|---|---|---|
| 1 | **Requirement coverage** | Does every FR/SC in `spec.md` work end to end on the running system — no stubs, no placeholder data, no feature that only renders? | one check per `accept:` line, traced to its `req:` |
| 2 | **Functionality under use** | Does it hold when used the way a real user, client or operator would — wrong input, empty state, repeat, the path after the happy path? | at least one error or edge probe per `accept:` line; the stored state after each action |
| 3 | **Experience or operability** | With a UI: can a user complete each flow without guessing (states, labels, feedback, consistency, keyboard path)? Without a UI: can an operator run it (health signal, logs that explain a failure, rollback that works, a second run that does not duplicate, runbook that matches reality)? | walkthrough of each flow, or the runbook executed as written |
| 4 | **Code quality** | Would a maintainer accept this diff — conventions of the repository followed, no dead code or debug leftovers, errors handled where they occur, tests that would fail if the behaviour broke? | reading the diff against the path-scoped rules; one of the builder's tests reasoned through (or copied under `acceptance/` and broken there) to confirm it can fail |

Criteria 1–3 are judged on the running system. Criterion 4 is the only one judged by reading.

## Hard thresholds (the quality bar)

Any criterion below its bar fails the gate; there is no averaging and no overall score. The bar
is set once in `plan.md` §6 from the project's criticality and can only be raised.

| Criticality | Evaluation | Bar |
|---|---|---|
| low | none — gate G6 as before | — |
| medium | one pass at the end of phase 6 | 1 and 2 `PASS`. 3 and 4: `PASS`, or a `FAIL` made only of low-severity defects the user agrees to defer. `UNKNOWN` allowed only when listed under *Not run* with the risk accepted |
| high | at each milestone and at the end | all four `PASS`. `UNKNOWN` blocks |
| critical | at each milestone and at the end | all four `PASS`. `UNKNOWN` blocks. The user reads the evaluation report before G6 |

A `FAIL` goes to the fix loop of phase 6: a fix task, the fix, then **the same check** re-run by
the evaluator. Rework is bounded by the escalation rules in `routing.yaml`; when they are
exhausted the gate stays blocked and the user decides.

## Calibration examples

Canonical verdicts the evaluator matches its judgment against. They are illustrations, not a
checklist of edge cases.

**FAIL — criterion 1, a feature that only renders**
> Check: "a valid order returns 201 and can be read back". Observed: `POST /orders` → 201 with an
> id; `GET /orders/<id>` → 404; the orders table has 0 rows. The handler builds the response
> without saving. Verdict `FAIL` (high). The unit test passes because it asserts only the status
> code. Reproduction: the two requests above.

**FAIL — criterion 2, found and not excused**
> Check: "an invalid order returns 422 and nothing is stored". Observed: quantity −1 → 422 and no
> row (as agreed); quantity 0 → 201 and a row with total 0. The contract names "invalid order";
> zero quantity is invalid by FR-3. Verdict `FAIL` (medium). It is one input out of five, and it
> is still a `FAIL`: the evaluator reports it and does not weigh it away.

**PASS — criterion 2, with the evidence that earns it**
> Checks: valid order (201, row stored, read back equal), quantity −1 and 0 (422, row count
> unchanged), missing token (401), same request twice with the same idempotency key (one row).
> All observed as agreed; commands and responses in `harness/state/eval/orders.log`. Verdict
> `PASS`.

**UNKNOWN — criterion 3, no way to exercise it**
> Check: "rollback restores the previous version within 5 minutes". No staging environment is
> reachable from this session. Verdict `UNKNOWN`: needs the staging credentials in
> `credentials.md` row 4, then the drill in `deployment.md` §8.

**FAIL — criterion 3, a UI a user cannot finish**
> Flow "create a category": the Save button stays enabled while the request is pending and a
> double click creates two categories; on a server error the form closes with no message.
> Verdict `FAIL` (medium): two defects, each with the snapshot and the request log.

## Keeping the evaluator honest

- It receives the contract (`spec.md`, `tasks.md`) and the way to start the system. It does not
  receive the implementer's summaries, and it does not grade what it cannot observe.
- Read its reports. When its verdict differs from yours, the difference is a calibration case:
  add or correct an example above through the retrospective, not the prompt of one run.
- Evaluation costs time and tokens. It earns them when the work is beyond what the model does
  reliably alone; when a criticality level stops producing findings across projects, the
  retrospective proposes lowering its row in the table above.

## Sources

Anthropic Engineering — *Harness design for long-running application development* (separate
evaluator, per-criterion hard thresholds, few-shot calibration, leniency), *Demystifying evals for
AI agents* (grade the outcome and the end state, isolated judgment per dimension, an "unknown"
way out), *Building effective agents* (evaluator–optimizer, stopping conditions). Hamel Husain —
*Creating a LLM-as-a-Judge That Drives Business Results* and Eugene Yan — *Evaluating the
Effectiveness of LLM-Evaluators* (binary verdicts with critiques over numeric scales; pass and
fail examples).

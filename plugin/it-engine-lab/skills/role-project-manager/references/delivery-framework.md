# Delivery framework (kanban, DoR/DoD, task breakdown)

A Kanban delivery workflow proven on real product teams, generalized.

## Flow
```
BACKLOG → READY → IN PROGRESS → IN REVIEW → MERGED → DONE
 (idea)   (DoR ✅)   (WIP=1)      (PR open)   (main)   (deployed/verified)
```
WIP rule: one item in progress per work stream. Blocked → back to READY with `blocked:<reason>`;
do not start a second item to hide the block.

## Definition of Ready
1. Mapped to an objective/milestone (and a spec requirement when the harness protocol is used).
2. Acceptance criteria explicit (Given/When/Then or a verifiable list).
3. Scope bounded: estimated diff ≤ 400 net lines or ≤ 1 day; larger → split.
4. Dependencies resolved or mockable.
5. Data/infra impact declared (migration? backfill? IAM? cost?).

## Definition of Done
1. Merged to `main` via PR with at least one human approval.
2. Pipeline green end to end, including security stages.
3. Tests: coverage not reduced; new behaviour has unit tests + ≥ 1 integration test.
4. Migrations/infra changes applied in non-prod without manual intervention.
5. Documentation updated (README for setup, docs/ for architecture, runbook for operations).
6. Feature flag or rollback plan documented for operationally risky changes.

## Task breakdown format (before touching code)
```
## Task breakdown
Mapping: milestone X · requirement FR-n
Impact: <components | endpoints | migration yes/no | infra | cost>
Subtasks (ordered, each = one atomic commit):
  1. [model]     …
  2. [migration] …
  3. [api/admin] …
  4. [tests]     …
  5. [docs]      …
Risks / assumptions: <short list; 0 if none>
Blocking question (one, only if it exists): …
```
If there is no blocking question, proceed — do not ask permission to start.

## Milestone gates
No work from milestone N+1 before milestone N meets its exit gate; features crossing milestones
are split. Gates are evidence-based (demo, test report, deployed environment).

## Estimation
Three-point (optimistic / likely / pessimistic) per task; roll up with a buffer proportional to
uncertainty (10–30 %); record actuals in the tracker; recalibrate monthly.

## Status report template (one page)
```
# <Project> — status — <date>
Health: green/amber/red (why)
Done since last report · Next (dated) · Blocked (owner, needed by) · Decisions needed ·
Risks (top 3 with trend) · Metrics (scope burn, budget, quality: failed pipelines, incidents)
```

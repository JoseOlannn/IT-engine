# Test plan — <project name>

Slug: `<slug>` · Phase 6 · Depth matrix from `testing-strategy` (criticality × complexity).

## Depth per component

| Component | Criticality | Complexity | Depth (quick / unit / deep) | Why |
|---|---|---|---|---|

## Checks

| # | Component | Type | Command / procedure | Expected | Result | Evidence (log path / CI URL) |
|---|---|---|---|---|---|---|
| 1 | infra | quick | `terraform validate && terraform plan -out=tfplan` | no changes outside the planned set | | `harness/state/last-test-output.log` |
| 2 | api | unit | `pytest -q --cov=app` | all pass, cov ≥ 80 % core | | |
| 3 | api | deep | contract tests against `contracts/*.yaml` | 100 % contract pass | | |
| 4 | k8s | quick | `kubectl apply --dry-run=server -f k8s/` | accepted | | |
| 5 | security | deep | `trivy fs . && checkov -d infra/` | no critical/high | | |
| 6 | load | deep | `k6 run load-tests/ramp.js` (non-prod) | p95 < NNN ms, 0 errors | | |
| 7 | release | deep | staging: deploy with the production strategy, trigger an abort | traffic back on the old version within the target | | |
| 8 | release | deep | staging: rollback drill (`deployment.md` §8) | service restored within the target, timestamps recorded | | |

## Acceptance evaluation (criticality medium and above — `evaluator`, on the running system)

Evaluated: commit `<sha>` · started with `<command>` · scripts: `acceptance/` · logs: `harness/state/eval/`

| # | Criterion | Bar (`plan.md` §6) | Verdict | Checks run | Evidence |
|---|---|---|---|---|---|
| 1 | Requirement coverage | PASS | | | |
| 2 | Functionality under use | PASS | | | |
| 3 | Experience or operability | as in `plan.md` §6 | | | |
| 4 | Code quality | as in `plan.md` §6 | | | |

Defects go to *Findings and fixes* with the criterion number; each is re-checked by the evaluator.

## Findings and fixes

| # | Severity | Finding | Fix task | Re-check result |
|---|---|---|---|---|

## Not run

| Check | Reason | Risk accepted by |
|---|---|---|

## Efficiency measurements (when applicable)

| Metric | Before | After | Method |
|---|---|---|---|

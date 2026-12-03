# Deployment design — <project name>

Slug: `<slug>` · Version: vN · Status: proposed | accepted | amended · Confidence: high | medium | low
Last evaluated: YYYY-MM-DD · Written by `deploy-advisor` (phase 3) · Plan: `plan.md` §3 and §7

> Decided per component. Every value carries its source: `[user]` `[spec]` `[repo:path:line]`
> `[infra:command]` `[docs:URL]` `[assumed]`. Platform facts that change are verified with a URL.

## 1. Summary

| Component | Workload | Platform | Mechanism | Strategy (prod / non-prod) | Data plan | Rollback (target) | Why |
|---|---|---|---|---|---|---|---|

## 2. Fact sheet

| Block | Factor | Value | Source | Decisive? |
|---|---|---|---|---|

## 3. Assumptions

- … `[assumed]` — default for criticality <x>; confirm with: …

## 4. Candidates and scores (contested components only)

| Component | Option | Blast radius | Rollback | Cost | Complexity | Native | Team | Compliance | Weighted |
|---|---|---|---|---|---|---|---|---|---|

Filters applied (F1–F10) and why each excluded option was dropped: …

## 5. Environments and promotion

| Environment | Strategy | Gate to promote | Approver |
|---|---|---|---|
| dev | | automatic | — |
| staging | production strategy, rehearsed once | tests green + rollback rehearsed | |
| production | | manual from criticality high | |

## 6. Release gates and metrics

| Component | Promote when | Abort when | Bake time | Where measured |
|---|---|---|---|---|

## 7. Data and state plan

Schema changes (expand → migrate → contract), backfills, sessions, caches, queues, scheduled jobs.

## 8. Rollback and roll-forward

| Component | Rollback method | Target time | Rehearsed (date, evidence) | When roll-forward instead |
|---|---|---|---|---|

## 9. Prerequisites (tasks)

| Task id | Prerequisite | Why (filter or gate it unblocks) |
|---|---|---|

## 10. Extra cost

| Item | Estimate / month | Assumptions |
|---|---|---|

## 11. Critical actions in this design

Commands that change production (deploy, traffic switch, promote, abort, rollback); each asks for
confirmation.

## 12. Identities and access

Deployment identities (OIDC roles, service principals, kube contexts) — names only; copied to
`credentials.md` in phase 4.

## 13. Re-evaluate when

- Traffic × 10 · a new region · an incident caused by a release · a platform team appears · …

## 14. Links

ADRs · runbook sections (deploy / promote / abort / rollback) · `test-plan.md` rows

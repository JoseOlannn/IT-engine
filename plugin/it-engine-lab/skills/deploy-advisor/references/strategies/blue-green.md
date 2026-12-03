# Blue/green

## What it is

Two complete environments: **blue** serves users, **green** gets the new version. After green passes its
checks, traffic switches to it in one step; blue stays idle as the instant way back.

## Use it when / avoid it when

- **Use** when the revert target is minutes or less, traffic is too low for a meaningful canary (F3), or
  two versions cannot share traffic but can share data (F1 with an atomic switch).
- **Avoid** when doubling capacity breaks the cost ceiling on always-on compute (F6), when the change is
  mostly data (the database is shared — the code switch alone does not undo a migration), or when the
  team cannot afford two environments' worth of configuration drift.

## Prerequisites

- A switch point: load balancer target groups, DNS weights, PaaS slots/revisions, Kubernetes Service
  selector or a rollout controller.
- Data compatible with both versions during the switch (`data-and-state.md`: expand first).
- Green warmed (caches, connection pools, autoscaling minimum) and tested with production
  configuration before it receives traffic.

## Cost shape

Double capacity for the duration of the release (minutes to hours); near zero extra on serverless
versions and PaaS slots that bill by usage. Shorten the idle window once confidence exists.

## Rollback

Switch traffic back to blue — seconds to a few minutes, the fastest of all strategies. Only valid while
blue is still running and the data stays compatible; after blue is torn down, rollback means a redeploy.

## On each platform

| Platform family | Mechanism (details and commands in `platforms/<family>.md`) |
|---|---|
| Kubernetes | two Deployments + Service selector switch, or Argo Rollouts `blueGreen` (preview service, `autoPromotionEnabled: false`) |
| AWS | ECS blue/green deployments; ALB target-group switch; Lambda alias pointing to a new version; EC2/ASG with a second group |
| Azure | App Service deployment slots + swap (tier requirement `[verify]`); Container Apps revisions at 0 % → 100 %; VMSS pair behind a load balancer |
| GCP | Cloud Run revision with a tag, then 100 % traffic; App Engine versions; MIG pair behind a load balancer |
| PaaS / edge | most platforms deploy atomically and keep the previous deployment for instant rollback (promote / rollback commands) |
| VMs / on-prem | two host groups behind HAProxy/Nginx/Traefik, switch the backend weight |

## Common failures

- Green was never tested with production configuration or secrets → fails right after the switch.
- Database migrated destructively before the switch → blue cannot run anymore, rollback impossible.
- Scheduled jobs or queue consumers running in both colours at once → duplicated work.
- DNS-based switch with long TTLs → users split between colours for hours.
- Blue torn down immediately → no fast rollback when a problem appears an hour later.

## Promotion and abort gates

- Before the switch: smoke and synthetic tests on green through its private endpoint; health checks
  green; error-free warm-up.
- After the switch: bake time (default 10–30 min by criticality) watching error rate, p95/p99 latency
  and one business metric against blue's last values; abort = switch back.
- Keep blue until the bake time ends and, for high/critical, until the next business cycle (e.g. a day).

## Evidence it works

A staging run where green was promoted **and switched back** within the revert target, with the
commands, timestamps and dashboards recorded in the test report.

## Runbook skeleton

1. **Deploy** green with the promoted artifact digest; run smoke tests on its private endpoint.
2. **Promote**: switch traffic (command per platform); start the bake timer.
3. **Abort**: switch back to blue; record the reason; open an incident if users were affected.
4. **Finish**: after the bake time, scale blue down (keep the last version available for redeploy).

## Critical actions

The traffic switch, the switch back and tearing down blue are production changes: show the exact
command and the current/target state, then wait for confirmation (the critical-action hook asks).

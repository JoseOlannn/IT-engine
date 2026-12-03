# Recreate

## What it is

Stop the old version completely, then start the new one. There is a gap between the two (a maintenance
window); at no moment do two versions run side by side.

## Use it when / avoid it when

- **Use** when two versions cannot run at once and no atomic switch exists (F1), for a single stateful
  instance or singleton (F7), for dev and ephemeral environments, or when a short window is accepted.
- **Avoid** when no window and no downtime is tolerated (F2), when criticality is high or critical
  (F10), or when startup is slow enough that the window grows beyond what users accept.

## Prerequisites

- An agreed, announced window and a stakeholder who accepts the downtime.
- A maintenance or "back soon" page, or a load balancer able to return a clean 503.
- A fresh backup or snapshot of the data before the stop (`data-and-state.md`).
- Startup and readiness time measured in staging, so the window is a number, not a guess.

## Cost shape

No extra capacity. The cost is the downtime itself: lost requests, paused jobs, support load.

## Rollback

Redeploy the previous artifact by digest, which takes another full stop-and-start cycle: minutes to
tens of minutes. If a migration already ran, restoring data may dominate the time; decide rollback or
roll forward before the window opens (`data-and-state.md`).

## On each platform

| Platform family | Mechanism (details and commands in `platforms/<family>.md`) |
|---|---|
| Kubernetes | Deployment `strategy: Recreate`; StatefulSet or scale to 0 then up |
| AWS | ECS service with minimum healthy 0 %; stop and start an EC2 instance; ASG scale to 0 then up |
| Azure | App Service stop, deploy, start; VM deallocate, update, start; Container Apps single-revision mode |
| GCP | Compute Engine instance stop, update, start; MIG recreate update policy |
| PaaS / edge | usually not needed: platforms deploy atomically; use only for services that must be single-instance |
| VMs / on-prem | stop service, replace package or image, start; Ansible without `serial`; systemd restart |

## Common failures

- The window overruns because startup, migrations or cache warm-up were never timed.
- The new version fails to start and there is no fast path back to the old artifact.
- Clients and queues keep sending during the gap: lost requests, retry storms, duplicated messages.
- Scheduled jobs fire in the middle of the window.
- Backup skipped, then a migration fails halfway and the data is neither old nor new.

## Promotion and abort gates

- Before the stop: backup verified, artifact digest confirmed, window announced, on-call present.
- After the start: readiness checks pass, smoke test passes, error rate and latency normal for a short
  bake time (5–15 min by criticality).
- Abort when the window budget is exhausted or readiness fails twice: redeploy the previous artifact.

## Evidence it works

A staging run that measured the real window (stop to ready) and a rollback to the previous artifact
inside the stated time, with timestamps and output recorded in the test report.

## Runbook skeleton

1. **Prepare**: announce the window, take and verify the backup, enable the maintenance page.
2. **Stop and deploy**: stop the old version, run the expand migration, start the new artifact.
3. **Verify**: readiness, smoke tests, key metrics; then remove the maintenance page.
4. **Abort**: redeploy the previous digest (and restore data only if the plan says so); record the reason.

## Critical actions

Stopping production, running migrations, restoring data and restarting after rollback are production
changes: show the exact command and the current/target state, then wait for confirmation (the
critical-action hook asks).

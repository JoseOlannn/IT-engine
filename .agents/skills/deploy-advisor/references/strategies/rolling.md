# Rolling

## What it is

Instances are replaced in batches. New instances start, pass health checks and receive traffic while
old ones drain and stop, so capacity never drops to zero. For a time both versions serve users.

## Use it when / avoid it when

- **Use** as the default for low and medium criticality, for stateless services, and for workers whose
  messages stay compatible. Cheap and natively supported almost everywhere.
- **Avoid** when two versions cannot run at once (F1), when the change is mostly data, or when a bad
  version must be gone from all users in seconds (prefer blue/green). It limits blast radius only
  loosely: the fleet shifts at the pace of the batches, not by a measured percentage.

## Prerequisites

- Backward-compatible API, schema and messages for one release (`data-and-state.md`: expand first).
- Accurate readiness checks that test the instance itself and dependencies lightly.
- Connection draining: grace period longer than the longest request; sessions kept out of the instance.
- Spare headroom for the surge, or tolerance for reduced capacity during `maxUnavailable`.
- On Kubernetes, a PodDisruptionBudget so voluntary disruptions do not stack with the rollout.

## Cost shape

Small and temporary: the surge instances (for example a fraction of the fleet) for the duration of
the rollout. Choosing zero surge costs nothing but slows the rollout and reduces capacity.

## Rollback

Roll back by rolling forward the previous artifact through the same batches: minutes, proportional to
fleet size. Automatic when failing health checks halt the rollout. Not instant, so for tight revert
targets add blue/green or flags.

## On each platform

| Platform family | Mechanism (details and commands in `platforms/<family>.md`) |
|---|---|
| Kubernetes | Deployment `RollingUpdate` with `maxSurge` / `maxUnavailable`, readiness probes, `minReadySeconds`, PDB; StatefulSet ordered update |
| AWS | ECS rolling update with deployment circuit breaker; ASG instance refresh; Elastic Beanstalk rolling |
| Azure | VMSS rolling upgrade; Container Apps multiple revisions; App Service platform deploy |
| GCP | MIG rolling update (max surge / max unavailable); GKE as Kubernetes; Cloud Run revision shift |
| PaaS / edge | platform-native rolling or atomic deploy, no setup |
| VMs / on-prem | Ansible `serial` batches with LB drain; HAProxy/Nginx backend removed, updated, re-added |

## Common failures

- Readiness checks too shallow: broken instances receive traffic. Too deep: one dependency blip halts everything.
- Missing draining: in-flight requests and websockets are cut at every batch.
- Incompatible schema or message format between old and new instances during the overlap.
- Surge exhausts quota or node capacity and pods stay pending mid-rollout.
- A slow memory leak or error that appears only at full load passes every batch.

## Promotion and abort gates

- Per batch: instances ready, error rate and p95 latency within the baseline; progress deadline set so a stuck rollout fails instead of hanging.
- Abort automatically on failed health checks or an exceeded deadline; abort manually on a business-metric drop.
- Watch the full bake time (10–30 min by criticality) after the last batch.

## Evidence it works

A staging rollout with a deliberately failing version showing the rollout halting, followed by a
rollback within the revert target; commands and timestamps in the test report.

## Runbook skeleton

1. **Deploy**: apply the new artifact digest; watch rollout status and batch health.
2. **Promote**: let batches proceed; start the bake timer after the last batch.
3. **Abort**: undo the rollout to the previous digest; record the reason.
4. **Finish**: confirm all instances run one version; close the change.

## Critical actions

Starting a production rollout and any rollback or manual pause/resume change production: show the
exact command and the current/target state, then wait for confirmation (the critical-action hook asks).

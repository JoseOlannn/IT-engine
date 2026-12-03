# Canary

## What it is

Send a small share of traffic (or a small cohort) to the new version first, observe, then increase in
steps until it serves everyone. The share is measured by **what fraction**; who receives it is a
secondary choice (see `rings-waves.md` for exposure by audience).

## Use it when / avoid it when

- **Use** for high and critical services with enough traffic for a signal, and when a bad release must
  hurt only a few users.
- **Avoid** when two versions cannot run at once (F1), when traffic is too low for a statistical
  signal (F3; use a cohort canary with human judgment or blue/green with synthetic checks), when there
  are no per-version metrics (F4; run a manual canary or add observability first), or when nothing
  can split traffic (F5; only replica-ratio canary remains, which is coarse).

## Prerequisites

- Two versions compatible on data and messages (`data-and-state.md`).
- A traffic splitter: ingress, service mesh, load balancer or cloud weighted routing.
- Metrics labelled by version: error rate, p95/p99 latency, saturation and one business metric.
- Two modes: **manual** (a person watches dashboards and promotes each step) and **progressive
  delivery** (a controller queries metrics, promotes or aborts alone). Start manual; automate once
  the metrics are trusted.

## Cost shape

Low: a few extra instances at first. Cost is mainly tooling and the time of a longer rollout.

## Rollback

Set the canary weight to 0 and remove it: seconds to a minute, as only the exposed share is affected.
Data changes are not undone by it (`data-and-state.md`).

## On each platform

| Platform family | Mechanism (details and commands in `platforms/<family>.md`) |
|---|---|
| Kubernetes | Argo Rollouts `canary` steps with analysis, or Flagger with a mesh or ingress; ingress canary annotations; Gateway API weights |
| AWS | ALB weighted target groups; Lambda alias weights; ECS with CodeDeploy canary configurations; Route 53 weighted records |
| Azure | Container Apps revision traffic weights; App Service slot traffic routing (tier requirement `[verify]`); Front Door or Traffic Manager weights |
| GCP | Cloud Run traffic split by revision; App Engine traffic splitting; load balancer weighted backends |
| PaaS / edge | platform rolling releases or edge weighted routing where offered `[verify]`; otherwise flags |
| VMs / on-prem | manual (LB weights): one canary host in HAProxy/Nginx with a small weight |

## Common failures

- Share too small or too short: no signal, a bad version is promoted by silence.
- Metrics aggregated across versions, so the canary's errors vanish in the average.
- Sticky sessions or caches send the same users to the canary on every request, or never.
- Analysis query returns no data and is treated as success.
- Steps promoted faster than the slowest failure mode shows up (memory growth, nightly jobs).

## Promotion and abort gates

- Example steps: 1–5 % → 25 % → 50 % → 100 %, each with a bake time (10–30 min or longer by
  criticality) and enough requests for the metric to be meaningful.
- Promote only when canary error rate and latency stay within a tolerance of the stable version and
  the business metric does not drop.
- Abort automatically (progressive delivery) or manually when any gate fails, or when data is missing.

## Evidence it works

A staging canary where a deliberately bad version was **auto-aborted** (or manually aborted) at the first
step, and a good version promoted through all steps, with analysis output and timestamps recorded.

## Runbook skeleton

1. **Deploy** the canary at the first weight; confirm per-version metrics are flowing.
2. **Promote** step by step after each gate; start each bake timer.
3. **Abort**: weight to 0 and remove the canary; record the reason and the metric that failed.
4. **Finish**: 100 %, retire the old version after the bake time.

## Critical actions

Every weight increase in production, full promotion and abort or rollback are production changes: show
the exact command and the current/target weights, then wait for confirmation (the critical-action hook asks).

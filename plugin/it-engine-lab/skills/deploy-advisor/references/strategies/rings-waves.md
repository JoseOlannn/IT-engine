# Rings and waves

## What it is

Exposure grows by **audience**, not by percentage: internal staff, then beta users, then a first
region, tenant group or cell, then everyone. Each ring has its own promotion gate and bake time.

**Versus canary**: canary asks **what share** of traffic; rings ask **which users**. Rings are deterministic and
explainable ("tenant A is on the new version"), support contracts and time zones, and often combine
with a canary inside each ring. Rings usually need a routing key (tenant, region, cell id, cohort).

## Use it when / avoid it when

- **Use** for critical or multi-region systems, B2B products with tenants, cell-based architectures,
  and fleets (devices, desktop apps) where cohorts are natural.
- **Avoid** when two versions cannot run at once (F1), when there is only one region, tenant or user
  group (nothing to ring), or when low traffic in early rings gives no signal (F3): rely on internal
  dogfooding and human judgment there.

## Prerequisites

- A stable routing key and a place to store ring membership (flag, config, or a cell router).
- Per-ring metrics (F4) so one ring's health is not hidden by the rest.
- Compatible data across versions, including shared global services (`data-and-state.md`).
- Defined ring order, owner per ring and a stop rule between rings (F9, F10 for critical).

## Cost shape

Moderate: several slices run two versions for a long time, and cells or regions multiply
infrastructure. The rollout is longer (hours to days), which is a schedule cost.

## Rollback

Move the affected ring back to the previous version or flag state: seconds to minutes if
membership is configuration; further rings simply do not start. Data written by the new version
stays (`data-and-state.md`).

## On each platform

| Platform family | Mechanism (details and commands in `platforms/<family>.md`) |
|---|---|
| Kubernetes | one cluster or namespace per ring/cell with GitOps (Argo CD ApplicationSet, Flux) promoting in order; header-based routing |
| AWS | one account/region/stack per ring, pipeline waves (CodePipeline stages, CloudFormation StackSets); Route 53 or Global Accelerator by region |
| Azure | one deployment per region in pipeline stages; Front Door or Traffic Manager routing by region; deployment rings in Azure DevOps |
| GCP | one project/region per ring in Cloud Deploy targets; global load balancer routing by region |
| PaaS / edge | edge rules or flags keyed by tenant/country; otherwise separate projects per ring |
| VMs / on-prem | manual (LB weights and host groups): site-by-site or host-group waves with Ansible inventories |
| Mobile stores | staged rollout by percentage, internal and beta tracks; countries in waves |

## Common failures

- Early rings too unlike production (no real data, different config), so they prove nothing.
- Ring membership drifts: tenants moved by hand, no record of who is where.
- A shared dependency (global database, auth) breaks every ring at once.
- No stop rule: the pipeline advances to the next ring while an incident is open.
- Rings that stay mixed for weeks, so version sprawl complicates support.

## Promotion and abort gates

- Promote to the next ring only after its bake time (for later rings, a full business cycle), a
  clean error budget and per-ring metrics within tolerance.
- Abort when a ring's gate fails or an incident opens anywhere; hold all later rings.
- Manual approval before the first external ring and before "all".

## Evidence it works

A staging or production-like run through at least two rings where one ring was reverted while the next
had not started, with membership records, metrics and timestamps.

## Runbook skeleton

1. **Deploy** to ring 0 (internal); verify the gate.
2. **Promote** ring by ring; record membership and bake times.
3. **Abort**: revert the current ring, freeze later rings, open an incident if users were affected.
4. **Finish**: all rings on one version; clean up per-ring overrides.

## Critical actions

Starting any ring in production, moving tenants between rings and rolling a ring back are production
changes: show the exact command and the ring affected, then wait for confirmation (the
critical-action hook asks).

# Decision matrix — filters, scores, starting points

Decide **per deployable component** (and per environment when they differ). Run the three axes together:
platform (where it runs), mechanism (how the artifact arrives), release strategy (how users get it).

## 1. Hard filters (apply before scoring)

| # | Condition (from the fact sheet) | Effect |
|---|---|---|
| F1 | two versions cannot run at once | exclude rolling, canary, A/B, rings; allow recreate (with a window) or blue/green with an atomic switch — or add a prerequisite task that makes versions compatible (expand/contract) |
| F2 | no window and no downtime tolerated | exclude recreate |
| F3 | traffic too low for a statistical signal | exclude %-canary with automated analysis → blue/green + synthetic checks, or canary by cohort (internal users) with human judgment |
| F4 | no per-version metrics | exclude automated analysis → manual canary, or a prior observability task |
| F5 | platform cannot split traffic and no LB/mesh in front | canary only by replica ratio (coarse) or excluded |
| F6 | cost ceiling cannot absorb double capacity | blue/green only where it is cheap (serverless versions, PaaS slots) |
| F7 | single stateful instance (legacy VM, singleton) | recreate, or blue/green with data replication |
| F8 | clients you don't control (mobile, public API) | backend stays N-1 compatible; mobile → staged store rollout + forced-update policy |
| F9 | compliance requires approval or segregation of duties | manual production gate, whatever the strategy |
| F10 | criticality critical | rollback meets its target and is rehearsed; no single-step big-bang |

## 2. Scores (1–5 per option, then weighted)

| Dimension | low | medium | high | critical |
|---|---|---|---|---|
| Blast-radius reduction | 1 | 2 | 3 | 3 |
| Rollback speed | 1 | 2 | 3 | 3 |
| Extra cost (inverse: 5 = none) | 3 | 2 | 1 | 1 |
| Operational complexity (inverse) | 3 | 2 | 1 | 1 |
| Native platform support | 2 | 2 | 2 | 1 |
| Team familiarity | 2 | 2 | 1 | 1 |
| Compliance fit | 1 | 1 | 2 | 3 |

Weighted total = Σ score × weight. Show the table for contested components only.
Ties: prefer what the team already operates ("boring wins"), then the cheaper option, then fewer tools
(Constitution Art. VIII).

## 3. Starting points by criticality (adjusted by filters and scores)

| Criticality | Platform | Mechanism | Strategy | Rollback |
|---|---|---|---|---|
| low | the simplest that fits: PaaS, serverless or one VM | CI push or the platform's git integration | platform-native rolling (recreate on a single VM) | redeploy the previous tag |
| medium | managed containers or serverless; K8s only if the org already runs it | CI push; promote the same artifact by digest | rolling with health checks and automatic rollback; flags for risky features | automatic on failed health checks |
| high | as medium; K8s when ≥ 2 of {many services, autoscaling, rollout control, platform team} | CI push or GitOps | blue/green or canary with manual promotion (F3 decides) | switch back in minutes, rehearsed in staging |
| critical | multi-AZ minimum, DR plan; multi-region when the spec says so | GitOps (audit trail) | progressive canary with automated analysis + rings (region/tenant) + kill-switch flags | automated abort; drills for rollback and DR |

## 4. Evolution path

Record stage 1 (what fits now) and stage 2 (what to adopt when a trigger fires). Typical triggers:
traffic × 10, a second region, an incident caused by a release, a platform team appears, a compliance
audit. Write them in `deployment.md` §13 ("Re-evaluate when").

## 5. Strategy × platform support

`N` native · `A` add-on (named) · `M` manual (LB weights, scripts) · `–` not applicable.
Details and commands: `platforms/<family>.md`.

| Strategy | Kubernetes | AWS | Azure | GCP | PaaS / edge | VMs / on-prem |
|---|---|---|---|---|---|---|
| Recreate | N | M¹ | M | – | – | M |
| Rolling | N | N (ECS) | N (VMSS) | N (MIG) | N | N (Ansible `serial`) |
| Blue/green | A (Argo Rollouts) | N (ECS) | N (slots) | N (Cloud Run) | N (promote / rollback) | N (Nomad) · M (LB switch) |
| Canary | A (Argo Rollouts, Flagger) | N (ECS) | N (slot %) | N (Cloud Run) | N (Vercel, Workers) | N (Nomad) · M (LB weights) |
| Rings / waves | M | M | M | M | – | N (Ansible `serial`) — mobile: store % (`vms-onprem.md`) |
| A/B | A (Flagger) | N (ALB, CloudFront) | M | N (App Engine cookie) | – | – |
| Shadow | A (Argo Rollouts, Flagger) | – | – | N (Application LB mirroring) `[verify]` | – | N (Traefik mirroring) |
| Feature flags | A² | A² | A² | A² | A² | A² |

Most common service of each family; check the family file before deciding — cells marked `[verify]` or
`(preview)` there are not settled facts. Verified 2026-10-25.
¹ ECS rolling with `minimumHealthyPercent` 0 `[verify]`. ² OpenFeature with a provider (flagd, Unleash
or SaaS); fractional bucketing changed in spec v0.9.0 — matters for A/B.

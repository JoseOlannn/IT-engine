# Shadow (traffic mirroring)

## What it is

Copy production requests to the new version, which processes them but whose responses are discarded.
Users only ever get the answer from the current version. You compare behaviour, performance and
correctness under real load with no user impact.

## Use it when / avoid it when

- **Use** for rewrites and migrations, ML models (compare predictions to the current model), search
  or pricing engines, and capacity checks of a new stack before any real traffic.
- **Avoid** when requests cause side effects the new version cannot suppress (payments, emails, writes
  to shared state), when the data is too sensitive to copy to the shadow environment, or when double
  load is unaffordable (F6). It does not replace a canary: nobody experiences the new version.

## Prerequisites

- Side-effect isolation: read-only mode or stubs for writes, email, payments, webhooks and queues;
  a separate datastore or a read-only replica; idempotent calls only.
- Same data protection as production for mirrored payloads (masking, retention, access).
- Comparison method: response diffs, metrics side by side, or prediction quality against later ground truth.
- Headroom for the added load on the shadow and on shared dependencies.

## Cost shape

Roughly double the compute for the mirrored share, plus load on shared dependencies. Mirror a
sample (for example a fraction of requests) when full copies are not needed.

## Rollback

Nothing to roll back for users: stop mirroring and remove the shadow. If the shadow wrote anywhere by
mistake, that data cleanup is the real cost, so test isolation first.

## On each platform

| Platform family | Mechanism (details and commands in `platforms/<family>.md`) |
|---|---|
| Kubernetes | service mesh mirroring (Istio, Linkerd), Envoy request mirror, Nginx ingress mirror, Gateway API request mirror filter `[verify]` |
| AWS | ALB has no native mirroring: use VPC traffic mirroring, a proxy such as Envoy, or Lambda/API duplicating calls; SageMaker shadow variants for models |
| Azure | –  (no native mirroring on the gateways) use a proxy such as Envoy or Nginx; Azure ML endpoints offer mirrored traffic `[verify]` |
| GCP | Traffic Director / Cloud Service Mesh request mirroring `[verify]`; Vertex AI for model comparison |
| PaaS / edge | edge worker that clones the request to a second origin without awaiting it |
| VMs / on-prem | Nginx `mirror` directive or HAProxy/Envoy duplicating requests to the new hosts |

## Common failures

- The shadow writes to a shared database, sends real emails or charges cards.
- Mirrored requests carry real credentials or personal data into a less protected environment.
- The shadow slows the primary path because mirroring is synchronous or shares a dependency.
- Diffs are noisy (timestamps, ids, ordering), so nobody trusts the comparison.
- Shadow load differs from production in data freshness, so results do not transfer.

## Promotion and abort gates

- Start with a small share and prove isolation (no external side effects) before widening.
- Promote to canary only when response differences are explained, error rate and latency are within
  tolerance, and for models the quality metric meets the threshold over enough requests.
- Abort mirroring if the primary path degrades, a side effect is detected, or shared dependencies saturate.

## Evidence it works

A staging run showing mirrored traffic reaching the shadow, a deliberate write attempt blocked, and the
primary latency unchanged, with captured output and dashboards in the test report.

## Runbook skeleton

1. **Isolate**: deploy the shadow with writes and external calls disabled; verify with a test request.
2. **Mirror**: enable at a small share; compare responses and metrics.
3. **Abort**: disable mirroring; check for stray side effects; record the reason.
4. **Finish**: decide on canary or fix; remove the shadow.

## Critical actions

Enabling or widening mirroring of production traffic and granting the shadow access to production data
are production changes: show the exact config and the data it will see, then wait for confirmation
(the critical-action hook asks).

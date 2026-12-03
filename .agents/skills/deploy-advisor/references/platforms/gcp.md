# GCP — deployment reference

last-verified: 2026-10-25 · Sources: official documentation — page names in parentheses, full URLs in `SOURCES.md`. `[verify]` = not confirmed in official docs or preview — confirm before relying on it.

## Deployment primitives
- Cloud Run revisions + traffic targets + tags; Cloud Run functions (same traffic model); App Engine versions + traffic splitting; managed instance groups (MIG) rolling updates; Cloud Deploy pipelines; Firebase Hosting releases and channels. GKE: see `kubernetes.md`.

## Strategy support
| Service | Recreate | Rolling | Blue/green | Canary (traffic %) | A/B or header | Shadow | Automated analysis |
|---|---|---|---|---|---|---|---|
| Cloud Run | - | - | N (tag + 0%, then 100%) | N revision % | N tag URLs (test only) | - | A Cloud Deploy canary verify jobs |
| App Engine standard | - | - | N version switch | N split by IP or cookie | N cookie `GOOGAPPUID` | - | M |
| MIG | N (replacement method) `[verify]` | N `rolling-action` | M | canary update `[verify]` | - | - | autohealing only `[verify]` |
| Cloud Deploy | - | N standard | - | N canary | - | - | A verify jobs |
| Firebase Hosting | - | - | N channel clone | - | - | - | - |

## Traffic controls
- Cloud Run: `gcloud run services update-traffic SERVICE --to-revisions REV=PCT[,REV2=PCT]`, `--to-latest`, `--to-tags TAG=PCT`, `--remove-tags TAG`. Deploy without traffic: `gcloud run deploy ... --no-traffic [--tag TAG]`. Tagged URL: `https://TAG---SERVICE-HASH.a.run.app` (lowercase tags) (docs.cloud.google.com/run/docs/rollouts-rollbacks-traffic-migration).
- Cloud Run splits persist across later deployments until you send traffic to latest. Session affinity affects splits. Service-level min instances are not allocated to tagged revisions; revision-level ones are.
- App Engine: `gcloud app services set-traffic SERVICE --splits V1=W1,V2=W2 --split-by ip|cookie`; IP splitting can drift at low traffic; cookie `GOOGAPPUID` (0-999) (appengine/docs/standard/splitting-traffic). `--migrate` not documented on the fetched page `[verify]`.
- Cloud Deploy canary for Cloud Run: `canaryDeployment.percentages: [25,50,75]` (omit 100), `runtimeConfig.cloudRun.automaticTrafficControl: true`; the service YAML must omit `traffic`; the first deploy to a runtime skips canary phases; supports services and worker pools, not jobs (deploy/docs/deployment-strategies/canary/cloud-run). GKE Gateway API, GKE service-based and custom canary have separate pages.
- MIG: `gcloud compute instance-groups managed rolling-action start-update`; flags (maxSurge, maxUnavailable, minimal action, canary target size, replacement method) and defaults `[verify]`. Proactive update type is the documented way to update existing VMs.

## Rollback
- Cloud Run: `gcloud run services update-traffic SERVICE --to-revisions REV=100`; immediate, health checks are not re-run.
- App Engine: send 100% to the prior version (no dedicated verb documented `[verify]`).
- Cloud Deploy: `gcloud deploy targets rollback TARGET --delivery-pipeline=P [--release=R] [--rollout-id=ID]` creates a new rollout from the last successful release; going further back needs `gcloud deploy releases promote --to-target` (deploy/docs/roll-back). Advance a canary: `gcloud deploy rollouts advance ROLLOUT --release=R --delivery-pipeline=P --region=REGION`.
- Firebase Hosting: console Release history, Roll back (creates a new release); not available for preview channels; CLI rollback verb `[verify]`.
- Cloud Run functions 1st to 2nd gen upgrade: REST `rollbackFunctionUpgradeTraffic`.

## Prerequisites and limits
- Cloud Run release notes 2025-2026 show no gradual-rollout entry; the rollouts page does not label GA/preview nor describe automatic stepped rollouts `[verify]`. Multi-region failover/failback GA 2026-06-29 (external-traffic version was preview from 2026-02-24).
- Cloud Deploy canary IAM: `clouddeploy.rollouts.advance|ignoreJob|cancel|retryJob`.
- Firebase preview channels expire in 7 days by default, max 30 (`--expires`); promote with `firebase hosting:clone SRC_SITE:SRC_CHANNEL TARGET_SITE:live`.

## Cost notes
- Cloud Run tagged revisions with revision-level min instances bill; remove unneeded tags. Deleting a 0%-traffic revision removes its tag.
- Cloud Deploy canary on Cloud Run adds the new revision beside the old; no separate infrastructure.

## Commands that change production
`gcloud run services update-traffic ...`, `gcloud run deploy ...` (without `--no-traffic` it takes traffic), `gcloud app services set-traffic ...`, `gcloud app deploy --promote` (flag `[verify]`); `gcloud deploy rollouts advance`, `gcloud deploy releases promote`, `gcloud deploy targets rollback`; `gcloud compute instance-groups managed rolling-action start-update|replace|restart`; `firebase deploy`, `firebase hosting:clone ... live`.
All of these ask for confirmation (critical-action policy, tested in `scripts/test-hooks.sh`).

## Verification
- Cloud Run: open the tagged URL before shifting; revision listing and `describe` commands `[verify]`, not in the fact sheet.
- Cloud Deploy: rollout state via `gcloud deploy` read verbs `[verify]`.

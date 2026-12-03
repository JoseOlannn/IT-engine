# Workload profiles — what each kind of component needs from a deployment

One project usually mixes several profiles; decide each component on its own.

| Workload | Usual platforms | Usual strategy | Watch out for |
|---|---|---|---|
| **Stateless web/API** | serverless, managed containers, K8s, PaaS | rolling → canary/blue-green as criticality rises | health checks that test dependencies lightly; connection draining; N-1 API compatibility |
| **Stateful service** (own disk, singleton, leader) | VMs, K8s StatefulSet, managed service instead | recreate in a window, ordered rolling, or blue/green with replication | F7; prefer a managed data service over running state yourself |
| **Worker / queue consumer** | containers, K8s, serverless (event-triggered) | rolling; pause consumption or drain before stopping | message schema compatibility; idempotent handlers; poison messages |
| **Scheduled job / batch** | serverless schedules, K8s CronJob, orchestrator | replace the definition; next run uses the new version | never two versions on the same schedule; a long run straddling the release |
| **Data pipeline** (DAGs, dbt, streaming) | orchestrator (Airflow, Dagster, ADF), warehouse | deploy DAG/model code atomically; backfill as a separate, reviewed step | reruns are idempotent; schema changes downstream; compare row counts and totals before/after |
| **ML model** | model endpoint (managed or containers), batch scoring | shadow first, then canary or champion/challenger; model registry versions | compare quality metrics, not only latency/errors; feature-schema compatibility; rollback = previous model version |
| **Frontend / SPA / static site** | CDN + object storage, edge/PaaS | atomic deploy of a versioned build; instant rollback by pointer switch | hashed asset names, cache invalidation, HTML never cached long; API compatibility with old tabs still open |
| **Mobile app** | Google Play / App Store | staged rollout by percentage, pause on crash spikes | users stay on old versions for months → backend N-1 (or N-k) and a forced-update path (F8) |
| **Desktop app / CLI** | release channels (stable, beta), package managers | channel promotion; auto-update with rollback | signing and notarization; old versions in the field |
| **Library / package / Helm chart** | package registry | semantic versioning, pre-releases, deprecation notices | breaking changes only on a major version |
| **Infrastructure (IaC)** | Terraform/OpenTofu, CloudFormation, Bicep | plan → review → apply per environment, same code promoted | state locking; destructive changes listed; apply is a critical action; blue/green for risky replacements |
| **Database schema** | migration tool in the pipeline | expand → migrate → contract (`data-and-state.md`) | lock time on big tables; irreversible steps |
| **Edge / IoT firmware** | OTA service | waves by cohort, automatic halt on failure rate | devices offline for weeks; bricking risk → staged with a recovery partition |

## Environments

- Non-production can use a cheaper strategy than production (recreate in dev, rolling in staging,
  canary in prod), but **staging must exercise the production strategy at least once** before the
  first production release — that run is the rollback rehearsal.
- Ephemeral preview environments per pull request when the platform offers them (PaaS, K8s
  namespaces); they never hold production data.

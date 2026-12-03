# Stack catalog and decision matrices

Read only the section you need. Facts that change (limits, prices, versions) must be verified with
official documentation before they go into a plan.

## Contents
1. Compute and orchestration
2. Containers
3. Infrastructure as code
4. Cloud services — AWS and Azure equivalents
5. Languages and runtimes
6. Data stores and analytics
7. CI/CD
8. Observability and monitoring
9. Project tracking and documentation
10. Criticality profiles

---

## 1. Compute and orchestration

Moved to `deploy-advisor` (`.agents/skills/deploy-advisor/references/platforms/INDEX.md`): the hosting
platform is decided together with the delivery mechanism and the release strategy. Pick the remaining
concerns here consistently with that choice.

## 2. Containers

| Option | Notes |
|---|---|
| Docker | default for builds (BuildKit, multi-stage, buildx multi-arch); Docker Desktop licensing in enterprises |
| Podman | rootless/daemonless; RHEL-native; `podman-compose` gaps; same OCI images |
| Buildah/Kaniko/BuildKit in CI | rootless image builds inside pipelines |
| Registries | ECR, ACR, GHCR, GitLab registry, Harbor (self-hosted with scanning) |

## 3. Infrastructure as code

| Option | Best when | Trade-offs |
|---|---|---|
| Terraform / OpenTofu | multi-cloud or any cloud, large module ecosystem, team knows HCL | state management, provider drift; OpenTofu for license concerns |
| CloudFormation | AWS-only shops standardized on it; native change sets, StackSets | verbose, slower feedback, AWS lock-in |
| AWS CDK | AWS-only, developers prefer code (TS/Python), reuse of constructs | abstraction layer over CFN; synth/diff discipline required |
| Azure Bicep | Azure-only, native what-if, ARM compatibility | Azure lock-in |
| Pulumi | code-first multi-cloud, teams fluent in TS/Go/Python | smaller community, state hosting |
| Ansible | configuration of hosts, bootstrap, legacy VMs | not for cloud resource lifecycle |

Default: Terraform. CloudFormation/CDK when the organization already standardized on them.

## 4. Cloud services — AWS and Azure equivalents

| Need | AWS | Azure | Notes |
|---|---|---|---|
| Identity | IAM (roles, OIDC federation, IRSA/Pod Identity) | Entra ID, managed identities, workload identity | never static keys in CI |
| Network | VPC, subnets, SG, NACL, Transit Gateway, PrivateLink | VNet, NSG, Private Link, Virtual WAN | private subnets for compute/data |
| Compute | (decided by `deploy-advisor` — equivalents listed in `deploy-advisor/references/platforms/aws.md` and `azure.md`) | | |
| Object storage | S3 (versioning, lifecycle, lock) | Blob Storage (versioning, immutability) | backups versioned |
| Relational DB | RDS/Aurora (PostgreSQL/MySQL), Multi-AZ | Azure Database for PostgreSQL/MySQL Flexible, SQL Database | automated backups + snapshot before prod deploys |
| NoSQL / cache | DynamoDB, ElastiCache, DocumentDB | Cosmos DB, Azure Cache for Redis | |
| Queues / events | SQS, SNS, EventBridge, Kinesis, MSK | Service Bus, Event Grid, Event Hubs | event-driven integrations need DLQs and idempotency |
| Secrets | Secrets Manager, SSM Parameter Store, KMS | Key Vault | referenced, never copied |
| Registry | ECR | ACR | scan on push |
| Observability | CloudWatch (logs/metrics/alarms), X-Ray | Azure Monitor, Log Analytics, App Insights | plus third-party below |
| Warehouse | Redshift, Athena + Glue | Synapse, Fabric | or Snowflake/BigQuery/Databricks cross-cloud |
| CDN/edge | CloudFront, WAF | Front Door, CDN, WAF | |
| Landing zone | Control Tower, Organizations, SCPs | Landing zones, Management Groups, Policy | multi-account/subscription from day one for medium+ criticality |

Well-Architected pillars (both clouds): operational excellence, security, reliability,
performance efficiency, cost optimization (+ sustainability). Use the pillar checklists in
`role-solutions-architect/references/well-architected.md`.

## 5. Languages and runtimes

| Language | Fit | Watch out |
|---|---|---|
| Python | data, automation, APIs (FastAPI/Django), scripts, ML | GIL for CPU-bound services; packaging discipline (uv/poetry) |
| Go | CLIs, operators, high-throughput services, infra tooling | fewer batteries for data/ML |
| Java/Kotlin | enterprise platforms, JVM shops, long-lived services | memory footprint in containers; startup time (use native images if needed) |
| TypeScript/Node | web frontends, BFFs, serverless handlers | type discipline; event loop blocking |
| Bash | glue under ~100 lines | anything with real data structures → Python |

One language per component; a second language needs an ADR.

## 6. Data stores and analytics

| Need | Default | Alternatives | Decision drivers |
|---|---|---|---|
| OLTP relational | PostgreSQL (RDS/Aurora/Azure Flexible) | MySQL, SQL Server (licensing) | team, extensions (PostGIS, pgvector), managed HA |
| Key-value / cache | Redis (ElastiCache/Azure Cache) | DynamoDB/Cosmos for serverless scale | access patterns, consistency |
| Analytics / warehouse | the cloud-native warehouse or Snowflake/BigQuery/Databricks | DuckDB for small local analytics | volume, concurrency, cost model (per query vs. per cluster) |
| Lakehouse | S3/ADLS + Parquet/Iceberg/Delta + Athena/Synapse/Spark | | separation of storage and compute |
| Orchestration | Airflow (MWAA/Astronomer), Dagster, Prefect; Azure Data Factory for Azure-native | cron + scripts for tiny pipelines | lineage, retries, backfills |
| Transform | dbt | SQL scripts, Spark | testing and docs built in |
| BI / dashboards | PowerBI (business users, M365 shops), Grafana (operational), Metabase/Superset (open source) | Looker, Tableau | audience, licensing, embedding |

## 7. CI/CD

| Forge | Runner | Notes |
|---|---|---|
| GitHub | GitHub Actions | OIDC to clouds, reusable workflows, environments with required reviewers |
| GitLab | GitLab CI | stages reference pipeline (`role-devops/references/ci-cd.md`), environments, protected variables |
| Azure DevOps | Azure Pipelines | gates/approvals, service connections with workload identity |
| Jenkins | self-hosted | only when already in place |
| GitOps | Argo CD / Flux | for Kubernetes deployments: desired state in git, drift detection |

## 8. Observability and monitoring

| Tool | Strength | Fit | Cost model |
|---|---|---|---|
| Grafana + Prometheus + Loki + Tempo | open, Kubernetes-native, dashboards-as-code | self-managed or Grafana Cloud; operational dashboards | infra you run or per-series/GB |
| Kibana / Elastic (ELK) | log search and analytics at scale, security analytics | already-Elastic shops, heavy log volumes | storage-heavy; sizing discipline |
| FluentD / Fluent Bit | log collection and routing (to Elastic, Loki, CloudWatch, Splunk) | any cluster/host; Fluent Bit for low footprint | free |
| Datadog | all-in-one SaaS (APM, logs, infra, synthetics), fast setup | teams that pay for less ops; multi-cloud | per host/GB/APM host — can grow fast |
| Splunk | enterprise log analytics, SIEM, compliance | regulated enterprises already on Splunk | license by ingest; expensive |
| Site24x7 | external synthetic monitoring, uptime, website/API/server monitoring | SMBs and outside-in checks, status pages | per monitor |
| CloudWatch / Azure Monitor | native metrics/logs/alarms with zero agents for managed services | cloud-native baseline | per metric/log GB |

Baseline for any production system: metrics + logs + traces, SLO-based alerts, external synthetic
check, on-call routing. Choose the vendor the organization already pays for before adding one.

## 9. Project tracking and documentation

| Tool | Fit |
|---|---|
| JIRA + Confluence | corporate delivery with workflows, permissions, audit; ADRs and runbooks are *published* there but *sourced* in the repo |
| Trello | small teams, kanban, low ceremony |
| GitHub Projects / GitLab issues | engineering-centric teams; issues next to code |
| Repo `docs/` + ADRs | always; the source of truth for architecture and operations |

## 10. Criticality profiles (defaults the planner applies)

| Criticality | Environments | HA | IaC | Tests | Monitoring | Change control |
|---|---|---|---|---|---|---|
| low | dev + prod (or single) | single AZ ok | optional but encouraged | quick + unit | basic uptime | self-approve |
| medium | dev, staging, prod | multi-AZ for data | required | unit + integration | metrics+logs+alerts | PR review |
| high | dev, qa, staging, prod | multi-AZ compute+data, backups tested | required, reviewed plans | + contract + load | + traces, SLOs, synthetics | manual production gate |
| critical | + DR region or plan | multi-region or warm standby | + policy checks, drift detection | + chaos/DR drills | + on-call, runbooks drilled | change board, CAB window |

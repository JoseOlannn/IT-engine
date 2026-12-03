# Cloud patterns — AWS and Azure

Verify limits, availability and prices in official docs before committing them to a plan.

## Landing zone and accounts
- AWS: Organizations with OUs (security, infrastructure, workloads), one account per
  environment/workload, SCPs for guardrails, centralized logging and security accounts
  (CloudTrail, Config, GuardDuty, Security Hub), IAM Identity Center for people, OIDC for CI.
- Azure: Management groups → subscriptions per environment/workload, Azure Policy for guardrails,
  Entra ID groups and PIM for people, managed identities / workload identity for workloads,
  Log Analytics workspace and Defender for Cloud centralized.

## Networking
- Hub-and-spoke (Transit Gateway / Virtual WAN or peered hub VNet) for multi-account/subscription;
  private subnets for compute and data; public only for load balancers; NAT for egress; private
  endpoints (PrivateLink / Private Link) for managed services; DNS centralized (Route 53 / Private DNS zones).
- Ingress: ALB/NLB + WAF, or Application Gateway/Front Door + WAF; TLS terminated with managed
  certificates; CDN for static content.

## Identity
- Roles per workload with least privilege; permission boundaries; no long-lived access keys;
  IRSA / EKS Pod Identity and AKS workload identity for pods; CI via OIDC federation.
- Break-glass accounts documented and monitored.

## Compute decision
Where each component runs, how it is delivered and how it is released is decided by `deploy-advisor`
(`deploy-advisor/references/platforms/INDEX.md`, `aws.md`, `azure.md`) together with the data plan and rollback.
The architect supplies the inputs (criticality, load shape, integrations, residency) and reviews the result.
| Shape of work | Typical outcome (for orientation only) |
|---|---|
| event-driven, bursty | serverless functions + managed messaging |
| steady web/API, few services | managed containers without Kubernetes |
| many services, platform team | managed Kubernetes |
| batch/data | the cloud's batch/data services (Glue, EMR, Batch · Data Factory, Synapse/Databricks, Batch) |

## Data decision
| Need | AWS | Azure |
|---|---|---|
| OLTP | Aurora/RDS PostgreSQL Multi-AZ, read replicas | Azure Database for PostgreSQL Flexible (zone-redundant HA) |
| key-value / cache | DynamoDB (on-demand), ElastiCache | Cosmos DB, Azure Cache for Redis |
| object/lake | S3 (+ lifecycle, versioning, Object Lock) | ADLS Gen2 / Blob (+ lifecycle, immutability) |
| analytics | Redshift / Athena / Lake Formation | Synapse / Fabric; or Snowflake/Databricks |
| search | OpenSearch | AI Search / Elastic |

## Messaging and integration
- Queues (SQS / Service Bus) for work; topics (SNS / Event Grid) for fan-out; streams
  (Kinesis, MSK / Event Hubs) for high-volume ordered events; always DLQ + idempotent consumers;
  schema registry for events; EventBridge / Event Grid for cross-service routing.

## Resilience and DR
| Tier | Pattern | RTO/RPO (typical) |
|---|---|---|
| backup & restore | snapshots + IaC redeploy | hours / hours |
| pilot light | data replicated, minimal compute | tens of minutes / minutes |
| warm standby | scaled-down full stack in second region | minutes / seconds-minutes |
| active-active | multi-region writes with conflict strategy | ~0 / ~0, highest cost and complexity |

Test restores on a schedule; DR drills for high/critical; document the failover runbook.

## Migration patterns
Rehost (lift-and-shift) → replatform (managed DB, containers) → refactor; strangler for apps;
database migration with DMS/Azure DMS + dual-write or CDC window + cutover with rollback;
pre-cutover checklist: data parity, performance test, DNS TTL lowered, rollback rehearsed.

## Cost estimate template
```
| Component | Service/SKU | Assumption (units, hours, GB) | Monthly estimate | Source (pricing page) |
Total · Assumptions · Savings options (reservations, spot, auto-suspend) · Budget alert threshold
```

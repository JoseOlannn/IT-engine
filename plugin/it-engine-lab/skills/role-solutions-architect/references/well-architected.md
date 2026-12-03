# Well-Architected review reference (AWS and Azure pillars)

Use the table in a design review; one line per pillar with evidence or a gap.

| Pillar | Questions | Typical controls |
|---|---|---|
| Operational excellence | How is it deployed, observed, changed, recovered? Runbooks? | IaC, pipelines with gates, dashboards, alerts tied to SLOs, game days, post-incident reviews |
| Security | Who can do what? Where are the trust boundaries? How are secrets and data protected? | federated identity, least-privilege roles, SCP/Azure Policy guardrails, private endpoints, KMS/Key Vault, WAF, centralized logs, vulnerability scanning |
| Reliability | What fails, how is it detected, how does it recover? RTO/RPO? | multi-AZ, health checks, autoscaling, backups tested, DLQs, retries with backoff, circuit breakers, chaos tests for critical |
| Performance efficiency | Is compute/storage/network sized to the load shape? Measured? | right-sizing, caching, CDN, read replicas, async processing, load tests |
| Cost optimization | What does it cost per month and per unit of work? Who owns it? | tags, budgets/alerts, reservations, auto-suspend, lifecycle policies, spot for tolerant workloads |
| Sustainability | Can the same outcome use fewer resources? | serverless/auto-scale to zero, efficient storage tiers, region choice |

## Review output
```
| Pillar | Status (ok / gap / risk) | Evidence or gap | Action |
```

## Criticality → minimum controls
- low: IaC optional, single AZ, basic alarms, daily backups.
- medium: IaC, multi-AZ data, pipelines with review, metrics+logs+alerts, backups tested quarterly.
- high: + private networking, WAF, traces, synthetics, DR plan with documented RTO/RPO, manual prod gate.
- critical: + multi-region or warm standby, DR drills, change board, independent security review.

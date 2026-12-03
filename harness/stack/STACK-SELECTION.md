# Stack selection method

The harness does not have a favourite stack. It selects per project from the spec's criticality,
cost ceiling, team skills, existing systems and integration needs, and records the decision in
`plan.md` §3 with the alternatives considered. The catalog with concrete options and decision
matrices lives in the `stack-advisor` skill (`.agents/skills/stack-advisor/references/catalog.md`).

## Inputs (from `spec.md`)

| Input | Where it comes from | Effect on the choice |
|---|---|---|
| Criticality (low → critical) | spec header | managed services, HA, IaC maturity, test depth |
| Cost ceiling | NFR table | managed vs. self-hosted services, region (serverless vs. always-on compute: `deploy-advisor`) |
| Team skills and existing stack | context section | prefer what the team runs today unless a hard requirement says otherwise |
| Integration constraints | actors/systems table | SDK availability, auth model, event vs. API, data gravity |
| Compliance / data residency | NFR table | cloud, region, encryption, audit trail |
| Scale and shape of load | NFR table | autoscaling, data store family (the compute model comes from `deploy-advisor`) |
| Time to first value | deadlines | fewer moving parts, boring technology |

## Decision procedure (phase 3, `stack-advisor`)

1. List the concerns the project actually has (containers, IaC, data, CI/CD,
   observability, tracking). Skip concerns the spec does not raise — no tool "for later" (Art. VIII).
2. For each concern, shortlist 2–3 options from the catalog that satisfy the hard constraints.
3. Score each option 1–5 on: fit to criticality, cost at the stated scale, team familiarity,
   integration effort with the other choices, operational burden, lock-in/exit cost.
4. Prefer the option the team already operates when scores are close ("boring wins").
5. Write the decision table into `plan.md` §3; record anything contentious as an ADR.
6. Validate availability facts (service limits, regions, versions, pricing) with `researcher`
   against official documentation — never from memory (Hallucination protocol §4).

## Standing preferences (defaults, not rules)

- **Infrastructure as code**: Terraform/OpenTofu by default (multi-cloud, module ecosystem);
  CloudFormation/CDK when the org is AWS-only and already standardized on it; Bicep for Azure-only
  shops that reject Terraform. State remote and locked; never in git.
- **Containers**: Docker for build; Podman where rootless/daemonless is required (RHEL shops).
  Multi-stage, non-root, pinned base images, SBOM + scan in CI.
- **Compute and orchestration**: decided by `deploy-advisor` together with the delivery mechanism
  and the release strategy (`.agents/skills/deploy-advisor/references/platforms/INDEX.md`).
- **Languages**: Python for data, automation and APIs with modest latency needs; Go for CLIs,
  operators, high-throughput services; Java/Kotlin where the org's platform is JVM; TypeScript for
  web frontends and Node services. Never introduce a second language for one component without an ADR.
- **Data**: PostgreSQL by default (RDS/Aurora, Azure Database for PostgreSQL); object storage for
  raw data; a warehouse (Redshift/Synapse/BigQuery/Snowflake) only when analytics volume justifies it;
  PowerBI/Grafana for dashboards according to the audience (business vs. operations).
- **Observability**: metrics + logs + traces always; Grafana/Prometheus/Loki for self-managed,
  CloudWatch/Azure Monitor for cloud-native, Datadog/Splunk/Kibana(ELK) when the org already pays
  for them; Site24x7 for external synthetic/uptime checks. Alerts on SLOs, not on every metric.
- **CI/CD**: the forge's native runner (GitHub Actions/GitLab CI/Azure Pipelines) with the
  security stages from `role-devops` references; `production-gate` manual.
- **Tracking and docs**: JIRA + Confluence in corporate contexts, Trello/GitHub Projects for small
  teams; ADRs and runbooks live in the repo regardless.

## Output

`plan.md` §3 table + ADRs. The orchestrator reads it back to the user in phase 3 with the trade-offs
in one paragraph per contentious choice.

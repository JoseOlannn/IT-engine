# Discovery — read first, then ask only what decides something

Every project is different, so the recommendation comes from this project's facts, never from a recipe.

## Rules

1. **Read before asking.** Fill the fact sheet from `spec.md`, `plan.md`, `PROGRESS.md`, `DECISIONS.md`,
   the repository (Dockerfile, compose, K8s/Helm/Kustomize, Terraform/Bicep/CFN, CI files,
   `serverless.yml`, `vercel.json`, `fly.toml`, `app.yaml`, `Procfile`, migrations, feature-flag SDKs)
   and, after phase 4 only, read-only infrastructure commands. Never ask what these already answer.
2. **Ask only decisive unknowns** — a factor is decisive when a different answer changes a filter
   (`decision-matrix.md` §1) or the top score.
3. **Short rounds:** `ask_question`, ≤ 4 questions per round, ≤ 3 rounds, grouped by block,
   recommended option first, always an "I don't know" option.
4. **"I don't know" or no answer** → apply the default below for the criticality, tag it `[assumed]`.
5. **Unattended run** (no user present): defaults, assumptions listed first, confidence lowered.
6. **Tag every value with its source:** `[user]` `[spec]` `[repo:path:line]` `[infra:command]`
   `[docs:URL]` `[assumed]`.
7. **Confidence:** high (≤ 1 decisive assumption) · medium (2–3) · low (more, or a filter rests on an
   assumption → confirm before gate G3).
8. Ask in the user's language. Expect 6–12 questions on a typical project.

## Fact sheet

| Block | Factor | Usually found in | Decides | Default if unknown |
|---|---|---|---|---|
| A Workload | deployables and their type | repo, spec | workload profile (`workloads.md`) | — always inferred |
| A | state: in-memory sessions, websockets, long connections | code, config | rolling vs blue/green, connection draining | sessions external; add a task to verify |
| A | can two versions run at once? (API, schema, messages) | contracts, migrations | F1 | **no** until proven |
| A | dependencies and deploy order between services | spec, manifests | order, contract tests | consumers tolerant first |
| A | start-up / warm-up time | Dockerfile, measurements | surge, pre-warm, serverless fit | measure in staging |
| B Risk | criticality (low → critical) | spec header | weights | spec value; else medium |
| B | downtime tolerance / maintenance window | spec NFR | F2 | none for medium and above |
| B | max time to revert a bad release | spec NFR | blue/green vs redeploy | low 30 min · medium 10 · high 5 · critical 1 |
| B | acceptable blast radius | user | canary / rings size | high 5 % · critical 1 % or internal users |
| B | release frequency | user, history | automation level, GitOps, flags | weekly |
| B | change control (CAB, windows, segregation, audit) | user, org | F9, approvers | manual prod gate from high |
| C Traffic | volume and peaks | spec NFR, metrics | F3 | low → no automated analysis |
| C | regions, residency | spec NFR | rings by region, active-active | one region |
| C | segmentation (beta, tenants, internal first, experiments) | user | rings, flags, A/B | none |
| C | clients you don't control (mobile, public API, B2B) | spec | F8, N-1 compatibility | yes if mobile app or public API |
| D Data | engine, size, schema-change frequency, migration tool | repo, spec | `data-and-state.md` | expand/contract always |
| D | database shared between services | architecture | coordinated releases | yes until verified |
| D | reversible migrations, tested backups / PITR | runbook, user | rollback vs roll-forward | not reversible → roll forward |
| D | queues/events with schemas | architecture | consumer-first, compatibility | backward compatible required |
| E Platform | cloud accounts, contracts, credits, vendor limits | user, infra | platform filter | what the org already runs |
| E | existing platform (cluster, platform team), registry, IaC, CI | repo, infra | reuse ("boring wins") | reuse |
| E | traffic layer (LB, ingress, Gateway API, mesh, CDN, DNS) | infra, manifests | F5 | the platform's native one |
| E | per-version observability (error rate, latency, SLOs, traces) | infra, dashboards | F4 | none → manual canary or a prior task |
| E | feature-flag tool or budget | repo deps, user | flags strategy | OpenFeature + OSS provider |
| F Team & cost | team size, skills, on-call | user | complexity ceiling | ≤ 3 people → no self-run K8s unless required |
| F | monthly cost ceiling; double capacity during a switch? | spec NFR | F6 | not accepted |
| F | tooling budget (SaaS vs OSS) | user | flags, rollout tools | OSS / native |
| F | deadline | spec | evolution path (simple first) | stage 1 simple |
| G Release ops (high/critical) | who approves production, when | user | gates, approvers | manual gate |
| G | success / abort metrics and bake time | SLOs, user | analysis thresholds | error rate and p95 vs last version, 10 min bake |
| G | rollback drills required? | user, policy | `test-plan.md` rows | yes from high |

## Output of this step

The filled fact sheet (value + source per factor), the list of assumptions, and the confidence level —
copied into `deployment.md` §2–3.

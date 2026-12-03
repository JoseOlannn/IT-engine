# Plan — <project name>

Slug: `<slug>` · Spec version: vN · Created: YYYY-MM-DD · Status: proposed | accepted | amended

> The plan says HOW. It stays high-level: components, boundaries, stack, repositories,
> environments, order of work. Code-level detail goes into tasks or ADRs, not here.

## 1. Approach in one paragraph

## 2. Architecture

- Components and responsibilities (bullet list or a Mermaid diagram).
- Data flow / events / integrations.
- Environments (dev, staging, prod) and how they differ.

```mermaid
flowchart LR
  A[client] --> B[service]
  B --> C[(database)]
```

## 3. Stack decision (from `stack-advisor`)

| Concern | Choice | Alternatives considered | Why (criticality, cost, team, integration) |
|---|---|---|---|
| Language / runtime | | | |
| Compute / hosting (from `deploy-advisor`) | | | |
| IaC | | | |
| Cloud services | | | |
| Data store | | | |
| CI/CD | | | |
| Observability | | | |
| Project tracking / docs | | | |

## 4. Repository layout (from `repo-strategy`)

| Repository | Purpose | Owner | Git model | Protected branches |
|---|---|---|---|---|
| `<name>-iac` | infrastructure | | GitFlow, tags per release | main, develop |
| `<name>-app` | application | | | |
| `<name>-architecture` or `docs/` | diagrams, ADRs | | | |

Push policy: commits are local until the user confirms pushes (critical action).

## 5. Delivery phases and order

| Order | Deliverable | Depends on | Verification |
|---|---|---|---|

## 6. Testing strategy (summary; detail in `test-plan.md`)

Quick / unit / deep per component; coverage threshold for core modules: NN %.

**Quality bar** (from `harness/guardrails/EVALUATION-RUBRIC.md`, by the spec's criticality; it can
be raised here, never lowered):

| Criterion | Required verdict | Evaluated |
|---|---|---|
| 1 Requirement coverage | PASS | end of phase 6 / each milestone |
| 2 Functionality under use | PASS | |
| 3 Experience or operability | PASS, or low-severity defects deferred (medium only) | |
| 4 Code quality | PASS, or low-severity defects deferred (medium only) | |

`UNKNOWN`: at medium, allowed only when listed under *Not run* with the risk accepted; above medium it
blocks. Criticality low: write `not evaluated (low)` and delete the table.

How the system is started for evaluation: `<command>` · surfaces: ui / api / data / pipeline / iac / cli.

## 7. Operations

Deployment per component (summary of `deployment.md` §1 from `deploy-advisor`, imported by the planner), monitoring/alerts,
backups, cost estimate (monthly, with the assumptions), access model.

## 8. Constitution gates (tick or justify)

- [ ] **Simplicity** — fewest projects/services/components that satisfy the spec (Art. VIII)
- [ ] **Anti-abstraction** — frameworks and cloud services used directly, no wrapper layers
- [ ] **Integration-first testing** — contracts defined, real environments preferred over mocks
- [ ] **Least privilege** — every external system in §3/§4 states the minimum scope it needs (validated in phase 4, `credentials.md`) (Art. IV)
- [ ] **Cost** — estimate within the spec's ceiling; model tiers assigned in `tasks.md` (Art. X)
- [ ] **Reversibility** — every irreversible step has a confirmation point and a rollback (Art. III)

### Complexity tracking

| Gate failed | Why it is necessary | Simpler alternative rejected because |
|---|---|---|

## 9. Risks and mitigations (updated from the spec)

## 10. Deferred items

Findings or improvements consciously postponed, with the user's agreement.

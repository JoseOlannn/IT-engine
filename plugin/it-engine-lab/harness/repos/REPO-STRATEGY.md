# Repository strategy

How the harness proposes splitting a project into repositories, and the rules that keep a split
coherent. Applied in phase 3 by the `repo-strategy` skill; recorded in `plan.md` §4.

## Default shapes

| Shape | When | Repositories |
|---|---|---|
| **Single repo** | one deployable, one team, low/medium criticality, IaC small | `<name>` with `infra/`, `app/`, `docs/` |
| **IaC + App** (default for cloud work) | infrastructure lifecycle differs from app lifecycle; different approvers; different pipelines | `<name>-iac`, `<name>-app` (+ `docs/` inside app or a third repo) |
| **Platform + services** | several deployables share a platform (cluster, network, shared data) | `<org>-platform-iac`, `<svc>-app` per service, `<org>-architecture` |
| **Data platform** | pipelines + warehouse models + dashboards | `<name>-pipelines`, `<name>-dbt` (or models), `<name>-iac`; dashboards versioned where the BI tool allows |
| **Monorepo** | one team, many small services, shared tooling, strong CI | `<name>` with `services/*`, `libs/*`, `infra/*`, path-filtered pipelines |

Architecture material (diagrams, ADRs, UML, flow charts) lives in the main project repo under
`docs/` unless several repos share it — then a small `<name>-architecture` repo (or the Confluence
space, with the repo as the source and Confluence as the published copy).

## Splitting criteria (score; split when ≥ 2 are true)

1. Different deployment cadence or approvers (infra changes need platform approval; app does not).
2. Different security posture (IaC with state and IAM vs. application code with many contributors).
3. Different toolchains and pipelines (terraform/checkov vs. pytest/docker).
4. Independent versioning needed (platform v2 while service stays v1).
5. Size/ownership: more than one team, or a repo would exceed what one CODEOWNERS file can govern.

Do not split for: "microservices" by default, future teams that do not exist, or one-off scripts
(keep them in `scripts/` of the repo they serve).

## Conventions inside every repository

- `README.md` (setup, run, test, deploy in that order), `CHANGELOG.md`, `docs/`, `CODEOWNERS`,
  `.gitignore` for secrets/state/caches, `.env.example`, pinned toolchain versions
  (`.tool-versions`, `.terraform-version`, `package.json engines`).
- A `AGENTS.md` pointer from `templates/project-scaffold/` so the harness context loads on demand
  when working inside the repo (workspace mode) or `install.sh --into` for embedded mode.
- CI stages per `role-devops` references: pre-security → build → test → security-scan → deploy
  per environment → security-validation → production gate (manual) → post-deployment.
- GitFlow with protected `main` and `develop`; PRs ≤ 400 net lines; one commit per task; tags per release (`GIT-WORKFLOW.md`).

## Cross-repo coordination

- Contracts first: API schemas, event schemas and IaC outputs are versioned artifacts the consumer
  repo pins (OpenAPI/AsyncAPI files, Terraform remote state outputs or SSM parameters).
- Order of work in phase 5: infra → contracts → producers → consumers → dashboards.
- One `PROGRESS.md` in the harness tracks all repos; each repo's `CHANGELOG.md` tracks its own
  releases.

# <project-name> — Antigravity pointer

> This repository is governed by the **IT Engine Lab**. Harness context (Constitution, protocol,
> role skills, guardrails) comes from the `it-engine-lab` plugin (injected at session start), from the
> harness root in workspace mode, or from the embedded `.agents/` and `harness/` folders in
> embedded mode (`scripts/install_antigravity.py --into <repo>`).
> Keep this file under 60 lines: facts the agent cannot infer from the code.

## Commands
- Setup: `make setup` (or the exact command)
- Run: `make run`
- Test: `make test` — run a single test with `pytest tests/<file>::<test> -q`
- Lint/type: `make lint`
- Build/deploy: through the pipeline only (`.github/workflows/ci.yml`); never by hand

## Layout
- `src/` application · `infra/` IaC (Terraform modules + environments) · `docs/` ADRs, runbooks
- `tests/unit`, `tests/integration` (skipped without `INTEGRATION=1`)

## Conventions that differ from defaults
- <example: UUID primary keys; soft delete; append-only ledger tables>
- <example: all HTTP clients have 5 s timeouts; retries only on idempotent calls>

## Environment quirks
- Required env vars: see `.env.example` (never commit `.env`)
- <example: local Postgres via `docker compose up db`; AWS profile `dev-admin` via SSO>

## Gotchas
- <example: migrations must be backward compatible with the running release (expand → contract)>
- <example: Apple Silicon: build images with `--platform linux/amd64` for the EKS nodes>

## Harness state
Project slug: `<slug>` · Specs: `harness/specs/projects/<slug>/` (workspace mode: in the harness
root; embedded mode: in this repo).

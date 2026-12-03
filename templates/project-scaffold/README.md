# <project-name>

One paragraph: what this system does, for whom, and its criticality.

## Setup
1. Prerequisites (tools with versions, access names only).
2. `cp .env.example .env` and fill values from the secret store.
3. `make setup`

## Run
`make run` — local URL / entry point.

## Test
`make test` (unit) · `INTEGRATION=1 make test` (integration, needs `docker compose up db`).

## Deploy
Through the pipeline (`.github/workflows/ci.yml`): merge to `main` → dev; tag `vX.Y.Z` → staging →
manual production gate. Rollback: redeploy the previous tag (see `docs/runbooks/deploy.md`).

## Architecture
`docs/architecture.md` (diagram, components) · decisions in `docs/adr/`.

## Operations
Runbooks in `docs/runbooks/` · dashboards/alerts listed in `docs/runbooks/monitoring.md`.

## Contributing
Branch `type/<ticket>-<desc>`, Conventional Commits, PR ≤ 400 lines with verification evidence.

# Python services, apps and scripts — idioms

## Project layout and tooling
- `pyproject.toml` (project metadata, ruff/mypy/pytest config), `src/<package>/` layout,
  `tests/` (unit) and `tests/integration/`, `scripts/`, `Makefile` or `justfile` with
  `lint`, `test`, `run`, `build` targets; `.env.example`; `uv` or `poetry` lockfile committed.
- Entry points via `[project.scripts]`; config via environment (pydantic-settings) with typed
  defaults; secrets never in config files.
- Logging: `logging` + JSON formatter in non-local envs; include `request_id`/`job_id`.

## FastAPI
- Routers per domain; pydantic models for request/response; dependency injection for DB
  sessions/clients; explicit status codes; global exception handlers mapping domain errors to a
  stable error shape; `async` only with async drivers; background work to a queue, not
  `BackgroundTasks`, when durability matters.
- Health (`/healthz` liveness, `/readyz` readiness with dependency checks) and `/metrics`.

## Django (field-tested rules from transactional services)
- `AUTH_USER_MODEL` custom user with UUID PK; `user_profile`-style app first in `INSTALLED_APPS`.
- Signals registered in `AppConfig.ready()`; `select_related`/`prefetch_related` mandatory in
  admin and DRF querysets (an N+1 in a PR is a rejection); soft delete on critical models with a
  manager that filters; append-only ledgers for balances/loyalty (insert + snapshot columns);
  `select_for_update(skip_locked=True)` inside `transaction.atomic()` for stock-like concurrency.
- Migrations generated and checked (`makemigrations --check --dry-run` in CI); backward
  compatible with the running release (expand → contract).
- DRF: global exception handler → `{"error": {"code", "message", "details"}}`; pagination
  everywhere; throttling on public endpoints.

## Scripts and CLIs
- `argparse`/`typer`; `--dry-run` for anything that mutates; exit codes; logs to stderr, data to
  stdout; idempotent re-runs; retries with backoff for network calls (`tenacity`).

## Testing
- `pytest`, fixtures and factories (`factory_boy`), `freezegun` for time, `respx`/`responses` for
  HTTP, Testcontainers for DBs/queues; markers to skip integration tests without the env.
- Coverage ≥ 80 % on core packages; each bug fix adds a regression test in the same PR.

## Performance and robustness
- Timeouts on every client; connection pools sized; batch DB writes; generators/iterators for
  large data; `asyncio` only end-to-end; profile with `cProfile`/`py-spy` before optimizing.

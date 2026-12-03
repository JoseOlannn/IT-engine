---
trigger: glob
description: "Python 3.11+ typing, ruff/mypy standards, boundary validation, and pytest conventions"
globs: "**/*.py, **/pyproject.toml, **/requirements*.txt"
---

# Python rules

- Python ≥ 3.11 unless the target runtime pins otherwise; `pyproject.toml` with pinned
  dependencies (uv/poetry/pip-tools lockfile committed, never edited by hand).
- Tooling, blocking in CI: `ruff` (lint + import order), `black`-compatible formatting (or ruff
  format), `mypy --strict` for new modules (legacy migrates incrementally, never in the same PR
  as a feature).
- Type hints on every public signature; `from __future__ import annotations` in new modules;
  `TypedDict`/`Protocol`/`Literal` over `Any` (an `Any` needs a comment).
- Errors: no bare `except:`; no `except Exception: pass`; domain exceptions in
  `<package>/exceptions.py`; `logger.exception(...)` then re-raise or an explicit fallback.
- Logging structured (JSON in non-local environments); no `print()` in library/service code.
- I/O boundaries validated (pydantic or dataclasses + explicit checks); never trust input.
- Tests: `pytest` with fixtures/factories; each bug fix adds a regression test; core modules keep
  coverage ≥ 80 %; integration tests live in `tests/integration/` and are skipped without the env.
- Data pipelines: idempotent runs, explicit schemas, partitioned writes, retries with backoff,
  metrics per stage (rows in/out, duration), and a dry-run flag (`role-data-engineer` references).
- Django specifics (when present): `select_related`/`prefetch_related` on admin and API
  querysets; migrations generated and checked (`makemigrations --check`); signals registered in
  `AppConfig.ready()`; soft delete on critical models; `select_for_update` inside
  `transaction.atomic()` for stock-like concurrency.

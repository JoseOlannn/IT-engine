---
trigger: glob
description: "Forward-only SQL migrations, expand-contract safety, and destructive-query gates"
globs: "**/*.sql, **/migrations/**, **/models/**/*.sql, **/dbt/**"
---

# SQL and migrations rules

- Migrations are forward-only files in order (`V001__…`, Alembic revisions, Flyway, dbt models);
  backward-compatible with the running code: expand → migrate data → contract across releases.
- Every destructive statement (`DROP`, `TRUNCATE`, `DELETE`, `ALTER … DROP`, mass `UPDATE`)
  needs: a `WHERE` clause reviewed, a backup/snapshot reference, a row-count estimate, and the
  user's confirmation (hooks ask). Run `SELECT count(*)` with the same predicate first.
- Indexes created `CONCURRENTLY` (PostgreSQL) outside transactions when the table is live;
  locks and long transactions on hot tables are called out in the plan.
- Queries: explicit column lists, no `SELECT *` in application code, parameters bound (never
  string-concatenated), `EXPLAIN (ANALYZE, BUFFERS)` for anything on large tables, pagination by
  keyset for feeds.
- Naming: `snake_case`, singular table names consistent with the existing schema, `_id` suffix
  for foreign keys, timestamps `created_at`/`updated_at` in UTC.
- dbt/warehouse: models tested (`not_null`, `unique`, `relationships`, freshness), incremental
  models with explicit unique keys, docs generated, no credentials in profiles committed.

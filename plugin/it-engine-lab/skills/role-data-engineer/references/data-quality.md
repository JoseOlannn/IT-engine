# Data quality reference

## Checks by layer

| Layer | Checks | Tooling |
|---|---|---|
| ingestion | file/partition present, size within expected range, schema matches contract, checksum/row count vs. manifest | custom checks, Great Expectations, Soda, dbt source freshness |
| staging | types cast without loss, not-null on keys, uniqueness of natural keys, referential integrity, accepted values, ranges, timestamp sanity (no future, no epoch 0) | dbt tests (`not_null`, `unique`, `relationships`, `accepted_values`), Pandera/pydantic for Python |
| marts | metric reconciliation vs. source system (totals, counts), period-over-period anomaly bounds, business rules (e.g. revenue ≥ 0) | dbt singular tests, custom SQL assertions |
| consumption | dashboard numbers match a known query; freshness displayed | BI validation queries |

## Contracts with producers

- Schema (fields, types, nullability), semantics (units, time zone, enumerations), delivery
  (cadence, location, naming), SLAs (freshness, completeness), ownership and change process.
- Breaking changes (rename, type change, removal) require a new version and a migration window;
  additive changes are tolerated by consumers (ignore unknown fields).

## Reconciliation procedure

1. Pick 2–3 invariants (row counts per day, sum of amounts, distinct keys).
2. Compute them in the source and in each layer with the same predicate.
3. Record the comparison with tolerances; a mismatch beyond tolerance fails the gate.
4. Keep the queries in `quality/` and run them in the pipeline as the last step.

## Handling bad data

- Quarantine, don't drop: rejected rows go to a `_rejected` table/partition with the reason;
  alert on volume; review procedure in the runbook.
- Late data: reprocess affected partitions idempotently; track `max(event_time)` watermark.
- Duplicates: deduplicate by natural key + `max(ingested_at)`; document the rule.

## Incident playbook (data)

1. Freeze downstream publication (flag the mart as stale) → 2. identify the first bad partition
→ 3. fix the cause (source, transform, config) → 4. reprocess the range → 5. reconcile →
6. unfreeze → 7. post-incident: add the check that would have caught it.

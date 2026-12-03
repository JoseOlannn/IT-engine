# Data and state — the part that decides whether a rollback is possible

Code rolls back in seconds; data does not. Decide the data plan first, then the release strategy.

## Schema changes: expand → migrate → contract

1. **Expand**: add new columns/tables/indexes; never drop or rename in the same release. New code
   writes both shapes (or the old one) and reads either.
2. **Migrate**: backfill in batches, idempotent and resumable; measure lock time on a production-size
   copy first.
3. **Contract**: remove the old shape only after every running version — and every client you don't
   control — no longer uses it (usually the next release or later).

Rolling back the application is safe at any point inside the expand window. This is what lifts F1
("two versions cannot run at once") and unlocks rolling, canary and rings.

## Large tables and locks

| Situation | Approach |
|---|---|
| adding a nullable column, new table | plain migration |
| new index on a big table | concurrent/online index build (engine-specific option) |
| changing a column type or a big rewrite | online schema-change tool (gh-ost, pt-online-schema-change for MySQL; logical replication or a new column + backfill for PostgreSQL) |
| splitting or moving data between services | dual-write + backfill + verify + switch reads + stop old writes |

Migrations run **before** the new code (expand) as their own pipeline step with a dry-run in staging;
destructive SQL is a critical action.

## Rollback or roll forward?

| Situation | Choose |
|---|---|
| code-only change, or inside the expand window | **rollback** to the previous artifact |
| a migration already ran and is not reversible | **roll forward** with a fix; keep the old code compatible |
| data was corrupted | restore from backup / point-in-time recovery — rehearse it; time it against the revert target |

Write the decision per component in `deployment.md` §8 before the first production deploy.

## Other state

- **Sessions**: keep them out of the instance (cache or database) or rolling/blue-green logs users out;
  sticky sessions only as a stop-gap.
- **Long connections (websockets, gRPC streams)**: drain on shutdown (grace period > longest request),
  clients reconnect with back-off.
- **Caches**: version the keys or flush per release; warm critical caches before shifting traffic.
- **Queues and events**: producers and consumers deploy independently; message schemas stay backward
  compatible (consumers first, schema registry when there are many); no in-flight message format that
  only the new version understands.
- **Scheduled jobs**: one runner per job during the switch (avoid both colours running the same cron).
- **Stateful sets / single-writer databases on Kubernetes**: ordered rolling updates with
  `partition` for a canary pod; never blue/green the data itself without replication.
- **Files and uploads**: object storage, not the instance disk.

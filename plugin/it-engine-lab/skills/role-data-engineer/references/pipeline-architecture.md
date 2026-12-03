# Pipeline architecture reference

## 1. Pick the pattern

| Pattern | When | Notes |
|---|---|---|
| Batch ELT (extract → load raw → transform in warehouse with dbt/SQL) | most analytics; sources with daily/hourly cadence | simplest; compute where the data lives |
| Batch ETL in Python/Spark | heavy transforms, ML features, non-SQL logic, many small sources | keep transforms pure; write Parquet/Iceberg |
| Micro-batch (every N minutes) | near-real-time dashboards without streaming complexity | Spark Structured Streaming trigger, Airflow sensors |
| Streaming (Kafka/Kinesis/Event Hubs → Flink/Spark/ksql/consumers) | sub-minute latency, event-driven products | exactly-once is expensive; design for at-least-once + idempotent sinks |
| CDC (Debezium, DMS, Fivetran-like) | replicate OLTP to analytics without touching apps | handle deletes and schema changes explicitly |

## 2. Layering (medallion or staging/marts)

| Layer | Content | Rules |
|---|---|---|
| raw / bronze | source as received + ingestion metadata (`_ingested_at`, `_source_file`, `_batch_id`) | immutable, partitioned by ingestion date, retention policy |
| staging / silver | typed, deduplicated, conformed (names, units, time zones), PII masked | one model per source table; idempotent by partition/key |
| marts / gold | business entities and metrics, dimensional models or wide tables | documented, tested, owned by a domain |

Partition by the time the data refers to (event time) and store ingestion time separately;
late-arriving data reprocesses the affected partitions.

## 3. Orchestration

- DAGs are declarative and small: one DAG per source/domain, tasks idempotent, retries with
  backoff, timeouts, SLAs, explicit dependencies; no business logic in the DAG file.
- Parameterize by `execution_date`/window; backfill = run the same DAG over a range with bounded
  concurrency.
- Sensors wait for data presence (files, partitions, upstream success) — never `sleep`.
- Airflow: `TaskFlow` API, `KubernetesPodOperator`/`ECSOperator` for heavy work, connections and
  variables from the secrets backend. Dagster: assets with partitions and IO managers. Prefect:
  flows with results persisted. ADF: pipelines with parameters, Data Flows for simple transforms.

## 4. Python pipeline blueprint (production grade)

```
pipeline/
├── pyproject.toml            # ruff, mypy --strict, pytest config, pinned deps (uv/poetry lock)
├── src/pipeline/
│   ├── config.py             # pydantic-settings: typed env config, no secrets in code
│   ├── io/                   # readers/writers: S3/ADLS, Postgres, Kafka… (thin, tested with containers)
│   ├── transforms/           # pure functions: DataFrame in → DataFrame out, no I/O
│   ├── quality/              # checks: schema, nulls, uniqueness, ranges, reconciliation
│   ├── jobs/                 # one job per pipeline: parse args, wire io+transforms, emit metrics
│   └── observability.py      # structured logging, metrics (rows in/out, duration), run ids
├── tests/unit/               # transforms with tiny fixtures (parametrized edge cases)
├── tests/integration/        # end-to-end on a sample partition against DuckDB/Postgres container
├── dags/ or flows/           # orchestration definitions only
└── scripts/backfill.py       # date-range runner, bounded concurrency, resumable
```

Rules: every job takes `--start/--end` (or `--partition`) and `--dry-run`; writes are atomic
(write to temp path then swap/`MERGE`); the job prints a summary line (`rows_in`, `rows_out`,
`rejected`, `duration_s`, `watermark`) that the orchestrator captures; failures exit non-zero with
the stage name.

Engines: pandas for ≤ a few GB in memory; Polars/DuckDB for single-node larger-than-memory
analytics; PySpark/Databricks/Glue/EMR for distributed; push SQL to the warehouse when it can do
the work.

## 5. Streaming specifics

Keys chosen for partition balance; consumer groups with idempotent sinks (upsert by key +
event id); DLQ with replay tooling; schema registry (Avro/Protobuf/JSON Schema) with
compatibility rules; watermarks and allowed lateness explicit; exactly-once only where the sink
supports transactions and the cost is justified.

## 6. Performance and cost

- Partition pruning and predicate pushdown; columnar formats; file sizes 128 MB–1 GB; compaction
  jobs for small files.
- Incremental processing by watermark; avoid full refreshes except for small dimensions.
- Warehouses: auto-suspend, right-sized compute per workload, query history reviewed monthly;
  materialize what dashboards hit; cluster/sort keys on the common predicates.
- Spark: avoid shuffles (broadcast small tables), cache only reused frames, tune partitions to
  cores × 2–4, watch skew.

## 7. Observability and operations

Dashboards per pipeline: freshness, volume vs. expected, failure rate, cost; alerts on freshness
SLA breach and volume anomalies (±N % vs. trailing median); runbook sections: rerun a partition,
backfill a range, quarantine review, schema change procedure.

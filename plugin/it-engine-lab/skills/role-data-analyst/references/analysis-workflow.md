# Analysis workflow reference

## Profiling checklist (before any analysis)
- Row count, date range, grain (one row per what?), primary key uniqueness.
- Null rate per key column; distinct counts of dimensions; min/max/percentiles of measures.
- Known totals from the source system or finance to reconcile against.
- Time zone and currency conventions; late-arriving data; soft-deleted rows.

## SQL patterns
- Period comparison: window functions (`LAG`, `SUM() OVER (PARTITION BY … ORDER BY …)`).
- Cohorts: first-event date per entity, then group by cohort month.
- Funnels: conditional aggregation per step with the same entity key.
- Deduplicate: `ROW_NUMBER() OVER (PARTITION BY key ORDER BY updated_at DESC) = 1`.
- Safe division: `NULLIF(denominator, 0)`; percentages with explicit numerators/denominators.
- Dialect notes: Postgres (`date_trunc`, `generate_series`), BigQuery (`DATE_TRUNC`, arrays),
  Snowflake (`QUALIFY`), Redshift (distribution/sort keys), Synapse/SQL Server (`DATEADD`,
  `OFFSET FETCH`). Verify functions in the dialect docs.

## PowerBI
- Star schema in the model (facts + dimensions), relationships single-direction, a date table
  marked as such; measures in DAX with explicit filter context; incremental refresh on large
  facts; row-level security by audience; dataflows/dataset shared across reports; document
  measure definitions in the repo (`metrics.md`).
- Validate visuals against the SQL: same filters, same grain.

## Grafana (operational dashboards)
- Panels per question; variables for environment/service; thresholds with rationale; units set;
  dashboards-as-code (JSON/Terraform/Grafonnet) in the repo; alert rules derived from SLOs.

## Report template
```
# <Question>
Decision this informs · Date · Data sources (tables, freshness)
## Answer in one paragraph
## Method (grain, filters, definitions; query links)
## Findings (charts/tables with numbers)
## Caveats (data quality, sample size, seasonality, unknowns)
## Recommendation / next steps
```

# Test depth matrix and per-technology checks

## Depth by criticality × complexity

| | Simple (config, glue, CRUD) | Moderate (business logic, integrations) | Complex (concurrency, money, data pipelines, distributed) |
|---|---|---|---|
| **low** | quick | quick + unit (happy + 2 edge) | unit + one integration |
| **medium** | quick + unit | unit + integration/contract | unit + integration + contract + perf smoke |
| **high** | unit + integration | + contract + load + security scan | + e2e + load + failure injection |
| **critical** | + security review | + e2e + DR/rollback drill | + chaos + DR drill + independent review of tests |

## Quick checks (always, cheap)

| Technology | Command |
|---|---|
| Python | `ruff check . && mypy <pkg> && python -m py_compile` |
| Node/TS | `npx tsc --noEmit && npx eslint .` |
| Go | `go vet ./... && gofmt -l . && golangci-lint run` |
| Java | `mvn -q compile && mvn -q spotless:check` |
| Shell | `bash -n script.sh && shellcheck -S warning script.sh` |
| Terraform | `terraform fmt -check && terraform validate && tflint && checkov -d .` |
| CloudFormation | `cfn-lint template.yaml && aws cloudformation validate-template --template-body file://…` |
| Kubernetes | `kubectl apply --dry-run=server -f k8s/ && kubectl diff -f k8s/` or `helm lint && helm template` |
| Docker | `hadolint Dockerfile && docker build . && trivy image <img>` |
| SQL/dbt | `sqlfluff lint && dbt compile && dbt test --select state:modified` |
| Data (pandas/pyspark) | schema assertions on a sample; `--dry-run` flag of the pipeline |

## Unit

- Edge cases: empty, one, many, boundary values, invalid input, timeouts, retries, idempotency.
- Determinism: freeze time, seed randomness, no network.
- One assertion concept per test; names describe behaviour.

## Deep

| Kind | How |
|---|---|
| Integration | real dependencies in containers (Testcontainers, docker compose), ephemeral namespaces (kind/MicroK8s), `localstack` only as last resort |
| Contract | OpenAPI/AsyncAPI schema validation of requests/responses/events; consumer-driven tests for integrations |
| End-to-end | the user journey against a deployed environment; browser automation for UIs |
| Load | k6/hey/locust with a ramp, a spike and a sustained scenario; p95/p99 and error rate vs. the NFR; never against production without the user's explicit OK |
| Security | `trivy`, `checkov`/`tfsec`, `semgrep`, `gitleaks`, dependency audit; DAST on staging |
| Resilience | kill a pod/instance, drop a dependency, fill a disk; verify alerts and recovery |
| DR / rollback | restore a backup to a scratch environment; redeploy previous tag; time it |

## Data pipelines (specific)

- Row counts in/out per stage, null/duplicate checks, schema drift detection, reconciliation
  against the source, idempotent re-run of a partition, backfill of a day, SLA on freshness.

## Efficiency measurements

| Target | Method |
|---|---|
| Query | `EXPLAIN (ANALYZE, BUFFERS)`, index usage, rows scanned vs. returned |
| Service | p50/p95 latency and throughput under a fixed load; memory/CPU per request |
| Pipeline | wall time per stage, bytes shuffled, partitions, skew |
| Container | image size, startup time, layer count |
| IaC | plan resource count, apply time, monthly cost estimate (infracost when available) |

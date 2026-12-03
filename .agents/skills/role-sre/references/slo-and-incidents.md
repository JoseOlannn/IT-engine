# SLOs, alerting, incidents and load testing

## SLO design
| SLI | Measurement | Typical SLO (adjust to spec) |
|---|---|---|
| availability | successful requests / total (5xx and timeouts count as failures) | 99.5 % (medium) · 99.9 % (high) · 99.95 %+ (critical) |
| latency | share of requests under threshold (p95/p99) | 95 % < 300 ms |
| correctness | share of outputs passing validation | 99.99 % |
| freshness (data) | share of partitions landed within SLA | 99 % |
Error budget = 1 − SLO over the window (28–30 days). Policy: budget exhausted ⇒ freeze risky
changes, prioritize reliability work.

## Burn-rate alerts (page only on symptoms)
| Severity | Burn rate | Windows |
|---|---|---|
| page | 14.4× | 1 h (short 5 m) |
| page | 6× | 6 h (short 30 m) |
| ticket | 3× | 1 d (short 2 h) |
| ticket | 1× | 3 d (short 6 h) |
Every alert links to a runbook section; alerts are tested by inducing the condition in staging.

## Dashboards (per service)
Golden signals (latency p50/p95/p99, traffic, error rate, saturation: CPU/mem/connections/queue),
deploy markers, dependency health, SLO burn. Dashboards as code in the repo.

## Incident process
1. Detect (alert/report) → declare with severity (SEV1 user-facing outage … SEV4 minor).
2. Roles: incident commander, operations lead, communications lead (can be one person for small teams).
3. Mitigate first: rollback, scale, feature flag, traffic shift; root cause later.
4. Communicate on a cadence (every 30 min for SEV1/2) to a known channel/status page.
5. Timeline kept live (timestamps, actions, observations) — it becomes the postmortem.
6. Resolve when the SLI recovers and stays; schedule the postmortem within 5 working days.

## Postmortem template (blameless)
```
# <Title> — <date> — SEV<n>
Impact (users, duration, SLO burn) · Timeline (detection, mitigation, resolution) ·
Root cause(s) (technical and organizational) · What went well · What went wrong ·
Where we got lucky · Action items (owner, due date, link) · Lessons for the harness (/retro)
```

## Load-test scenarios (k6 / hey)
| Scenario | Purpose |
|---|---|
| ramp (0→N over 5–10 min) | find the knee; validate autoscaling |
| spike (sudden N) | reaction time and error behaviour |
| sustained (N for 30–60 min) | leaks, flapping, saturation |
| soak (low N for hours) | stability, memory growth |
Record p95/p99, error rate, replicas vs. time, resource utilization; compare against NFRs;
never against production without the user's explicit confirmation.

## Toil reduction
Log repetitive manual work with time spent; runbook it; automate the top item per quarter;
measure toil share (< 50 % of SRE time).

---
name: role-observability
description: "Observability & Telemetry role — OpenTelemetry traces, structured JSON logs, Prometheus/Grafana RED metrics, SLO burn-rate alerts, and distributed context propagation."
---

# Observability & Telemetry Specialist

Make production failures self-explanatory in minutes with correlated traces, logs, and metrics—never blind guesswork.

## Core Practices
- **Correlation first**: propagate W3C `traceparent` and `request_id` across HTTP, queues, and workers; log structured JSON with redaction of PII/secrets.
- **Actionable signals**: alert on user-facing symptoms and SLO error-budget burn rates, never noisy raw CPU thresholds.
- **Low-cardinality metrics**: keep labels bounded (`route`, `status_class`, `service`), avoiding unbounded user IDs in Prometheus series.

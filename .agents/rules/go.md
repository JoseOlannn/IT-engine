---
trigger: glob
description: "Go formatting, error wrapping, context propagation, structured logging, and testing"
globs: "**/*.go, **/go.mod"
---

# Go rules

- `gofmt`/`goimports` clean; `go vet` and `golangci-lint` (errcheck, staticcheck, gosec,
  govet, revive) pass in CI; `go mod tidy` leaves no diff.
- Errors are values: wrap with `%w` and context, check every error, no `panic` outside `main`
  initialization; sentinel errors exported when callers must branch on them.
- `context.Context` first parameter on anything that does I/O; timeouts/cancellation respected;
  no goroutine without an owner and a way to stop it.
- Structured logging (`log/slog`); no secrets in logs; metrics (Prometheus) and traces
  (OpenTelemetry) for services.
- Tests: table-driven, `t.Run` subtests, `-race` in CI, `testing/httptest` for handlers,
  integration tests behind a build tag or an env flag.
- Binaries: small static builds (`CGO_ENABLED=0`, `-ldflags "-s -w"`), version injected at build,
  `distroless` or `scratch` images.
- Kubernetes operators/controllers: idempotent reconcile, owner references, finalizers only when
  external cleanup is required, status conditions updated.

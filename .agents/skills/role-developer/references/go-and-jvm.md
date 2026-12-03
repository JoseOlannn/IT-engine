# Go and JVM services — idioms

## Go
- Layout: `cmd/<binary>/main.go`, `internal/<domain>/`, `pkg/` only for intentionally public
  code; `go.mod` at the root; `Makefile` with `lint`, `test`, `build`.
- Errors: `fmt.Errorf("doing x: %w", err)`; sentinel errors for branching; no panics in libraries.
- Context everywhere; `http.Server` with timeouts; graceful shutdown on SIGTERM; `slog` logging;
  Prometheus metrics; OpenTelemetry traces.
- CLIs with `cobra`/`flag`; `--dry-run` for mutations; config via env + flags (`viper` optional).
- Tests: table-driven, `-race`, `httptest`, golden files for serializers; integration behind a
  build tag.
- Build: `CGO_ENABLED=0 go build -ldflags "-s -w -X main.version=$(git describe)"`; distroless image.
- Kubernetes clients: `client-go` with informers for watches; operators with controller-runtime;
  reconcile idempotent, requeue with backoff.

## Java / Kotlin (Spring Boot)
- Layout: hexagonal or layered (`api`, `service`, `domain`, `infra`); constructor injection;
  records/data classes for DTOs; MapStruct or manual mappers.
- Config: profiles (`application-<env>.yml`), secrets via environment/vault, no secrets in YAML.
- Resilience: Resilience4j (timeouts, retries, circuit breakers) at integration points;
  `@Transactional` boundaries explicit; optimistic locking with `@Version`.
- Observability: Micrometer metrics, Actuator health/readiness on the management port, structured
  logs with MDC correlation ids, OpenTelemetry agent for traces.
- Tests: JUnit 5, Mockito for units, `@SpringBootTest` sparingly, Testcontainers for DB/Kafka,
  contract tests (Spring Cloud Contract / Pact) for integrations.
- Build: Maven/Gradle wrapper, BOM-managed versions, reproducible builds, Jib or multi-stage
  Dockerfile with a JRE base, `-XX:MaxRAMPercentage=75`.

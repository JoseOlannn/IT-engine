# Design, review and refactor checklists

## Design checklist (before code)
1. Problem statement in one sentence; the spec requirement it serves (FR-n).
2. Interface first: request/response or event schema, error taxonomy, versioning strategy.
3. Data ownership: which component is the source of truth; how others get the data (query,
   event, replication); consistency expectations (strong, eventual) stated.
4. Failure modes table: dependency down, slow, partial, duplicate, out of order → behaviour.
5. Idempotency and retries: natural keys or idempotency tokens; at-least-once consumers
   deduplicate.
6. Capacity: expected load, growth, limits (payload sizes, rate limits, batch sizes).
7. Observability: what metric/log/trace proves it works in production.
8. Security: authn/authz at the boundary, input validation, secret handling, audit events.
9. Rollout: feature flag or dark launch? backward compatibility? rollback path?
10. Simplicity gate: could a smaller design satisfy the spec? Why not?

## Code review checklist (ranked)
1. **Correctness**: logic errors, off-by-one, nullability, error paths swallowed, race
   conditions, time zones, encoding, integer overflow, floating money.
2. **Security**: injection (SQL/command/path), SSRF, deserialization, authz checks missing,
   secrets in code/logs, unsafe defaults, dependency risk.
3. **Reliability**: missing timeouts/retries, unbounded queues or memory, N+1 queries, blocking
   calls on hot paths, resource leaks (connections, files, goroutines/threads).
4. **Data**: migrations backward compatible, indexes for new predicates, transactions scoped,
   soft-delete and audit respected.
5. **Tests**: new logic covered, edge cases, regression test for the bug, tests deterministic.
6. **Maintainability**: naming, function size, duplication, comments explain why, public API
   documented.
7. **Style**: only what linters do not catch.

Report format: `severity · path:line · what · why · minimal fix`. Reviewers flag only gaps that
affect correctness, security or stated requirements; style nits are optional.

## Refactor playbook
- Characterize first: tests around current behaviour (golden/approval tests if none exist).
- Strangler pattern for large replacements: route a slice of traffic/paths to the new code behind
  a flag; measure; expand; remove the old path.
- One refactor per PR, no feature changes mixed in; ≤ 400 lines.
- Keep the public interface stable; deprecate with warnings and a date before removing.
- Measure before/after (latency, memory, query counts) and record it.

## API design quick rules
- Resources as nouns, verbs in HTTP methods; consistent plural paths; versioned (`/v1/`).
- Pagination (cursor for feeds), filtering, sorting explicit; limits enforced server-side.
- Errors: stable shape `{"error": {"code", "message", "details"}}` with documented codes.
- Idempotent PUT/DELETE; POST with idempotency keys for payments/orders.
- Timeouts and rate limits documented; auth via bearer/OIDC; CORS explicit.
- Events: schema versioned, producer owns schema, include `event_id`, `occurred_at`,
  `correlation_id`; consumers tolerate unknown fields.

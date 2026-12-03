---
name: testing-strategy
description: "Decide test depth (quick, unit, deep) per component from criticality and complexity, design the test plan, and define efficiency checks for code that runs at scale — for applications, IaC, Kubernetes, pipelines, scripts and data. Use when planning phase 6, when asked \\\"how should we test this\\\", or whenever tests must be written or a verification command chosen."
---

# testing-strategy

> Harness root (templates, phase files, `routing.yaml`, guardrail documents): check `harness/` in the current workspace first; if absent (global plugin mode), read from `~/.gemini/config/plugins/it-engine-lab/harness/`. Project artifacts (`harness/state/`, `harness/specs/projects/`, `harness/feedback/LESSONS.md`) always live in the active project.


Depth matrix and per-technology checks: `references/depth-matrix.md` (read the rows you need).
Acceptance on the running system, per surface (UI, API, data, pipeline, IaC, CLI) — what the
`evaluator` runs from criticality medium: `references/acceptance-by-surface.md`.

Procedure
1. Classify each component: criticality (from the spec) × complexity (logic density,
   integrations, concurrency, data volume). Map to depth: **quick** (syntax, lint, type, dry-run,
   smoke), **unit** (logic + edge cases), **deep** (integration/contract/e2e, load, security,
   chaos/DR for critical).
2. Choose the verification command for every task (`tasks.md: verify:`) — one command that exits
   non-zero on failure. Prefer the project's existing runner.
3. Write `test-plan.md` from the template: rows with component, type, command, expected result,
   evidence location. Expensive rows (load, chaos, anything touching shared infra) are marked for
   confirmation.
4. Writing tests: unit tests first (empty, boundary, error, concurrency); integration against
   real environments where they exist (Testcontainers, kind/MicroK8s, localstack only when the
   real service cannot be used); contract tests from the API/event schemas; regression test for
   every bug fixed.
5. Efficiency for code at scale: measure before optimizing — timings, `EXPLAIN ANALYZE`, memory,
   image size, cold start, plan resource counts; record numbers in `test-plan.md` (efficiency table); optimize the
   top item only.
6. Evidence rule: a row is passed only with the command output (or CI URL). `not run — reason`
   is honest; "passed" without output is not acceptable.

Coverage thresholds: core modules ≥ 80 % (medium+), ≥ 90 % for critical money/data paths;
coverage never decreases in a PR.

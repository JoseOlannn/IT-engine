# IT-ENGINE `v9.0` Beta — End-to-End Integration Results

Fecha: `2026-12-30` · Script: `research/v9/validation/run_e2e_validation.py` · Evidencia: `research/v9/evidence/e2e-validation.json`.

## Resultado: **`6/6 passed`**

| # | Flujo End-to-End | Resultado | Evidencia real |
|---:|---|---|---|
| 1 | `CLI → Core → Planner → Execution → Verifier` | **PASS** | `harness_cli.py v9 plan|verify` (`3` tareas, static `ok=true`) + `DagOrchestrator` (`COMPLETED`) |
| 2 | `HTTP → Core → resultado + CSRF` | **PASS** | `GET /api/v9/status` (`ok=true`), `POST /api/v9/plan` (`3` tareas), `Origin: https://evil.example` → **`HTTP 403`** |
| 3 | `MCP → Core → resultado` | **PASS** | `office_audit(op=v9_status|v9_verify)` + `office_action(op=v9_plan)` (`isError=false`) |
| 4 | `Memoria → persistencia → recuperación` | **PASS** | Escritura `verified_solution`, recarga de disco y consulta por texto (`hits=1`, `evidence_id=EV-E2E`) |
| 5 | `Router → OutcomeTracker → fallback` | **PASS** | Tras `2` fallos de `economy_model`, `AdaptiveIntelligenceRouter` lo excluye y usa fallback |
| 6 | `Checkpoint → interrupción → reanudación` | **PASS** | Omite `A` completada (`counts={A:1, B:2}`, `skipped=["A"]`) |

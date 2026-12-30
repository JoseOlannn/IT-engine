# IT-ENGINE v9.0 — Benchmark Results (Alpha + Beta Integrado)

Evidencias JSON reproducibles:
- Prototipo Alpha (10 categorías): `research/v9/evidence/benchmark-results.json`
- Runtime integrado Beta (`scripts/v9_*.py`): `research/v9/evidence/integrated-v9-benchmark.json`

## 1. Benchmark Integrado Beta (`v8.3.0` vs `v9.0.0-beta.1`)

| Categoría | Modo | Resultado medido |
|---|---|---|
| **Integrated Repo Intelligence** | `measured_offline` | `83` archivos `.py`, **`0` ciclos AST**, cold `8,524.8 ms` → warm **`277.1 ms`** (`cache_hit=true`), **`99.92%` reducción** de contexto |
| **Repo-Aware Task Planning** | `measured_offline` | `3` tareas (`T1_ANALYZE → T2_IMPLEMENT → T3_VERIFY`), **`0` ciclos**, `3` olas conflict-safe |
| **Static Security & AST Verification** | `measured_offline` | `6/6` módulos `scripts/v9_*.py`, **`0` issues**, `ok=true` |
| **Self-Healing with Tamper Rejection** | `measured_offline` | `ok=true`, `attempts=2`, **`tamper_rejected_attempt_1=true`** |
| **Routing & MCP Contract** | `measured_offline` | `v8`: `T1` → `v9`: **`deterministic_tool` (`$0.0/1K`)** · MCP: **`4` compactos (`297 B`) / `20` legacy** · `docker_available=false` |
| **Live External LLM Calls** | `not_available` | **`not_executed_no_credentials`** (no simulado) |

## 2. Resumen Alpha (`10/10` categorías previas)

Preservado en `evidence/benchmark-results.json`: `Issue Resolution` (`558.3 ms`, `$0.0`), `Greenfield` (`10` estados, `4.7 ms`), `Frontend` (`99.92%` red.), `Refactoring` (`waves=[["R1","R3"],["R2"]]`, riesgo `high`), `Debugging` (repro previa + rollback), `Testing` (`TAMPERING_DETECTED`), `Security` (`4/4` bloqueados, `0` violaciones), `Repo Understanding` (`77` archivos, `1,437.4 ms → 96.2 ms`), `Long-Horizon` (contradicciones + `$0` lint), `Recovery` (`0` duplicados).

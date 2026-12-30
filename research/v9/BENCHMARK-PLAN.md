# IT-ENGINE v9.0 — Benchmark Plan (Fase 9)

- **Script reproducible:** `research/v9/prototype/benchmarks/run_v9_benchmarks.py`
- **Evidencia generada:** `research/v9/evidence/benchmark-results.json`
- **Baseline comparado:** `IT-engine v8.3.0` (`2ba2e33836c46b66d5c7818b433dff32d7a39ac9`) vs `v9.0.0-alpha.1`.

## Categorías (10/10)

1. `Issue Resolution` (`offline_deterministic`)
2. `Greenfield Development` (`offline_deterministic`)
3. `Frontend Engineering` (`offline_deterministic`)
4. `Refactoring` (`offline_deterministic`)
5. `Debugging` (`offline_deterministic`)
6. `Testing` (`offline_deterministic`)
7. `Security` (`offline_deterministic`)
8. `Repository Understanding` (`offline_deterministic`)
9. `Long-Horizon Engineering` (`mock_provider_routing_comparison`)
10. `Recovery and Resume` (`offline_deterministic`)

## Reglas de Honestidad Experimental

- Separación explícita entre `offline_deterministic` (`9`), `mock_provider_routing_comparison` (`1`) y `real_external_llm` (`not_executed_no_credentials`).
- Prohibido presentar capacidades de mocks como integraciones cloud en vivo.
- Las 10 categorías miden **capacidades estructurales, verificabilidad, seguridad, eficiencia y recuperación**, no puntuaciones de un LLM frontier externo.

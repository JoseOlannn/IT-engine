# ADR-007 — Integración de `v9.0 Beta` en `scripts/`, CLI `v9` y Oficina Virtual

- **Estado:** Aceptado (`2026-12-30`, local sin commit/tag)
- **Contexto:** Tras validar el prototipo aislado `v9.0.0-alpha.1` (`13/13 PASS`, `10/10` categorías), se promovió la capacidad real al runtime principal sin romper la compatibilidad con `v8.3.0`.
- **Decisión:**
  1. Consolidar `v9.0` en **6 módulos stdlib** bajo `scripts/`: `v9_security.py`, `v9_intelligence.py`, `v9_memory.py`, `v9_verifier.py`, `v9_router.py` y `v9_core.py` (registrados en `RUNTIME_SCRIPT_FILES`, `43 → 49` scripts runtime; **`HARNESS_VERSION` se mantiene en `"8.3.0"`** porque `v9.0` aún es Beta local).
  2. Exponer CLI `it-engine v9 <status|plan|context|impact|cycles|route|memory|verify|audit|costs>`.
  3. Añadir bloque `"v9"` (caché TTL `30s`) en `office_data.py`, `3` operaciones internas (`office_v9_status`, `office_v9_plan`, `office_v9_verify`) y `3` rutas HTTP (`/api/v9/status`, `/api/v9/plan`, `/api/v9/verify`) manteniendo **exactamente `4` herramientas MCP compactas (`< 400 B`) y `20` legacy**.
  4. Preservar `research/v9/prototype/` y `evidence/benchmark-results.json` intactos como histórico Alpha.
- **Consecuencias:** (+) `v9.0` ya es utilizable vía CLI/API/MCP real y cubierto por el Bloque #36 de `test_v6_features.py`. (+) `0` ciclos AST, `0` dependencias nuevas, `0` rupturas de contrato `v8.3.0`. (-) Aún sin daemon Docker activo en host ni benchmarks con LLMs cloud reales.

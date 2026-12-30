# IT-ENGINE v9.0 — Final Consolidated R&D Report

## A. Dictamen

**`READY FOR v9.0 ALPHA`**

Todos los pilares arquitectónicos de `v9.0` existen como código real ejecutable en `research/v9/prototype/it_engine_v9/` (**10 módulos**, **100% Python stdlib**, **0 ciclos AST**, **13/13 pruebas PASS**, **10/10 categorías de benchmark ejecutadas**), preservando `v8.3.0` (`2ba2e33`) **100% intacto**. No se declara `BETA` ni `RC` porque falta (1) ejecución real con daemon Docker activo / MicroVM, (2) integración con `harness_cli.py` y la Oficina Virtual, y (3) benchmarks con proveedores LLM en vivo.

## B. Resumen por Subsistema

- **`COMPLETED`:** Baseline forense, Investigación + 6 ADRs, Autonomous Engineering Core, Project Intelligence, Independent Verifier, Persistent Engineering Memory, Self-Healing Engine, Adaptive Router, Security L0–L3, Control Center CLI/JSON.
- **`PARTIALLY IMPLEMENTED`:** Execution Fabric (`LocalIsolatedBackend` verificado; `DockerBackend` implementado con probe real, `docker_avail=False` en este host).
- **`BLOCKED`:** Benchmarks contra LLMs cloud reales (`not_executed_no_credentials`).

## C. Defectos Encontrados y Corregidos Durante la Propia Validación `v9.0`

1. **`security.py` regex `rm -rf /`:** `\b` tras `/` impedía coincidir; corregido con lookahead `(?=\s|$|;|&|\|)`.
2. **`security.py` `authorize()` en `L2`:** ejecutaba `resolve_jailed_path()` sobre cadenas de comando completas (bloqueaba `python.exe` con `exit 126`); acotado correctamente a `L1_EXPERIMENTAL_WRITE`.
3. **`test_v9_suite.py` y `run_v9_benchmarks.py`:** `REPO_ROOT` corregido de `parents[3]` (`research/`) a `parents[4]` (raíz real del repo).
4. **`run_v9_benchmarks.py`:** corregida lectura de tupla devuelta por `routing_engine.classify_work()`.

## D. Comparación Clave `v8.3.0` vs `v9.0.0-alpha.1`

Ver detalle completo en `BENCHMARK-RESULTS.md` y `evidence/benchmark-results.json`:
- Ciclo de vida: `5` estados → **`10` estados** con bloqueo pre-ejecución de archivos solapados.
- Verificación: self-report / `exec-test` → **`IndependentVerifier`** con `SELF_APPROVAL_BLOCKED` y `TAMPERING_DETECTED` (SHA-256).
- Reparación: inexistente → **`SelfHealingEngine`** (reproducción obligatoria + rollback automático + memoria verificada).
- Inteligencia de repo: sin caché unificada → `77` archivos escaneados en `1,437.4 ms` cold / **`96.2 ms` warm**, **`99.92%` reducción** en recuperación selectiva.
- Routing: `lint → T1` → **`deterministic_tool` (`$0.00/1K`)**.
- Seguridad: `deny/force_ask/allow` → **`L0–L3`** con token `L3` SHA-256 de un solo uso y guarda anti-deserialización (`4/4` sondas bloqueadas).

## E. Siguiente Paso Recomendado (sin ejecutar automáticamente)

Iniciar **`v9.0 BETA`** integrando opt-in (`IT_ENGINE_LAB_V9_ENGINE=1`) en `scripts/`, añadiendo soporte JS/TS a `ProjectIntelligence`, validando `DockerBackend` en runner Linux con Docker activo y ejecutando una muestra acotada de benchmarks contra 1 proveedor real autorizado.

# IT-ENGINE v9.0 — Implementation Status (Actualizado a `BETA` integrada)

| Subsistema | Estado | Ubicación integrada | Evidencia real | Limitación principal |
|---|---|---|---|---|
| **Autonomous Engineering Core (`10` estados + `TaskPlanner` + DAG conflict-safe)** | **`Implementado`** | `scripts/v9_core.py` | Bloque #36 + `it-engine v9 plan` (`3` tareas, `0` ciclos) | Checkpoints JSON locales (no distribuido) |
| **Project Intelligence Engine (AST + caché + ciclos + riesgo + `intel_scanner`/`intel_impact`)** | **`Implementado`** | `scripts/v9_intelligence.py` | `83` archivos `.py`, `0` ciclos, `99.92%` reducción contexto | Fallback multi-lenguaje delega a `v8.3.0` |
| **Persistent Engineering Memory (`7` stores + provenance + TTL + contradicciones)** | **`Implementado`** | `scripts/v9_memory.py` | Bloque #36 + `test_v9_suite.py` (`PASS`) | Búsqueda léxica (sin embeddings) |
| **Independent Verification Engine + Static Checks + Anti-Tamper** | **`Implementado`** | `scripts/v9_verifier.py` | `6/6` módulos `v9_*.py` `0` issues + `TAMPERING_DETECTED` | Requiere `protected_tests` explícitos |
| **Self-Healing Engine (`8` etapas + rollback aislado)** | **`Implementado`** | `scripts/v9_verifier.py` | `ok=true`, `attempts=2`, tamper intento 1 revertido | Generador de parches desacoplado de LLM cloud |
| **Adaptive Model & Tool Router (deterministic-first + `OutcomeTracker`)** | **`Implementado`** | `scripts/v9_router.py` | `lint → deterministic_tool` (`$0.0/1K` vs `T1`) | Cloud marcado `unverified_external_no_credentials` |
| **Security & Policy Enforcement (`L0–L3` + Audit JSONL)** | **`Implementado`** | `scripts/v9_security.py` | Bloqueo `../`, `sk-...`, `rm -rf /`, `__reduce__`, token L3 one-shot | — |
| **Execution Fabric (`LocalIsolatedBackend` + `DockerBackend`)** | **`Parcial`** | `scripts/v9_security.py` | `Local` verificado; `docker_available=false` | Daemon Docker apagado en este host; sin MicroVM |
| **Engineering Control Center (CLI `v9` + MCP `4`/`20` + HTTP `/api/v9/*`)** | **`Implementado`** | `harness_cli.py`, `office_mcp_*`, `office_http_server.py`, `office_data.py` | `/api/v9/status`, `/api/v9/plan`, `297 B` MCP schema | Sin panel visual dedicado nuevo en `assets/office/` |
| **Benchmarks contra LLMs cloud reales** | **`Bloqueado`** | `research/v9/evidence/` | `real_external_llm = not_executed_no_credentials` | Requiere API keys pagas autorizadas |

# IT-ENGINE v9.0 — Component Map (Alpha + Beta Integrado)

## Runtime Integrado (`scripts/v9_*.py`, `49` scripts runtime en `harness_meta.py`)

| Módulo | Responsabilidad | Reutiliza de `v8.3.0` |
|---|---|---|
| `scripts/v9_security.py` | `SecurityLevel` (`L0–L3`), `SecurityPolicy`, `LocalIsolatedBackend`, `DockerBackend` | `harness_secrets.detect_secrets_in_text` |
| `scripts/v9_intelligence.py` | `ProjectIntelligence`, caché SHA-256, `detect_ast_cycles`, riesgo y retrieval selectivo | `intel_scanner.analyze_repository`, `intel_impact.analyze_impact` |
| `scripts/v9_memory.py` | `EngineeringMemory` (`7` stores, provenance, TTL, contradicciones, export/delete) | `v9_security` |
| `scripts/v9_verifier.py` | `IndependentVerifier` (anti-self-approval + SHA-256 anti-tamper + static checks) + `SelfHealingEngine` | `v9_memory`, `v9_security` |
| `scripts/v9_router.py` | `AdaptiveIntelligenceRouter` + `OutcomeTracker` (deterministic-first + fallback chain) | Coexiste con `routing_engine.py` |
| `scripts/v9_core.py` | `TaskState` (`10`), `TaskPlanner`, `DagOrchestrator`, `EngineeringControlCenter` | Integra los 5 módulos `v9_*` |

## Puntos de Integración en `v8.3.0`

- `scripts/harness_cli.py`: comando **`it-engine v9 <status|plan|context|impact|cycles|route|memory|verify|audit|costs>`**.
- `scripts/office_data.py`: clave **`"v9"`** en `collect_office_state()` (caché TTL `30s`).
- `scripts/office_mcp_schema.py` + `office_mcp_handlers.py`: `office_v9_status`, `office_v9_plan`, `office_v9_verify` dentro de los **`4` dispatchers compactos (`297 B < 400 B`) / `20` legacy**.
- `scripts/office_http_server.py`: **`GET /api/v9/status`**, **`POST /api/v9/plan`**, **`POST /api/v9/verify`**.
- `research/v9/prototype/it_engine_v9/`: copia histórica Alpha (`10` módulos, `13/13 PASS`).

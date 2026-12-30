# IT-ENGINE v9.0 — Capability Gap (`v8.3.0` → `v9.0`)

| Capacidad | Estado en `v8.3.0` | Brecha real detectada | Solución en `v9.0` (`research/v9/prototype/`) | Prioridad |
|---|---|---|---|---|
| **Task Lifecycle** | Estados básicos de run/gate (`pending/running/completed/failed`) | Sin FSM estricta de 10 estados ni rechazo de transiciones inválidas | `TaskState` (10 estados) + `VALID_TRANSITIONS` en `core.py` | P0 |
| **Ejecución paralela segura** | Detección de conflictos *post-hoc* tras escritura | Dos workers podían editar el mismo archivo en la misma ola | `build_conflict_safe_waves()` con bloqueo de `scope` en `core.py` | P0 |
| **Verificación independiente** | `exec-test` + `evidence.jsonl` (un mismo agente puede reclamar PASS) | Sin separación estricta `producer != verifier` ni bloqueo de modificación de tests (*reward hacking*) | `IndependentVerifier` con SHA-256 `TAMPERING_DETECTED` y `SELF_APPROVAL_BLOCKED` | P0 |
| **Autorreparación controlada** | Inexistente de forma nativa | Sin ciclo `DETECT→REPRODUCE→...→ACCEPT` con rollback automático | `SelfHealingEngine` en copia aislada con rollback ante fallo o tamper | P0 |
| **Memoria con provenance** | `agent-memory/` aislada sin TTL ni contradicciones | Memorias obsoletas podían contaminar decisiones futuras | `EngineeringMemory` (7 stores, provenance, versionado, TTL, contradicciones, bloqueo de secretos) | P1 |
| **Project Intelligence** | `intel_scanner` + `intel_impact` + `slice` sin caché unificada ni *ranking* de contexto por presupuesto | Lecturas manuales o escaneos repetidos | `ProjectIntelligence` (fingerprint SHA-256, `fan_in`/`fan_out`, riesgo, `retrieve_relevant_context` con >80% reducción) | P1 |
| **Routing basado en evidencia** | Heurísticas + 8 estrategias en `harness_universal_config.py` | No penalizaba automáticamente rutas con tasa de fallo real ni priorizaba explícitamente `$0 deterministic_tool` | `AdaptiveIntelligenceRouter` + `OutcomeTracker` (`deterministic_tool` → `local` → `economy` → `high_capacity` → `specialized`) | P1 |
| **Seguridad por niveles** | `deny` / `force_ask` / `allow` + regexes | Sin niveles formales `L0–L3`, token de un solo uso para `L3` ni guarda explícita de deserialización insegura | `SecurityPolicy` (`L0–L3`, token SHA-256 one-shot, path-jail, redacción, deserialización segura) | P0 |
| **Execution Fabric** | Subprocesos locales con Job Object | Sin protocolo común local/Docker ni rollback de snapshot | `ExecutionBackend` + `LocalIsolatedBackend` + `DockerBackend` (probe real sin simular) | P1 |
| **Sandboxing MicroVM (Firecracker/E2B)** | No disponible | Docker compartido no iguala aislamiento MicroVM | Interfaz desacoplada lista; MicroVM diferido a fase futura (sin coste externo) | P3 |

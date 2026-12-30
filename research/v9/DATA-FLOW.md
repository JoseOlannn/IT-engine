# IT-ENGINE v9.0 — Data Flow (Fase 2)

```mermaid
sequenceDiagram
    participant U as Usuario / CLI
    participant CC as ControlCenter
    participant PI as ProjectIntelligence
    participant RT as AdaptiveRouter
    participant OR as DagOrchestrator
    participant SH as SelfHealingEngine
    participant FB as ExecutionFabric
    participant VR as IndependentVerifier
    participant MM as EngineeringMemory
    participant AU as AuditLog (JSONL)

    U->>CC: Solicitud + TaskSpec
    CC->>PI: retrieve_relevant_context(query, max_chars)
    PI-->>CC: Subconjunto rankeado (SHA-256 cached)
    CC->>RT: select(task_kind, complexity, privacy, budget)
    RT-->>CC: RouteChoice ($0 deterministic / local / cloud)
    CC->>OR: run(run_id, tasks, max_workers)
    OR->>OR: detect_cycles() + build_conflict_safe_waves()
    OR->>SH: heal() / execute()
    SH->>FB: create_isolated_copy() + snapshot_files()
    SH->>VR: DETECT_REPRODUCE (debe fallar primero)
    SH->>FB: apply patch (gate SecurityPolicy L1)
    FB->>AU: log allow/deny (redactado)
    SH->>VR: verify(baseline_test_hashes, producer!=verifier)
    alt VERDICT == PASS
        VR-->>MM: store verified_solution + evidence_id
        OR-->>U: COMPLETED + checkpoint.json
    else FAIL o TAMPERING_DETECTED
        SH->>FB: restore_snapshot() (rollback)
        OR-->>U: FAILED / ROLLBACK + evidencia
    end
```

## Reglas de Integridad de Datos

- Ningún payload con secretos (`harness_secrets`) entra a `EngineeringMemory` ni a archivos `L1`.
- Todo archivo de auditoría y memoria se escribe en **UTF-8 / LF** (`newline="\n"`), JSONL append-only.
- Las salidas `stdout`/`stderr` de `ExecutionFabric` pasan por `redact_secrets()` antes de retornar.
- El repo fuente **nunca** es modificado por `SelfHealingEngine`: toda operación ocurre en una copia aislada temporal.

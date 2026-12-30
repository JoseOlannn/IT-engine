# IT-ENGINE v9.0 — Architecture Overview (Fase 2)

Versión experimental: `9.0.0-alpha.1` · Ubicación: `research/v9/prototype/it_engine_v9/` · Dependencias: **0 externas (100% Python 3.11+ stdlib)**.

## 1. Principios de Diseño

1. **Aislamiento total respecto a `v8.3.0`:** cero modificaciones al árbol estable (`2ba2e33`).
2. **Separación de poderes:** el agente productor nunca aprueba su propio resultado (`IndependentVerifier`).
3. **Determinista-primero:** análisis AST, verificación, seguridad y tareas mecánicas corren a `$0.00` antes de invocar un LLM.
4. **Límites explícitos:** FSM de 10 estados, presupuesto USD, iteraciones máximas, cancelación y rollback automático.
5. **Evidencia sobre declaraciones:** distinción estricta `agent_claimed` ≠ `observed` ≠ `independently_verified`.

## 2. Diagrama de Arquitectura

```mermaid
flowchart TD
    User["Usuario / CLI / Control Center"] --> CC["EngineeringControlCenter (control_center.py)"]
    CC --> Core["DagOrchestrator + 10-state TaskLifecycle (core.py)"]
    CC --> Intel["ProjectIntelligence AST + Risk (intelligence.py)"]
    CC --> Mem["EngineeringMemory 7 stores (memory.py)"]
    CC --> Router["AdaptiveIntelligenceRouter (router.py)"]
    Core --> Sec["SecurityPolicy L0-L3 (security.py)"]
    Core --> Heal["SelfHealingEngine (self_healing.py)"]
    Heal --> Fabric["ExecutionFabric Local/Docker (execution_fabric.py)"]
    Heal --> Ver["IndependentVerifier SHA-256 (verifier.py)"]
    Core --> Ver
    Ver --> Mem
    Router --> Tracker["OutcomeTracker (JSONL)"]
```

## 3. Cambios Clave frente a `v8.3.0`

- **Core (`core.py`):** 10 estados formales + `build_conflict_safe_waves()` (serialización pre-ejecución de archivos solapados) + checkpoints JSON reanudables.
- **Intel (`intelligence.py`):** índice AST con fingerprint SHA-256, `fan_in`/`fan_out`, clasificador de riesgo (`low|medium|high|critical`) y recuperación selectiva acotada (`99.92%` reducción medida en el repo actual).
- **Memory (`memory.py`):** 7 stores tipados con provenance, versionado, TTL, contradicciones automáticas y bloqueo de secretos.
- **Verifier (`verifier.py`) + Self-Healing (`self_healing.py`):** reproducción obligatoria antes de parchear, bloqueo SHA-256 anti-*tampering* de pruebas y rollback automático en copia aislada.
- **Security (`security.py`) + Fabric (`execution_fabric.py`):** política L0–L3 con token SHA-256 de un solo uso para L3, env scrubbing y probe real de Docker.
- **Router (`router.py`):** `deterministic_tool` → `local_model` → `economy_model` → `high_capacity_model` → `specialized_agent`, guiado por `OutcomeTracker`.

# IT-ENGINE v9.0 — Technology Decisions (Fase 1)

| Área | Decisión | Alternativas descartadas | Motivo medible |
|---|---|---|---|
| **Runtime base** | **100% Python 3.11+ stdlib** | LangChain, Pydantic AI, AutoGen, FastAPI | Cero dependencias externas, instalación instantánea, reproducibilidad total en 8 runners CI (incl. Alpine `musl`). |
| **Aislamiento de v9.0** | **Espacio experimental `research/v9/prototype/`** | Reescribir `scripts/` in-place sobre `main` | Protege `v8.3.0` (`2ba2e33`) intacto al 100%, `0` regresiones en 292 tests existentes. |
| **Verificación** | **SHA-256 lock en tests + autoridad separada (`IndependentVerifier`)** | Confiar en self-report del LLM | Cierra el vector de *reward hacking* documentado por Berkeley RDI / METR. |
| **Memoria** | **JSONL append-only con índices en memoria, TTL y contradicciones** | SQLite vectorial / Neo4j / Mem0 cloud | Zero deps, auditable en Git/diff, exportable en JSON, bloquea secretos antes de escribir. |
| **Execution Fabric** | **Protocolo `ExecutionBackend` (`LocalIsolatedBackend` + `DockerBackend` opcional)** | E2B cloud (coste), ejecutar directo en repo fuente | Rollback determinista, env scrubbing de secretos, nunca finge disponibilidad de Docker. |
| **Routing** | **Deterministic-first + `OutcomeTracker` JSONL** | Llamar siempre a LLM frontier o router ML | Cero coste en tareas deterministas (`$0.00`), respeta `local_only` y aprende de fallos reales. |
| **Telemetría / Control** | **JSONL compatible con auditoría + CLI JSON (`control_center.py`)** | Servidor Grafana/Langfuse obligatorio | Funciona offline y se puede integrar en la Oficina Virtual existente sin añadir UI redundante. |

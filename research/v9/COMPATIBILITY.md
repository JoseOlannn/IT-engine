# IT-ENGINE v9.0 — Compatibility Audit vs `v8.3.0` (Beta Integrado)

| Componente | Clasificación | Evidencia |
|---|---|---|
| `AGENTS.md`, `CONSTITUTION.md`, `.agents/` (`17` agentes, `59` skills, `11` reglas) | **`COMPATIBLE`** | Sin cambios estructurales; `drift = 0` (`209` archivos) |
| `harness_meta.HARNESS_VERSION` (`8.3.0`) | **`COMPATIBLE`** | Conservada en `8.3.0`; `RUNTIME_SCRIPT_FILES` ampliado `43 → 49` |
| `scripts/harness_cli.py` (comandos `v8.3.0`) | **`COMPATIBLE`** | Solo se añadió subcomando aditivo `v9` |
| MCP compact (`4` tools) / legacy (`20` tools) | **`COMPATIBLE`** | `297 B < 400 B` descripciones compactas; `20` legacy intactas |
| Oficina Virtual (`assets/office/`, `19` módulos `< 220L`) | **`COMPATIBLE`** | Bloque JSON `"v9"` aditivo en `/api/state` y `/api/v9/*` |
| `scripts/harness_orchestrator.py` / `intel_*` / `harness_memory.py` | **`COMPATIBLE`** | Coexistencia limpia; `v9_intelligence` delega en `intel_scanner`/`intel_impact` |
| Plugin local `plugin/it-engine-lab/` y global | **`COMPATIBLE`** | Reconstruido `--standalone` y sincronizado (`drift = 0`) |
| `DockerBackend` | **`COMPATIBLE WITH ADAPTER`** | Probe real implementado; `docker_available = false` en este host |
| MicroVM (Firecracker / E2B) | **`NOT SUPPORTED`** | Requiere infraestructura externa |

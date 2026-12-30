# ADR-006 — Política de Seguridad L0–L3 y Execution Fabric

- **Estado:** Aceptado (`2026-12-30`)
- **Contexto:** Las ejecuciones autónomas requieren límites explícitos entre leer, editar en sandbox, ejecutar comandos y realizar acciones externas irreversibles.
- **Decisión:** Adoptar 4 niveles (`L0_READ`, `L1_EXPERIMENTAL_WRITE`, `L2_CONTROLLED_EXEC`, `L3_EXTERNAL_IRREVERSIBLE`) en `SecurityPolicy`: path-jail estricto en `L1`, bloqueo de secretos/deserialización/comandos destructivos en `L1`/`L2`, y token SHA-256 de un solo uso para `L3`. Desacoplar ejecución mediante `ExecutionBackend` (`LocalIsolatedBackend` con env scrubbing + rollback, y `DockerBackend` con probe real del daemon).
- **Consecuencias:** (+) Aísla el repo fuente y elimina tokens filtrados en `env` o logs. (+) Impide ejecución no autorizada de acciones irreversibles. (-) MicroVMs (Firecracker/E2B) quedan fuera de este prototipo local.

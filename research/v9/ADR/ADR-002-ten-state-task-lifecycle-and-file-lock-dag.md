# ADR-002 — Ciclo de Vida de 10 Estados y DAG con Bloqueo de Archivos

- **Estado:** Aceptado (`2026-12-30`)
- **Contexto:** La orquestación paralela en `v8.3.0` detectaba conflictos *después* de escribir archivos y usaba un conjunto reducido de estados.
- **Decisión:** Definir `TaskState` con 10 estados explícitos (`CREATED`, `ANALYZING`, `PLANNING`, `READY`, `RUNNING`, `VERIFYING`, `BLOCKED`, `COMPLETED`, `FAILED`, `CANCELLED`) validados por `VALID_TRANSITIONS`, y agrupar olas paralelas en `build_conflict_safe_waves()` excluyendo tareas con `scope` solapado dentro de la misma ola.
- **Consecuencias:** (+) Previene condiciones de carrera sobre archivos compartidos. (+) Impide saltar a `COMPLETED` sin pasar por `VERIFYING`. (+) Checkpoints JSON permiten reanudar sin re-ejecutar tareas ya completadas.

# ADR-004 — Memoria de Ingeniería Tipada con Provenance, TTL y Contradicciones

- **Estado:** Aceptado (`2026-12-30`)
- **Contexto:** Los agentes pierden contexto entre sesiones o retienen decisiones obsoletas/contradictorias que contaminan el plan.
- **Decisión:** Implementar `EngineeringMemory` con 7 stores tipados (`project`, `adr`, `task`, `error`, `verified_solution`, `user_preference`, `execution_history`), almacenamiento JSONL append-only, `provenance` obligatorio (`source`, `evidence_id`, `commit_sha`), versionado incremental, TTL, detección automática de contradicciones por hash y bloqueo de secretos vía `harness_secrets`.
- **Consecuencias:** (+) Auditoría completa de por qué se recuerda cada hecho. (+) Limpieza segura de entradas caducadas. (-) Búsqueda léxica simple (embeddings/vectores diferidos para evitar dependencias externas).

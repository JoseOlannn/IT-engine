# ADR-003 — Verificador Independiente y Detección de Manipulación de Pruebas

- **Estado:** Aceptado (`2026-12-30`)
- **Contexto:** Estudios recientes de seguridad en benchmarks (Berkeley RDI / METR) demuestran que los agentes pueden alterar pruebas o auto-aprobarse para pasar falsamente.
- **Decisión:** Separar `producer_agent` de `verifier_id` en `IndependentVerifier`, bloquear cualquier intento de auto-aprobación (`SELF_APPROVAL_BLOCKED`) y calcular SHA-256 de `protected_tests` antes y después de cada parche (`TAMPERING_DETECTED`), forzando rollback automático en `SelfHealingEngine`.
- **Consecuencias:** (+) Elimina aprobaciones sin evidencia externa. (+) Detecta y revierte *reward hacking* en tests. (-) Requiere declarar `protected_tests` explícitamente en flujos de reparación.

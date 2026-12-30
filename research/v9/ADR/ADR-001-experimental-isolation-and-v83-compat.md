# ADR-001 — Aislamiento Experimental de `v9.0` y Compatibilidad con `v8.3.0`

- **Estado:** Aceptado (`2026-12-30`)
- **Contexto:** `v8.3.0` (`2ba2e33`) es la versión estable publicada y verificada en 8/8 runners CI. La misión `v9.0` prohíbe modificar la rama `main`, crear commits/tags o romper compatibilidad.
- **Decisión:** Implementar todo el prototipo `v9.0` como paquete independiente `it_engine_v9` bajo `research/v9/prototype/`, reutilizando `scripts/harness_secrets.py` por import limpio en lectura sin alterar ningún archivo rastreado de `v8.3.0`.
- **Consecuencias:** (+) `0` riesgo de regresión en `v8.3.0`. (+) Comparación directa v8.3.0 vs v9.0 en la misma máquina. (-) La integración al CLI principal `harness_cli.py` se pospone hasta la aprobación explícita de `v9.0 BETA`.

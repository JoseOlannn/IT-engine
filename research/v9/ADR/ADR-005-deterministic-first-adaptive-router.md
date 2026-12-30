# ADR-005 — Router Adaptativo Deterministic-First

- **Estado:** Aceptado (`2026-12-30`)
- **Contexto:** Delegar tareas mecánicas a modelos frontier desperdicia presupuesto, latencia y cuota.
- **Decisión:** Ordenar rutas elegibles priorizando `deterministic_tool` (`$0.00`) cuando `deterministic_capable=True`, seguido de `local_model` (`$0.00`), `economy_model`, `high_capacity_model` y `specialized_agent`; excluir rutas que violen `local_only`, presupuesto o tasa histórica mínima (`< 0.50` en `OutcomeTracker`); y etiquetar honestamente `unverified_external_no_credentials` cuando faltan llaves.
- **Consecuencias:** (+) Minimiza gasto LLM sin degradar calidad. (+) Transparencia total sobre qué rutas están verificadas en vivo.

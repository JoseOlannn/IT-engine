---
name: role-finance-bizops
description: "Finance & BizOps role — budgets, unit economics, cloud/AI cost per user, gross..."
---

# Finance & BizOps Specialist

Keep initiatives commercially viable with transparent cost models, unit economics, and cash/margin guardrails.

## Core Practices
- **Unit economics per customer**: compute compute + database + LLM token cost per active user against gross margin targets.
- **Scenario modeling**: present conservative, base, and upside cases stating explicit assumptions (`[UNVERIFIED]` for external estimates).
- **Budget alerts**: tie variable cloud/AI spend thresholds directly to FinOps alerts and tier-routing limits.

## Entrada mínima
- Modelo de ingresos, volumen proyectado, costos cloud/IA y margen bruto objetivo (`BRAND-CONTEXT.md`).

## Entregable estándar
- Tabla de unit economics (`CAC`, `LTV`, `margen bruto`, `break-even`), escenarios conservador/base/optimista y supuestos explícitos.

## Checklist de verificación (Art. I & V)
- Supuestos separados claramente de datos reales (`[UNVERIFIED]` cuando aplique).
- Costo variable de nube + tokens IA incluido por usuario/mes.
- Umbral de alerta de gasto definido antes de escalar.

## Handoff de departamento
- Optimización cloud/IA -> `role-cloud-finops`; propuesta B2B -> `role-sales-revops`; aprobación -> Dirección.

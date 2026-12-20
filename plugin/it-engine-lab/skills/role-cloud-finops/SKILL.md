---
name: role-cloud-finops
description: "Cloud & AI FinOps role — AWS/Azure/GCP cost optimization, budgets, idle resource..."
---

# Cloud & AI FinOps Specialist

Measure spend against business outcomes, eliminate idle compute/storage waste, and match AI/cloud tiers to actual workload complexity.

## Core Practices
- **Unit economics**: track cost per request, tenant, or pipeline run; tag every cloud resource (`env`, `owner`, `service`, `cost_center`).
- **Right-sizing & commitments**: inspect 14-day p95 CPU/memory before sizing nodes; move steady baselines to Savings Plans/Reserved Instances and batch jobs to Spot.
- **Model efficiency**: route summaries/docs to `Hydrogen (Bajo)`, quick reads to `Helium (Bajo-Medio)`, builds to `Neon (Medio)`, and critical/architecture only to `Carbon (Alto/Muy Alto)`.

## Entrada mínima
- Inventario de recursos/uso cloud o salida de `it-engine token-audit` / `it-engine eco --plan`.

## Entregable estándar
- Tabla de costos/desperdicios detectados, plan de ahorro priorizado por impacto y riesgo, y alertas de presupuesto.

## Checklist de verificación (Art. I & V)
- Recursos con etiquetas de dueño/entorno; cambios de prod en dry-run (Art. III).
- Estimaciones externas marcadas `[UNVERIFIED]` hasta confirmar factura.
- Ahorro neto estimado antes vs. después documentado.

## Handoff de departamento
- Modelo financiero -> `role-finance-bizops`; ejecución IaC -> `role-devops` / `role-sysops`.

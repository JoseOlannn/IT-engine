---
name: parallel-workflows
description: >-
  Orchestrate parallel Phase 5 [P] tasks in isolated share workspaces, parallel Phase 6
  review committees (tester + security-reviewer + critic + evaluator), or live behavioural
  evals using Antigravity's native run_workflow engine.
---

# /parallel-workflows — Orquestación Paralela con `run_workflow`

Usa la herramienta nativa `run_workflow` apuntando a los scripts en `harness/workflows/` (o `<plugin_root>/harness/workflows/` en modo plugin):

1. **Fase 5 — Tareas paralelas `[P]` en `tasks.md`** (`phase5_parallel_dev.py`):
   - Lanza cada tarea `[P]` en su propio `implementer` con `workspace="share"` según su tier (`T0`..`T2`) y luego verifica cada contrato de forma independiente en paralelo con `tester`.
   - Llamada: `run_workflow(ScriptPath="harness/workflows/phase5_parallel_dev.py", Args={"slug": "<slug>"}, Description="Parallel Phase 5 [P] tasks")`
2. **Fase 6 — Comité paralelo de validación (`G6`)** (`phase6_review_committee.py`):
   - Lanza simultáneamente `tester`, `security-reviewer`, `critic` y `evaluator` (caja negra; usa el subagente `browser` si hay interfaz web) y calcula el veredicto estricto de `G6` sin promediar criterios.
   - Llamada: `run_workflow(ScriptPath="harness/workflows/phase6_review_committee.py", Args={"slug": "<slug>", "criticality": "medium", "base_commit": "HEAD~1", "start_cmd": ""}, Description="Phase 6 parallel review committee")`
3. **Evaluaciones conductuales** (`behavioural_evals.py` o `python scripts/run_evals_offline.py`):
   - Para chequeo determinista instantáneo sin costo de tokens: `python scripts/run_evals_offline.py`.
   - Para pruebas vivas sobre el modelo: `run_workflow(ScriptPath="harness/workflows/behavioural_evals.py", Description="Live 8-case constitutional evals")`.

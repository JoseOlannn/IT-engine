# Spec — protocol-ux-effort-v43 (IT Engine Lab v4.3.0)

- **Fecha**: 2026-12-02
- **Estado**: Validado (Fase 1-2 G1/G2)
- **Criticidad**: `medium`

## Objetivo y Alcance
1. **Reinicio real de `/protocol` (`G1..G7`)**: garantizar que `harness_cli.py start` y `harness_cli.py reset` reinicien `PROGRESS.md` (`phase: 1`, `gates: {G1..G7: pending}`) y limpien `live-activity.json` (`steps: []`) antes de iniciar un proyecto nuevo, además de documentarlo en `/protocol`.
2. **Desaturación Visual de la Oficina Virtual (`/role-ux-ui` A+B+C)**:
   - **Propuesta A**: Modo `Enfoque` por defecto (etiquetas bajo demanda en activos/hover/seleccionado, atenuación de inactivos) + botón `Todos (42)` y barra superior minimalista (tema cíclico, sin leyenda flotante).
   - **Propuesta B**: `Auto-Sala` para centrar automáticamente la sala donde trabaja el agente activo (se desactiva al arrastrar manualmente).
   - **Propuesta C**: Vista Dual `Estudio 3D` / `Flujo 2D` (`ui-flow.js`) con barra `G1..G7`, medidor de esfuerzo adaptativo y grilla exclusiva de especialistas relevantes.
3. **Esfuerzo Adaptativo por Complejidad (`/role-developer`, `/role-ux-ui`, etc.)**: clasificar automáticamente cada solicitud en `Bajo (T0 · flash_lite)` → `Bajo-Medio (T1_fast · flash)` → `Medio (T1 · flash)` → `Alto (T2 · pro)` → `Muy Alto (T3 · pro + /boost)` aunque se use el mismo rol.

## Criterios de Aceptación
- `harness_cli.py start` y `harness_cli.py reset` dejan `phase: 1` y `G1..G7: pending` (y `--idle` deja `phase: 0 / idle`).
- `/role-developer` clasifica 5 tareas de distinta complejidad en `T0`, `T1_fast`, `T1`, `T2` y `T3` tanto en hooks `PreInvocation` como en `harness_cli.py route`.
- Los **16 archivos** de `assets/office/` miden `< 220` líneas cada uno, tienen **0 emojis**, y superan `render_office_snapshot.py --compact` + `node --check`.

## Critic G2 Review — PASS
- Revisado contra Constitución Art. I–XI y criterios de v4.3.0: alcance sin ambigüedades, reinicio explícito de `G1..G7`, desaturación A+B+C (`< 220` líneas por módulo, 0 emojis) y precedencia adaptativa `T3 -> T2 -> Phase 1-3 -> T0 -> T1_fast -> T1`.

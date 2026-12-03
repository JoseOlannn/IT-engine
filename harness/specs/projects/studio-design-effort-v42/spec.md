# Spec — studio-design-effort-v42 (IT Engine Lab v4.2)

- **Proyecto**: IT Engine Lab v4.2 Studio & Effort (`studio-design-effort-v42`)
- **Fecha**: 2026-12-02
- **Estado**: Aprobado (G1/G2 passed)
- **Criticidad**: `medium`

## Objetivo
1. **Niveles de esfuerzo explícitos (`Bajo` → `Muy Alto`)**: añadir `effort: very_high` (`Muy Alto` en `T3 + /boost`) en `routing.yaml`, propagar `effort` y `effort_es` a `live-activity.json`, `audit.jsonl` y CLI (`models` / `route`), y visibilizar `Modelo · Esfuerzo` en tiempo real en la Oficina Virtual.
2. **Rediseño visual "Anti-IA" (*Architectural Studio*)**: eliminar degradados morado/cian, morado neón en Lab y todos los emojis de la UI/canvas en los 15 componentes (`< 220` líneas c/u). Base neutra Zinc/Stone + roble natural + grafito mate en noche con un solo acento bloqueado (`#0f766e` día / `#2dd4bf` noche) y tipografía editorial tabular.
3. **Expansión del equipo (+3 subagentes, +6 skills)**: pasar de `12 → 15` subagentes (`architect`, `refactorer`, `release-manager`), `37 → 43` skills y `20 → 26` roles especialistas (`role-mobile`, `role-cloud-finops`, `role-observability`, `role-accessibility`, `role-incident-commander`, `role-api-security`), totalizando **42 especialistas** en la Oficina Virtual con puestos `SEAT_SPOTS` sin solape (`dist >= 1.15`).

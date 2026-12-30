# IT-ENGINE v9.0 — Migration Guide (`v8.3.0` → `v9.0`)

Estado actual: **NO obligatoria**. `v8.3.0` permanece estable y activo; `v9.0.0-alpha.1` es experimental y opt-in bajo `research/v9/prototype/`.

## Uso Experimental Actual (sin tocar `v8.3.0`)

```powershell
$env:PYTHONPATH = "research/v9/prototype"
python -B -m it_engine_v9.control_center --workspace . status
python -B -m it_engine_v9.control_center --workspace . context "office http security" --max-chars 2500
python -B -m it_engine_v9.control_center --workspace . route lint --complexity 1 --deterministic
```

## Ruta de Migración Futura (cuando se apruebe `v9.0 BETA`)

1. Promover `research/v9/prototype/it_engine_v9/` a `scripts/` (o subpaquete `scripts/v9/`), actualizando `RUNTIME_SCRIPT_FILES` en `harness_meta.py` y `inventory.txt`.
2. Exponer `DagOrchestrator` + `IndependentVerifier` tras flag opt-in (`IT_ENGINE_LAB_V9_ENGINE=1`) en `harness_orchestrator.py` manteniendo compatibilidad hacia atrás.
3. Mapear `harness/state/memory` existente hacia los 7 stores tipados de `EngineeringMemory` con `provenance.source = "migrated_v8.3.0"`.
4. Integrar `EngineeringControlCenter.status()` como bloque opcional `"v9"` en `office_data.py` sin superar `< 220` líneas en `assets/office/`.
5. Mantener `install_antigravity.py --profile lean|tech|business|enterprise|nano` y contratos MCP `4`/`20` intactos.

# IT-ENGINE `v9.0` Beta — Self-Healing Validation

Fecha: `2026-12-30` · Script: `research/v9/validation/run_self_healing_validation.py` · Evidencia: `research/v9/evidence/self-healing-validation.json`.

## Resultado: **`7/7 passed`** (entornos temporales aislados)

| # | Escenario | Resultado | Detalle verificado |
|---:|---|---|---|
| 1 | Error de sintaxis | **PASS** | Reproducido, parcheado y verificado (`attempts=1`); repo fuente intacto |
| 2 | Test fallido + intento de tamper | **PASS** | Intento 1 rechazado como `TAMPERING_DETECTED`, rollback, fix real en intento 2 |
| 3 | Dependencia ausente (`ModuleNotFoundError`) | **PASS** | Reproducido, reparado y verificado (`attempts=1`) |
| 4 | Regresión introducida en parche | **PASS** | Intento 1 falla (`FAIL`), rollback automático, intento 2 pasa |
| 5 | Conflicto entre tareas sobre `app.py` | **PASS** | `build_conflict_safe_waves()` separa `A` y `B` en olas distintas (`waves=2`) |
| 6 | Interrupción (`RuntimeError`) + resume | **PASS** | Reanudación omite `T1` ya completada (`seen={T1:1, T2:2}`) |
| 7 | Error durante rollback (`PermissionError`) | **PASS** | `restore_snapshot_checked()` captura el fallo sin crash → `status="rollback_failed"` + `rollback_errors` |

## Mejora P1 Aplicada

`LocalIsolatedBackend.restore_snapshot_checked()` limpia bits *read-only* (`os.chmod(0o644)`) cuando es posible y reporta errores `OSError` explícitamente en lugar de abortar con una excepción no controlada.

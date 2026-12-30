# IT-ENGINE `v9.0` Beta — Stabilization Summary & Verdict

Fecha: `2026-12-30`

## Dictamen

**`BETA WITH LIMITATIONS`**

No se declara `RC` ni `READY FOR RELEASE`. La integración `v9.0` Beta en `scripts/` (`6` módulos `v9_*.py`, `49` runtime scripts), CLI `it-engine v9`, MCP (`4` compactos `297 B` / `20` legacy) y HTTP (`/api/v9/*`) está verificada de extremo a extremo y endurecida frente a pruebas adversariales (`33/33 blocked`), con `0` regresiones en la suite completa (`293/293 PASS`).

## Correcciones P1 / P2 Aplicadas en Esta Misión

1. **P1 — JSON Nesting Bomb (`v9_security.py`):** añadido conteo explícito `max_depth=32` (con respeto a strings/escapes) y límite `1 MiB` en `parse_safe_json()`.
2. **P1 — Evasión de comandos y rutas (`v9_security.py`):** bloqueados `rm -fr /`, `rm -r -f ~`, `chmod -R 777 /`, `Remove-Item -Recurse -Force`, `powershell -EncodedCommand`, `cat .env` y bytes nulos `\x00`.
3. **P1 — Autenticidad de evidencias e inyección de `conftest.py` (`v9_verifier.py`, `v9_core.py`):** `IndependentVerifier` rastrea reportes emitidos (`is_authentic_report()`) y detecta archivos nuevos de hooks/tests (`discover_protected_test_files()`); `DagOrchestrator` rechaza reportes falsificados (`FORGED_EVIDENCE_DETECTED`).
4. **P1 — Rollback seguro (`v9_security.py`, `v9_verifier.py`):** `restore_snapshot_checked()` limpia bits read-only y captura `OSError` devolviendo `status="rollback_failed"` sin crash.
5. **P1 — Hardening `DockerBackend` (`v9_security.py`):** añadidos `--name`, `--rm`, `--network none`, `--cap-drop=ALL`, `--security-opt no-new-privileges`, `--pids-limit 64`, `--memory 512m`, `--cpus 1.0` y limpieza `docker rm -f <cid>` en timeout.
6. **P1 — Corrección de métrica `99.92%` (`v9_intelligence.py`):** reemplazado estimado `lines * 38` por conteo exacto de caracteres; ahora separa honestamente **`93.90%` reducción real en selección de archivos** (`1,710,113 → 104,328 chars`) vs **`99.94%` índice simbólico AST** (`1,108 chars`).
7. **P2 — Limpieza (`office_data.py`):** eliminada constante sin uso `_V9_STATUS_CACHE`.

## Evidencia Consolidada

- Auditoría adversarial (`ADVERSARIAL-SECURITY-REPORT.md`): **`33/33 blocked, 0 bypassed`**
- Validación Docker (`DOCKER-VALIDATION.md`): **`8/8` flags hardening**, `daemon_available=false`, plantilla local `research/v9/docker/verify-v9-docker.yml`
- Self-Healing (`SELF-HEALING-VALIDATION.md`): **`7/7 passed`**
- E2E (`END-TO-END-RESULTS.md`): **`6/6 passed`**
- Revalidación Benchmarks (`BENCHMARK-REVALIDATION.md`): **`3` reps**, cold `1,627.6 ms` → warm **`122.2 ms`** (`13.3x`), `93.90%` reducción real de archivos
- Suite completa: **`293 passed, 0 failed`** (`exit=0`)

## Limitaciones que Impiden `RC`

1. Daemon Docker apagado en este host (`docker info` timeout `5s`); la validación en contenedor Linux real requiere ejecutar la plantilla `research/v9/docker/verify-v9-docker.yml` en un runner con Docker activo.
2. Benchmarks contra proveedores LLM cloud de pago no ejecutados (`paid_external_services_used=false`).
3. El working tree contiene modificaciones locales (`v9.0` Beta no commiteado); **no se ejecutó `git add`, `commit`, `push`, `tag`, release ni deploy**.

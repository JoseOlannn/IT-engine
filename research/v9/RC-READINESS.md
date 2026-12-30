# IT-ENGINE v9.0 — RC Readiness Evaluation (`RC-READINESS.md`)

**Fecha:** 2026-12-30  
**Base publicada preservada:** `v8.3.0` (`2ba2e33836c46b66d5c7818b433dff32d7a39ac9`)  
**Motor evaluado:** `v9.0.0-beta.1` (Beta congelada localmente, sin publicar)  
**Dictamen oficial:** **`BETA CONFIRMED`**

> [!IMPORTANT]
> **Estado tras External Linux/Docker Validation & Beta Freeze:** **`BETA CONFIRMED`** (no `RC READY`).
> - `scripts/`, `.agents/`, `plugin/` y `harness/` están **congelados** (`drift_count=0/209`).
> - El host actual es `Windows-2025Server-10.0.26100-SP0` con `docker info` en `timeout_6s`, `wsl --status` en `rc=50` (WSL no instalado) y sin `gh`/`act`/`podman`.
> - **No se simuló Docker ni se aceptaron resultados de Windows como sustituto de Linux.** Todos los runners y el workflow CI (`verify-v9-docker-rc.yml`) quedaron corregidos y listos para ejecución real en Ubuntu.

---

## 1. Criterios para `RC READY`

| # | Criterio Crítico | Estado | Referencia |
|---|---|---|---|
| 1 | `DockerBackend` 7 escenarios reales en Linux (red, FS, caps, cgroup mem/CPU/pids, timeout, recuperación) | **BLOCKED (sin daemon Linux)** | [DOCKER-LINUX-RESULTS.md](./validation/DOCKER-LINUX-RESULTS.md) |
| 2 | `44/44` sondas de seguridad en Linux (symlink real `S40`, sin mock) | **PENDING (Linux)** *(baseline Win: `44/44` con mock `S40`)* | [SECURITY-LINUX-RESULTS.md](./validation/SECURITY-LINUX-RESULTS.md) |
| 3 | Regresión completa sin fallos críticos (`293` tests + `test_v9_suite` + `strict gate`) | **PASS (Win baseline 3x `293/293`) / PENDING (Linux)** | [COMPATIBILITY-LINUX-RESULTS.md](./validation/COMPATIBILITY-LINUX-RESULTS.md) |
| 4 | Compatibilidad CLI/HTTP/MCP/Office/`lean`/`enterprise` en Linux | **PASS (Win baseline `8/8`) / PENDING (Linux)** | [COMPATIBILITY-LINUX-RESULTS.md](./validation/COMPATIBILITY-LINUX-RESULTS.md) |
| 5 | `0` contenedores huérfanos `it-v9-*` tras ejecución real | **PENDING (Linux)** | [verify-v9-docker-rc.yml](./docker/verify-v9-docker-rc.yml) |
| 6 | Artefactos íntegros y reproducibles (SHA-256, `closure-audit.json`, `3/3` backups, `baseline-v8.1.1.json`) | **PASS** | [FINAL-VALIDATION-REPORT.md](./validation/FINAL-VALIDATION-REPORT.md) |
| 7 | Preservación Git (`HEAD == v8.3.0`, `staged == 0`, `modified == 23`, `0` escrituras Git) | **PASS** | `research/v9/evidence/rc/linux-validation-probe-20261230T1917Z.json` |

---

## 2. Mejoras al Harness de Validación Linux (Solo `research/v9/`, Runtime Congelado)
- Wrapper añadido en `research/v9/validation/run_docker_rc_validation.py` delegando a `research/v9/docker/run_docker_rc_validation.py`.
- `run_docker_rc_validation.py` ampliado con metadatos de entorno (`run_id`, OS, kernel, Python, Docker client/server), `cmd`/`exit_code` por escenario y verificación real de cgroups (`memory.max`, `cpu.max`, `pids.max=64`).
- `run_rc_security_audit.py` endurecido: en POSIX prohíbe mockear `Path.is_symlink` en `S40` (falla si no hay symlink real) y soporta `--out` para artefactos etiquetados por ejecución.
- Nuevo `research/v9/validation/run_linux_compatibility.py` con los 12 checks de regresión y compatibilidad (incluyendo `gate check --strict`).
- Workflow local no publicado [verify-v9-docker-rc.yml](./docker/verify-v9-docker-rc.yml) actualizado para ejecutar los 3 scripts con salidas `${GITHUB_RUN_ID}`, aserción de `0` contenedores `it-v9-*` y subida de artefactos.

---

## 3. Baseline Verificado Localmente (Windows `3.14.6` — Sin Re-ejecución)
- **`task-1364.log` ↔ `reproducibility-3x.json`:** `MATCH` exacto (`closure-audit.json`), `3/3` corridas `293/293` (`372.08s`, `320.05s`, `524.71s`), `0` flaky.
- **Determinismo 3x:** `ast_deterministic=true` (`a50fe623b20e7d0b`, `83` archivos, `0` ciclos, `90.38%` selección real / `99.94%` índice resumen) y `router_deterministic=true` (`deterministic_tool`, `$0.0/1K`).
- **Instalaciones y continuidad:** `lean` (`10/6`), `enterprise` (`59/17`), `--ide-into` (`rc=0`), `8/8` continuidad (`80/80 A+`, `drift=0/209`, Office `19` archivos max `214L`, MCP `4/20/27`, `/api/v9/*`).
- **Seguridad Windows:** `44/44 BLOCKED` (`S40` mockeado por privilegio OS; `S43` terminación de proceso nieto `gc_pid=9960` verificada).
- **Omisiones/observaciones:** `WinError 10053` benigno en stderr de `test_v6_features.py`; sin `release/*.zip` local; LLMs cloud sin credenciales.

---

## 4. Comandos Exactos para Desbloquear `RC READY`
```bash
uname -a && python3 --version && docker --version && docker info --format '{{.ServerVersion}}'
docker pull python:3.12-slim
RUN_ID="$(date -u +%Y%m%dT%H%M%SZ)"
PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1 IT_ENGINE_LAB_AUTO_HANDOFF=0 \
  python3 -B research/v9/validation/run_docker_rc_validation.py --image python:3.12-slim --out "research/v9/evidence/rc/docker-linux-${RUN_ID}.json"
PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1 IT_ENGINE_LAB_AUTO_HANDOFF=0 \
  python3 -B research/v9/validation/run_rc_security_audit.py --out "research/v9/evidence/rc/security-linux-${RUN_ID}.json"
PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1 IT_ENGINE_LAB_AUTO_HANDOFF=0 \
  python3 -B research/v9/validation/run_linux_compatibility.py --out "research/v9/evidence/rc/compat-linux-${RUN_ID}.json"
test -z "$(docker ps -aq --filter 'name=it-v9-')" && echo "ZERO_LEAKED_CONTAINERS"
```

---

## 5. Estado Git Separado e Informes Asociados
- `HEAD`: `2ba2e33836c46b66d5c7818b433dff32d7a39ac9` (`== tag v8.3.0`) · `staged`: `0` · `working_tree_modified`: `23` · `baseline-v8.1.1.json`: `INTACT`
- Informes de cierre:
  - [DOCKER-LINUX-RESULTS.md](./validation/DOCKER-LINUX-RESULTS.md)
  - [SECURITY-LINUX-RESULTS.md](./validation/SECURITY-LINUX-RESULTS.md)
  - [COMPATIBILITY-LINUX-RESULTS.md](./validation/COMPATIBILITY-LINUX-RESULTS.md)
  - [FINAL-VALIDATION-REPORT.md](./validation/FINAL-VALIDATION-REPORT.md)

**Dictamen Final:** **`BETA CONFIRMED`**

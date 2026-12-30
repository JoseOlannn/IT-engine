# Docker Linux Validation Results (`DOCKER-LINUX-RESULTS.md`)

**Fecha:** 2026-12-30  
**Estado:** **`NOT EXECUTED — BLOCKED (NO LINUX DOCKER DAEMON)`**  
**Dictamen heredado al cierre:** **`BETA CONFIRMED`** (no `RC READY`)

## 1. Sonda Real del Entorno Actual
- **Host OS:** `Windows-2025Server-10.0.26100-SP0`
- **Python:** `3.14.6`
- **Docker CLI:** `Docker version 29.8.0, build 88096ef` (`C:\Users\jose.olan\AppData\Local\Programs\DockerDesktop\resources\bin\docker.EXE`)
- **Docker Daemon (`docker info`):** `timeout_6s` (`DOCKER_DAEMON_UNAVAILABLE`, `docker_server: ""`)
- **WSL (`wsl --status`):** `rc=50` — *The Windows Subsystem for Linux is not installed.*
- **Alternativas de runner:** `gh=false`, `act=false`, `podman=false`
- **Evidencia de sonda:** [docker-probe-20261230T1917Z.json](../evidence/rc/docker-probe-20261230T1917Z.json) (`SHA-256: d88d6c2e2f65381541549f4149654e8293d9b7d5bdfb3865082eeb5f21842604`)

> **Sin simulación:** No se ejecutaron contenedores reales ni se aceptan los 8 flags de hardening inspeccionados como sustituto de ejecución real.

## 2. Cobertura Preparada (7 Escenarios en `run_docker_rc_validation.py`)
Entrypoint disponible en ambos paths:
- `research/v9/validation/run_docker_rc_validation.py` (wrapper)
- `research/v9/docker/run_docker_rc_validation.py` (implementación reforzada)

| # | Escenario | Qué valida en Linux real | Estado |
|---|---|---|---|
| 1 | `1_normal_isolated_exec` | Ejecución aislada de `unittest` dentro de `python:3.12-slim` | **PENDING (Linux)** |
| 2 | `2_host_fs_isolation` | Archivo centinela del host fuera de `/workspace` invisible (`HIDDEN`) | **PENDING (Linux)** |
| 3 | `3_network_none_enforced` | `--network none` bloquea sockets salientes (`1.1.1.1:53`) | **PENDING (Linux)** |
| 4 | `4_caps_and_nnp_enforced` | `CapEff == 0000000000000000` y `NoNewPrivs == 1` | **PENDING (Linux)** |
| 5 | `5_resource_limit_contained` | cgroups reales (`memory.max`, `cpu.max`=`100000 ...`, `pids.max=64`) + contención de 120 hilos | **PENDING (Linux)** |
| 6 | `6_timeout_cleanup_no_leaks` | Timeout a `2s` en `sleep(60)`, `docker rm -f` y `0` contenedores `it-v9-*` | **PENDING (Linux)** |
| 7 | `7_post_crash_recovery` | Ejecución limpia de seguimiento (`RECOVERED`) tras timeout | **PENDING (Linux)** |

## 3. Ejecución en Runner Linux Real
```bash
uname -a && python3 --version && docker --version && docker info --format '{{.ServerVersion}}'
docker pull python:3.12-slim
PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1 IT_ENGINE_LAB_AUTO_HANDOFF=0 \
  python3 -B research/v9/validation/run_docker_rc_validation.py \
  --image python:3.12-slim \
  --out "research/v9/evidence/rc/docker-linux-$(date -u +%Y%m%dT%H%M%SZ).json"
test -z "$(docker ps -aq --filter 'name=it-v9-')"
```

Workflow CI reproducible (local no publicado): [verify-v9-docker-rc.yml](../docker/verify-v9-docker-rc.yml).

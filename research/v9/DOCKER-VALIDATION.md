# IT-ENGINE `v9.0` Beta — DockerBackend Validation

Fecha: `2026-12-30` · Script: `research/v9/docker/run_docker_validation.py` · Evidencia: `research/v9/evidence/docker-validation.json`.

## Estado Real en Este Host

- **Binario detectado:** `Docker version 29.8.0, build 88096ef` (`C:\Users\jose.olan\AppData\Local\Programs\DockerDesktop\resources\bin\docker.EXE`)
- **Daemon activo:** **`false`** (`docker info` excedió timeout de `5s` — Docker Desktop no está iniciado).
- **Contrato honesto:** `DockerBackend.run_command()` retorna `ok=false, exit_code=127, error_code="unavailable_backend"` sin simular ejecución.

## Hardening Implementado y Verificado (`8/8` flags)

`DockerBackend.build_docker_argv()` en `scripts/v9_security.py` ahora aplica:
- `--name it-v9-<hex>` (limpieza explícita vía `docker rm -f <cid>` en caso de timeout)
- `--rm`
- `--network none`
- `--cap-drop=ALL`
- `--security-opt no-new-privileges`
- `--pids-limit 64`
- `--memory 512m`
- `--cpus 1.0`

## Workflow Reproducible (NO Publicado)

Se preparó la plantilla local **`research/v9/docker/verify-v9-docker.yml`** (fuera de `.github/workflows/`, sin publicar ni ejecutar remotamente) para validar `DockerBackend` en `ubuntu-latest` con Docker real (`python:3.12-slim`, aislamiento de fallo `exit 42`, timeout + limpieza y verificación de `0` contenedores residuales `it-v9-*`).

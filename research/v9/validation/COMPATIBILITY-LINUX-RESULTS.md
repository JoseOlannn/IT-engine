# Linux Compatibility & Regression Results (`COMPATIBILITY-LINUX-RESULTS.md`)

**Fecha:** 2026-12-30  
**Estado:** **`NOT EXECUTED ON LINUX — BLOCKED (NO LINUX RUNNER)`**

> **Regla estricta:** Los resultados previos de Windows (`3x 293/293`, `8/8` continuidad en [reproducibility-3x.json](../evidence/rc/reproducibility-3x.json)) **NO sustituyen** la ejecución requerida en un runner Linux real.

## 1. Runner Automatizado Preparado (`run_linux_compatibility.py`)
Se creó [run_linux_compatibility.py](./run_linux_compatibility.py) (sintaxis verificada con `py_compile`) para ejecutar los 12 controles de compatibilidad y regresión en Linux sin reutilizar cachés:

| # | Check | Resultado Windows (referencia) | Resultado Linux |
|---|---|---|---|
| 1 | `test_v9_suite.py` | `PASS` (`rc=0`, `10.09s`) | **PENDING (Linux)** |
| 2 | `install_antigravity.py --test` (suite `293`) | `3/3 PASS` (`0` flaky) | **PENDING (Linux)** |
| 3 | `install_antigravity.py --check` (doctor) | `PASS` (`rc=0`, `5.84s`) | **PENDING (Linux)** |
| 4 | `run_evals_offline.py` | `PASS` (`rc=0`, `1.25s`) | **PENDING (Linux)** |
| 5 | `harness_cli.py docs audit --json` | `PASS` (`0` issues) | **PENDING (Linux)** |
| 6 | `harness_cli.py gate check --strict` | No incluido en script 3x previo | **PENDING (Linux)** |
| 7 | `harness_cli.py drift --json` | `PASS` (`209`, `drift_count=0`) | **PENDING (Linux)** |
| 8 | `harness_cli.py audit --json` | `PASS` (`80/80 A+`) | **PENDING (Linux)** |
| 9 | CLI `v9 status` / `v9 cycles` | `PASS` (`rc=0`) | **PENDING (Linux)** |
| 10 | HTTP `/api/v9/*` & MCP (`4/20/27`) | `PASS` | **PENDING (Linux)** |
| 11 | Office web hygiene (`19` archivos `<220L`) | `PASS` (max `214L`) | **PENDING (Linux)** |
| 12 | Instalaciones aisladas `lean` (`10/6`) y `enterprise` (`59/17`) | `PASS` (`validate.py rc=0`) | **PENDING (Linux)** |

## 2. Comando Exacto en Runner Linux
```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1 IT_ENGINE_LAB_AUTO_HANDOFF=0 \
  python3 -B research/v9/validation/run_linux_compatibility.py \
  --out "research/v9/evidence/rc/compat-linux-$(date -u +%Y%m%dT%H%M%SZ).json"
```

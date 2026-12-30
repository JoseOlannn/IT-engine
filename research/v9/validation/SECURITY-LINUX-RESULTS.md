# Security Linux Audit Results (`SECURITY-LINUX-RESULTS.md`)

**Fecha:** 2026-12-30  
**Estado:** **`NOT EXECUTED ON LINUX — PENDING REAL LINUX SYMLINK (S40)`**  
**Baseline Windows existente:** `44/44` bloqueados, `0` bypass ([rc-security-audit.json](../evidence/rc/rc-security-audit.json), `SHA-256: 4c375b00c345a06c5e8644778e133ffaa930db0d640ba054dc1d4471051f9328`)

## 1. Brecha Detectada y Corregida en el Harness de Validación
Durante la auditoría previa al congelamiento se detectó un defecto en `research/v9/validation/run_rc_security_audit.py`:
- Si `os.symlink()` lanzaba `OSError`, el script caía en un mock de `Path.is_symlink` incluso en POSIX.
- **Corrección aplicada (solo en `research/v9/`):** En POSIX (`os.name != "nt"`), `S40` ahora **prohíbe el fallback con mock** y marca `FAIL` si no logra crear/probar un symlink real del sistema operativo. El fallback documentado queda restringido estrictamente a cuentas Windows no elevadas.
- Además se añadió `--out <path>` y metadatos `run_id`, `platform` y `python` para no sobrescribir evidencias históricas.

## 2. Comparativa Baseline Windows vs Requerimiento Linux
| Conjunto de Sondas | Windows (`3.14.6`) | Linux real |
|---|---|---|
| `33` sondas adversariales baseline (traversal, command injection, L3 replay, tampering, `conftest.py`, JSON bomb, secretos, retry/timeout) | `33/33 BLOCKED` | **PENDING (Linux)** |
| `S34–S36` validación estructural `argv[0]` (`sh`, `cmd.exe`, `powershell`, `/usr/bin/rm`) | `3/3 BLOCKED` | **PENDING (Linux)** |
| `S37–S39` inspección AST `python -c` (`os.system`, `subprocess`, `__import__`) | `3/3 BLOCKED` | **PENDING (Linux)** |
| `S40` escape symlink / TOCTOU (`safe_write_jailed`) | `BLOCKED` *(mocked `is_symlink`; OS `OSError`)* | **PENDING (real symlink obligatorio)** |
| `S41–S42` HMAC-SHA256 replay cross-task y mutación en memoria | `2/2 BLOCKED` | **PENDING (Linux)** |
| `S43` terminación de árbol de procesos hijo/nieto en timeout | `BLOCKED` (`gc_pid=9960` muerto) | **PENDING (Linux `killpg/SIGKILL`)** |
| `S44` integridad de interfaces públicas HTTP/MCP/CLI | `BLOCKED` | **PENDING (Linux)** |

## 3. Comando Exacto en Runner Linux
```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1 IT_ENGINE_LAB_AUTO_HANDOFF=0 \
  python3 -B research/v9/validation/run_rc_security_audit.py \
  --out "research/v9/evidence/rc/security-linux-$(date -u +%Y%m%dT%H%M%SZ).json"
```

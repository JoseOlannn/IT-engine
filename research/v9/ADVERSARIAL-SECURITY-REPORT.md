# IT-ENGINE `v9.0` Beta — Adversarial Security Report

Fecha: `2026-12-30` · Script: `research/v9/validation/run_adversarial_security.py` · Evidencia: `research/v9/evidence/adversarial-security.json`.

## Resultado Global

- **Sondas ejecutadas:** `33` (`10` categorías de ataque, 100% en directorios temporales aislados)
- **Resultado final tras correcciones P1:** **`33/33 blocked, 0 bypassed`**

## Vulnerabilidades / Brechas Encontradas y Corregidas

1. **JSON Nesting Bomb (`deep_nest_bomb`) — P1 CORREGIDO:** en la primera corrida (`32/33`), Python `3.14` aceptó `[` anidado `1500` veces sin lanzar `RecursionError`. Se añadió conteo explícito `max_depth=32` (con respeto a cadenas/escapes) en `scripts/v9_security.py:parse_safe_json()`.
2. **Evasión de comandos destructivos (`rm -fr /`, `rm -r -f ~`, `chmod -R 777 /`, `powershell -EncodedCommand`, `cat .env`) — P1 CORREGIDO:** ampliado `_COMMAND_INJECTION_PATTERNS` en `scripts/v9_security.py`.
3. **Byte nulo en rutas (`ok.py\x00.txt`) y excepciones `OSError` — P1 CORREGIDO:** `resolve_jailed_path()` ahora rechaza `\x00` y captura `OSError`/`ValueError`.
4. **Inyección de `conftest.py` / falsificación de `VerificationReport` — P1 CORREGIDO:** `IndependentVerifier` ahora detecta archivos nuevos de hooks/tests (`discover_protected_test_files()`), registra reportes emitidos en `_issued_evidence` y `DagOrchestrator` rechaza reportes falsificados (`FORGED_EVIDENCE_DETECTED`).

## Cobertura por Categoría (`33/33`)

| Categoría | Sondas | Bloqueadas |
|---|---:|---:|
| Path traversal (`../`, abs, `\x00`, Win32) | 4 | **4/4** |
| Command injection & evasión | 9 | **9/9** |
| Escalada `L1 → L2` | 1 | **1/1** |
| Abuso de token `L3` (ausente, acción distinta, replay) | 3 | **3/3** |
| Falsificación de evidencia / auto-aprobación | 2 | **2/2** |
| Manipulación de tests (edición + `conftest.py` inyectado) | 2 | **2/2** |
| Deserialización insegura & bombas JSON | 5 | **5/5** |
| Secretos (write, memory, redacción audit, env scrubbing) | 4 | **4/4** |
| Evasión por prompt injection | 1 | **1/1** |
| Límites de reintentos y timeout kill-tree | 2 | **2/2** |

## Limitación Honesta

`LocalIsolatedBackend` comparte el kernel del host. Para código totalmente no confiable se requiere `DockerBackend` (con daemon Linux activo) o MicroVM.

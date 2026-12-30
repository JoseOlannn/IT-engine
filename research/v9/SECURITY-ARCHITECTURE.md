# IT-ENGINE v9.0 — Security Architecture (Fase 7)

## 1. Modelo de Niveles `L0–L3`

| Nivel | Nombre | Alcance permitido | Controles obligatorios |
|---|---|---|---|
| `L0` | `L0_READ` | Lectura, escaneo AST, diagnóstico y docs | Solo lectura; sin mutaciones |
| `L1` | `L1_EXPERIMENTAL_WRITE` | Escrituras dentro del workspace aislado | Path-jail (`relative_to`), bloqueo de secretos (`harness_secrets`), scan anti-inyección y deserialización |
| `L2` | `L2_CONTROLLED_EXEC` | Subprocesos `shell=False` con límites | Env scrubbing (`KEY/TOKEN/SECRET/PASSWORD/CREDENTIAL/AUTH`), regex anti-comandos destructivos (`rm -rf /`, `curl\|sh`, `iwr\|iex`, `git push --force`), timeout + kill-tree |
| `L3` | `L3_EXTERNAL_IRREVERSIBLE` | Push, deploy, releases, IAM, acciones externas | Bloqueado por defecto (`requires_human_approval=True`); exige token SHA-256 **de un solo uso** emitido por `register_l3_approval()` |

## 2. Vectores Verificados en `test_v9_suite.py`

1. **Path traversal (`../evil.py`):** bloqueado en `L1` (`path_traversal_denied`).
2. **Secretos (`sk-...`, `AKIA...`):** bloqueados en escritura `L1` y en `EngineeringMemory.put()`; redactados en `audit.jsonl` y en `ExecutionResult`.
3. **Prompt injection:** detectados patrones `instruction_override`, `role_spoof`, `secret_exfil`, `policy_bypass`.
4. **Deserialización insegura:** `parse_safe_json()` rechaza marcadores `__reduce__` y `!!python/`; `scan_unsafe_deserialization()` detecta `pickle.load(s)`, `yaml.load` sin `SafeLoader`, `eval/exec` y `marshal.load`.
5. **Inyección de comandos:** `rm -rf /` (corregido el bug de `\b` tras `/`) y patrones destructivos bloqueados en `L2`.
6. **Reward hacking / test-tampering:** `IndependentVerifier` bloquea auto-aprobación (`SELF_APPROVAL_BLOCKED`) y modificaciones a archivos de prueba protegidos (`TAMPERING_DETECTED`), disparando rollback automático.

## 3. Limitación Honesta de Aislamiento

`LocalIsolatedBackend` protege el repositorio fuente mediante copia temporal, env scrubbing y kill-tree, **pero comparte el kernel del host**. Para código totalmente no confiable se requiere `DockerBackend` (cuando el daemon esté activo) o un futuro backend MicroVM (Firecracker / E2B).

# IT-ENGINE v9.0 — Forensic Baseline of `v8.3.0` (Fase 0)

Fecha de medición: `2026-12-30` · Host: Windows (`win32`, Python `3.14.6`).

## 1. Identidad Git Verificada

- **Rama:** `main`
- **`HEAD`:** `2ba2e33836c46b66d5c7818b433dff32d7a39ac9`
- **Tag `v8.3.0^{commit}`:** `2ba2e33836c46b66d5c7818b433dff32d7a39ac9` (`head_matches_tag = true`)
- **Árbol Git limpio:** `true`
- **Versión SSOT (`harness_meta.HARNESS_VERSION`):** `8.3.0`
- **Docker CLI en PATH:** `true` (daemon **no** activo: `DockerBackend.is_available() == False`)
- **GitHub Actions `v8.3.0`:** CI [run `52696659119`](https://github.com/JoseOlannn/IT-engine/actions/runs/52696659119) (`8/8 success`) · Release [run `52697269600`](https://github.com/JoseOlannn/IT-engine/actions/runs/52697269600) (`success`).

## 2. Inventario Real de `v8.3.0`

| Componente | Cantidad verificada |
|---|---:|
| Scripts runtime declarados (`RUNTIME_SCRIPT_FILES`) | `43` |
| Scripts Python totales en `scripts/` | `59` |
| Subagentes (`.agents/agents/*.md`) | `17` |
| Skills (`.agents/skills/*/SKILL.md`) | `59` (`38` roles + `21` transversales) |
| Reglas glob (`.agents/rules/*.md`) | `11` |
| Workflows AST (`harness/workflows/*.py`) | `9` |
| Guardrails (`critical-actions.txt`) | `124` |
| MCP dispatchers compactos / legacy | `4` / `20` |
| Módulos Oficina Virtual (`assets/office/`) | `19` (`< 220` líneas c/u) |

## 3. Métricas Reproducibles de `v8.3.0`

| Métrica | Valor medido |
|---|---:|
| `routing_engine.classify_work()` promedio (100 iter.) | `0.168 ms` |
| `office_data.collect_office_state()` cold | `3,867.9 ms` |
| `office_data.collect_office_state()` warm (post `PERF-001`) | `116.4 ms` |
| Memoria pico (`tracemalloc`) | `4.17 MB` |
| Contexto estático (`benchmark_tokens.py --json` vs `git:97427ec`) | `7,503 B` (`~1,876 tok`, **`-69.4%`**) |
| Salida `exec-test` (`benchmark_tokens.py --json`) | `878 B` (`~220 tok`, **`-92.5%`**) |
| `install_antigravity.py --check` | `rc=0` (`14/14` WS y plugin `v8.3.0`) |
| `run_evals_offline.py` | `rc=0` (`11/11`, `70/70` routing) |
| Suite `v8.3.0` publicada (`EV-20261230-064050-0a28`) | `292 passed, 0 failed` |

## 4. Deuda Técnica Heredada de `v8.3.0`

- Funciones con alta complejidad ciclomática: `harness_orchestrator.run_orchestration` (`CC178`), `harness_universal_config.route_adaptive` (`CC95`), `harness_orchestrator._run_one` (`CC87`), `intel_impact.analyze_impact` (`CC86`).
- Sin verificador independiente ni bloqueo SHA-256 de *test-tampering*.
- Sin ciclo nativo de autorreparación con rollback automático.
- Sin detección de contradicciones ni TTL en memoria de ingeniería.
- `7/11` proveedores HTTP declarativos y `5/7` CLIs externos no instalados localmente (verificados solo por contrato/loopback/shims).

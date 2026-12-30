# IT-ENGINE `v9.0` Beta — Benchmark Revalidation

Fecha: `2026-12-30` · Script: `research/v9/validation/run_benchmark_revalidation.py` · Evidencia: `research/v9/evidence/benchmark-revalidation.json`.
Metodología: **`3` repeticiones**, `measurement_type = real_local_measured`, **`paid_external_services_used = false`**.

## 1. Auditoría Honesta del `99.92%` Anterior

La cifra previa **`99.92%`** comparaba el *resumen simbólico AST* (`1,108 chars`) contra una estimación (`lines * 38 = 1,400,832 chars`), lo cual sobreestimaba la reducción si se interpreta como código fuente entregado al modelo. Ahora `v9_intelligence.py` mide **caracteres reales exactos**:

| Métrica exacta (`83` archivos `.py`) | Valor medido |
|---|---:|
| Tamaño exacto del código fuente Python indexado | `1,710,113 chars` |
| **Selección real de 5 archivos completos** (`office_http_server.py`, `office_mcp_server.py`, `office_data.py`, `render_office_snapshot.py`, `routing_engine.py`) | `104,328 chars` (**`93.90%` reducción real**) |
| **Índice simbólico AST** (solo mapa de nombres/líneas, *no* cuerpo del código) | `1,108 chars` (**`99.94%` reducción de índice**) |

## 2. Latencia Cold vs Warm (`3` repeticiones)

| Operación | Cold (mediana) | Warm (mediana) | Speedup |
|---|---:|---:|---:|
| `ProjectIntelligence.scan()` (`83` archivos, `0` ciclos) | `1,627.6 ms` (`[1627.6, 1864.3, 1497.0]`) | **`122.2 ms`** (`[122.2, 132.0, 106.5]`) | **`13.3x`** |
| `v8.3.0` `office_data.collect_office_state()` (post fix ligero) | `3,558.3 ms` | **`70.7 ms`** | **`50.3x`** |

## 3. Routing & Contrato MCP (`100` repeticiones)

- `v8.3.0` `routing_engine.classify_work("lint python files")`: `T1` (`0.053 ms`)
- `v9.0` `AdaptiveIntelligenceRouter.select(deterministic_capable=True)`: **`deterministic_tool` (`$0.00/1K`, `0.014 ms`)**
- MCP: **`4` compactos (`297 B < 400 B`)** / **`20` legacy**.

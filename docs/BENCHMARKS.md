# Equivalence Benchmarks — IT Engine Lab v8.2.0

[`scripts/harness_benchmarks.py`](../scripts/harness_benchmarks.py) ejecuta el **mismo workflow independiente del proveedor** (`analyze → plan → execute → verify → report`) contra múltiples targets (`provider:<id>` o `agent:<id>`) sin alterar la estructura del DAG.

## 1. Separación Honesta de Métricas

Cada resultado clasifica los datos en tres bloques explícitos:
- **`measured`:** `duration_ms`, `stages_completed`, `stages_total`, `success_rate`, `input_tokens`, `output_tokens`, `cost_usd` (solo si el proveedor lo reporta), `retries`, `output_fingerprint` (SHA-256).
- **`estimated`:** solo estimaciones explícitamente etiquetadas (`{}` si no aplica).
- **`unavailable`:** métricas no expuestas (`quality_score`, `local_ram_mb`, y `cost_usd` cuando no existe reporte de coste).

## 2. Política Contra Declaraciones Prematuras

El benchmark **se niega** a declarar un "modelo ganador" cuando:
- Se ejecuta en `dry_run` o `controlled_loopback` (`winner_declaration: "not_declared_no_human_or_real_quality_eval"`).
- No existe una rúbrica de calidad humana o evaluación real (`requires_explicit_quality_rubric`).

## 3. Uso por CLI

```powershell
# Verificar equivalencia estructural offline (0 llamadas externas)
python scripts/harness_cli.py benchmark equivalence "Diseñar API REST" --targets provider:google,provider:openai --dry-run --json
```

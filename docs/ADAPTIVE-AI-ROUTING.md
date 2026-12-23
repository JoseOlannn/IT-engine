# Adaptive AI Routing — IT Engine Lab v8.2.0

El router adaptativo (`route_adaptive` en [`scripts/harness_universal_config.py`](../scripts/harness_universal_config.py)) selecciona el recurso compatible con explicación trazable de cada decisión.

## 1. Compuertas de Seguridad Previas al Scoring

Antes de evaluar cualquier estrategia, el router descarta candidatos que incumplan:
1. **`disabled_by_config`:** proveedor o agente deshabilitado.
2. **`blocked_unauthorized_provider`:** proveedor fuera de `authorized_providers` (cuando la lista está definida).
3. **`blocked_by_local_only_policy`:** recursos remotos cuando `privacy.local_only=true` o `privacy.allow_remote_cloud=false`.
4. **`status_*`:** recursos no `available` (`unavailable`, `incompatible`, `configured_unauthenticated`, etc.).
5. **`missing_capabilities`:** capacidades requeridas ausentes.

## 2. Las 8 Estrategias de Routing

| Estrategia | Criterio principal |
|---|---|
| `manual` | Solo acepta el `target` / `primary_provider` / `primary_agent` indicado por el usuario. |
| `preferred` | Prioriza `role_assignments[role]` y `primary_provider`/`primary_agent`. |
| `capability` | Prioriza cobertura de capacidades requeridas y catálogo del adaptador. |
| `cost_optimized` | Prioriza locales (`is_local`) y `avg_cost_usd` medido (o tier declarado). |
| `quality_optimized` | Prioriza `quality_score` medido si se suministra; nunca inventa métricas. |
| `latency_optimized` | Prioriza `avg_latency_ms` medido si se suministra; si no, favorece rutas locales/HTTP. |
| `local_first` | Prioriza ejecución local (`Ollama` / `LM Studio`) antes de cloud. |
| `hybrid` *(defecto)* | Combina asignación de rol, primario, afinidad local y ajuste de capacidades. |

## 3. Compatibilidad Segura de Fallback (`check_fallback_compatibility`)

Antes de sustituir un proveedor por otro verifica:
- Que `fallback_policy.enabled` esté activo.
- Idempotencia (`idempotent=false` bloquea reintento automático salvo `allow_non_idempotent_retry=true`).
- Privacidad (`local_only`) y autorización (`authorized_providers`).
- Superconjunto de capacidades requeridas.

```powershell
python scripts/harness_cli.py config route --role coding --strategy local_first --json
```

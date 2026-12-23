# User Configuration Guide — IT Engine Lab v8.2.0

## 1. Jerarquía y Precedencia de Configuración

De menor a mayor prioridad:
1. `defaults` (esquema neutral en código)
2. `global` (`~/.it-engine-lab/universal-config.json`)
3. `project` (`<repo>/.harness-universal.json`)
4. `project_local` (`<repo>/.harness-universal.local.json`, ignorado en Git)
5. `workflow` (overrides pasados al ejecutar un workflow)
6. `task` (overrides específicos de una tarea)

## 2. Seguridad de Credenciales

- Nunca guardes API keys en JSON: `save_universal_config()` bloquea secretos y solo acepta referencias seguras en `credential_refs` (`env:VAR`, `keyring:...`, `vault:...`, `1password:...`, `aws-sm:...`).
- Al actualizar un archivo existente se crea respaldo automático `.bak` sin sobrescribir silenciosamente.
- `privacy.telemetry_opt_in` es `false` por defecto (cero telemetría externa).

## 3. Ejemplos Reproducibles

### Usuario con una sola IA (ej. solo Gemini)
```powershell
python scripts/harness_cli.py config set mode single --scope project
python scripts/harness_cli.py config set primary_provider google --scope project
python scripts/harness_cli.py orchestrate workflow "Auditar autenticación" --dry-run --json
```

### Usuario híbrido (Cloud + Local, priorizando local)
```powershell
python scripts/harness_cli.py config set mode hybrid --scope project
python scripts/harness_cli.py config set routing_strategy local_first --scope project
python scripts/harness_cli.py config set privacy.local_only false --scope project
python scripts/harness_cli.py orchestrate workflow "Refactorizar módulo" --mode hybrid --strategy local_first --json
```

### Usuario multiagente estricto solo local
```powershell
python scripts/harness_cli.py config set privacy.local_only true --scope project_local
python scripts/harness_cli.py config diagnose --probe-local --json
```

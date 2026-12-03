# Test Plan — protocol-ux-effort-v43 (v4.3.0)

## Notas de Entorno
- Workspace local sin `.git` inicializado: la auditoría utiliza inspección directa en disco, paridad SHA-256 (`scripts/`, `.agents/`, `plugin/it-engine-lab/`, plugin global) y batería determinista en lugar de `git diff <base>...HEAD`.
- Comportamiento interactivo DOM/Canvas (clics en `Enfoque/Todos`, `Auto-Sala`, `Flujo 2D`, `Dia/Tarde/Noche`) se valida vía inspección de código fuente, marcador en bundle HTML y `node --check` sobre todos los scripts y HTML generado (limitación conocida documentada al no correr Playwright interactivo sobre Antigravity Webview).

## Matriz de Verificación (Fase 6)
| ID | Descripción | Comando | Criterio |
|---|---|---|---|
| TP-01 | Doctor (workspace + plugin) | `python scripts/install_antigravity.py --check` | `14 pass, 0 warn, 0 fail` |
| TP-02 | Suite Hooks + `reset` + Esfuerzo Adaptativo + Oficina 16 módulos `< 220`L / `node --check` | `python scripts/install_antigravity.py --test` | `0 failed` (`>= 206 passed`) |
| TP-03 | Evals Comportamentales | `python scripts/run_evals_offline.py` | `8/8 passed` |
| TP-04 | Ruteo CLI adaptativo en los 5 niveles | `python scripts/harness_cli.py route ...` | `T0/Bajo`, `T1_fast/Bajo-Medio`, `T1/Medio`, `T2/Alto`, `T3/Muy Alto` |
| TP-05 | Render + JS limpio v4.3.0 | `python scripts/render_office_snapshot.py --workspace . --compact --out "$env:TEMP\office_check.html"` | Exit 0, HTML autocontenido y `node --check` PASS |

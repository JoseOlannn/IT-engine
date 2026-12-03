# Test Plan — studio-polish-clean-v44 (v4.4.0)

| Componente | Riesgo / Criticidad | Profundidad | Comando de Verificación |
|---|---|---|---|
| Integridad workspace + plugin + 15 agentes + 43 skills | Media | Unit + Doctor | `python scripts/install_antigravity.py --check` |
| Hooks, `routing_engine.py`, `plugin_data` sync, esfuerzo adaptativo, 17 módulos `<220` | Media | Unit suite completa | `python scripts/install_antigravity.py --test` |
| Reglas de seguridad / 108 guardrails / evals offline | Alta | Eval suite | `python scripts/run_evals_offline.py` |
| Compilación snapshot y sintaxis JS/CSS oficina | Media | Build + Smoke AST + `node --check` | `python scripts/install_antigravity.py --test` y `python scripts/render_office_snapshot.py --compact --out ...` |
| UI en vivo interactiva (`EN VIVO HTTP`, 3D/2D, temas, panel) | Media | Interactive Browser E2E | `harness_cli.py office --serve --port 8765` + subagente `browser` |

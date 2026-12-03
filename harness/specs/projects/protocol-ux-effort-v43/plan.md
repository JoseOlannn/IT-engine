# Plan Técnico — protocol-ux-effort-v43 (v4.3.0)

## Arquitectura y Stack
- **Protocol Driver & CLI**: `scripts/harness_cli.py` (`PENDING_GATES`, `_reset_live_activity_file`, `cmd_reset`, `classify_work`), `scripts/build_antigravity_harness.py` (skills `protocol` y `role-developer`, versión `4.3.0`, `routing.yaml`).
- **Hooks Adaptativos**: `scripts/agy_hooks_src.py` (`classify_task_effort`, `handle_pre_invocation` `[effort]` y directiva `[protocol]`).
- **Oficina Modular (16 componentes `< 220` líneas)**: `assets/office/{components/{topbar,stage}, styles/{base,panels}.css, js/{state,mcp-bridge,life,renderer-agents,ui-panels,ui-flow,main}.js}`, `scripts/render_office_snapshot.py`, `scripts/office_mcp_server.py`.

## Enrutamiento Gemini 4 (`harness/models/routing.yaml`)
- `T0 · Bajo`: `Gemini 4 Hydrogen` (`flash_lite`) — typos, docs, `/retro`.
- `T1_fast · Bajo-Medio`: `Gemini 4 Argon` (`flash`) — búsqueda, SQL S, FinOps, credenciales.
- `T1 · Medio`: `Gemini 4 Neon` (`flash`) — features S/M, UI, tests.
- `T2 · Alto`: `Gemini 4 Carbon` (`pro`) — arquitectura, seguridad, diseño, depuración raíz.
- `T3 · Muy Alto`: `Gemini 4 Carbon (+ /boost)` (`pro`) — crítico `prod`/`iam`/`sev1`/`rollback`.

# IT Engine Lab — VS Code Copilot & Multi-Agent Instructions (v6.2.0)

Aplica las reglas de `CONSTITUTION.md` y el flujo `spec.md -> plan.md -> tasks.md` (`AGENTS.md`).

- **Evidencia obligatoria**: cita `path:line` o salida de comando; si no se verificó, marca `UNVERIFIED`.
- **Secretos**: nunca leas `.env` ni imprimas credenciales; usa `.env.example`.
- **Acciones críticas**: dry-run / plan / diff y confirmación explícita antes de `prod`, `iam`, `delete`, `destroy` o `force-push`.
- **Modelos Gemini 4 (`harness/models/routing.yaml`)**: `Gemini 4 Hydrogen` (`T0`), `Gemini 4 Argon` (`T1_fast`), `Gemini 4 Neon` (`T1`), `Gemini 4 Carbon` (`T2/T3`).

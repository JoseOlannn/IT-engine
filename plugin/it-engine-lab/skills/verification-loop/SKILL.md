---
name: verification-loop
description: "6-phase verification loop (build, types, lint, tests, security, diff) -> PASS/FAIL."
---

# /verification-loop — Bucle Integral de Verificación Pre-PR

Ejecuta verificación secuencial antes de cerrar una feature, refactor o PR:

1. **Build**: compila o empaqueta sin errores (`py_compile`, `npm run build`, `go build`, `cargo check`).
2. **Types**: valida tipado estricto (`mypy`/`pyright`, `tsc --noEmit`) sin ignorar errores.
3. **Lint**: corre linter (`ruff check`, `eslint`, `biome check`) sin tocar archivos de config (`config-protection`).
4. **Tests + Coverage**: ejecuta la suite real (`install_antigravity.py --test`, `pytest`, `vitest`) y verifica `0 failed`.
5. **Security Scan**: confirma `git status`/`git diff` libre de secretos y corre `python scripts/harness_cli.py audit`.
6. **Report**: emite tabla `PASS / FAIL` con evidencia exacta por cada fase.

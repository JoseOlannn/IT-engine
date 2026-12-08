---
name: search-first
description: "Research repo, stdlib, skills and existing tools before writing new code."
---

# /search-first — Investigar Antes de Codificar

Antes de escribir un helper nuevo, dependencia o módulo:

1. **Mapa y búsqueda local**: lee `harness/state/CODEBASE-MAP.md` (o corre `harness_cli.py map`) y busca símbolos existentes (`rg`/`Select-String`) para reutilizar helpers del repo.
2. **Stdlib y reglas**: prioriza biblioteca estándar (Python 3 stdlib, sin dependencias nuevas innecesarias) y revisa `.agents/rules/` + `.agents/skills/`.
3. **Adopta / Extiende / Construye**: si existe una pieza reutilizable, extiéndela en su módulo único (SSOT); solo crea código nuevo tras confirmar el hueco.

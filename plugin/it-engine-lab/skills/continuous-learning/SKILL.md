---
name: continuous-learning
description: "Manage project/global atomic instincts (0.3-0.9), promote and evolve rules."
---

# /continuous-learning — Instintos Atómicos (v2)

Convierte correcciones reales de sesión en reglas reutilizables con confianza `0.3–0.9` sin inflar el contexto:

- **Ver estado**: `python scripts/harness_cli.py instinct status`
- **Registrar / Reforzar**: `python scripts/harness_cli.py instinct add <id> --trigger "..." --action "..." --domain <dom>` y `reinforce <id> --delta 0.1`
- **Promover entre repos** (cuando `confidence >= 0.7`): `python scripts/harness_cli.py instinct promote <id>`
- **Exportar / Importar / Evolucionar clusters (`>= 3`)**: `harness_cli.py instinct export | import | evolve`

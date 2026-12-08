---
name: tdd-workflow
description: "Strict RED -> GREEN -> REFACTOR TDD discipline with failing test first."
---

# /tdd-workflow — Flujo Test-Driven Development

Aplica ciclo estricto **Rojo -> Verde -> Refactor** sin saltarte evidencia:

1. **RED (Prueba que falla primero)**: escribe la prueba unitaria/integración que reproduce el requisito y ejecútala para comprobar que falla por la razón esperada.
2. **GREEN (Implementación mínima)**: escribe solo el código necesario para pasar la prueba sin modificar tests para forzar verde.
3. **REFACTOR (Limpieza verificada)**: elimina duplicación manteniendo todas las pruebas verdes y crea punto de control con `python scripts/harness_cli.py checkpoint create <slug>`.

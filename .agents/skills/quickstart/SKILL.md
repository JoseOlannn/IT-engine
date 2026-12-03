---
name: quickstart
description: "Interactive beginner guide in Spanish — helps any user start using IT Engine Lab in 30 seconds by choosing between /protocol, a direct specialist role, or /virtual-office. Trigger on 'como empiezo', 'guia rapida', 'ayuda herness', or /quickstart."
---

# /quickstart — Guía Express en 30 segundos

Ayuda amigable y sin tecnicismos para usar **IT Engine Lab** de inmediato en cualquier proyecto.

## Pasos

1. Pregunta al usuario con `ask_question` en lenguaje sencillo qué quiere hacer hoy:
   - **Construir algo nuevo o grande** -> recomendar `/protocol "<descripción>"`
   - **Mejorar diseño, pantallas o UX** -> recomendar `Usa /role-ux-ui para ...` o `/role-frontend`
   - **Crear API, base de datos o automatización** -> recomendar `/role-backend-api`, `/role-dba` o `/role-automation`
   - **Encontrar y arreglar un bug difícil** -> lanzar el subagente `debugger` o `/role-developer`
   - **Ver el equipo en 3D** -> recomendar `/virtual-office` o `python scripts/harness_cli.py office --serve --open`
2. Entrega una frase lista para copiar y pegar en el chat y señala las guías en `docs/GUIA-RAPIDA.md` y `docs/CATALOGO-AGENTES.md`.

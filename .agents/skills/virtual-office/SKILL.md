---
name: virtual-office
description: >-
  Open or render the IT Engine Lab Virtual Agent Office ("La Oficina Virtual de Agentes")
  showing all 6 engineering departments, 15 subagents, 26 specialist roles, 7-phase pipeline,
  live steps & model/effort telemetry, task board, and 108 security guardrails. Use whenever the user asks to see the agents,
  office view, dashboard, visual status, or invokes /virtual-office.
---

# /virtual-office — Centro Visual y Oficina de Agentes

Presenta la **Oficina Virtual de Agentes** al usuario usando una de las dos rutas nativas de Antigravity:

1. **Si el servidor MCP `office` está activo en el plugin** (`mcp_config.json`):
   - Llama directamente a la herramienta MCP `open_virtual_office` (pasa `workspace_path` con la ruta actual si aplica) para abrir el panel lateral interactivo **IT Engine Office** (`aux_pane`).
2. **Como Artefacto HTML Interactivo en el chat / panel lateral (siempre disponible)**:
   - Ejecuta el renderizador para generar el HTML actualizado con la telemetría viva del workspace:
     `python scripts/render_office_snapshot.py --out "<artifact_dir>/scratch/office_rendered.html"`
     (o en modo plugin: `python "$env:USERPROFILE\.gemini\config\plugins\it-engine-lab\scripts\render_office_snapshot.py" --out "<artifact_dir>/scratch/office_rendered.html"`).
   - Lee ese archivo generado con `read_file` y escríbelo en `<artifact_dir>/it-engine-office.html` usando `write_file` con `ArtifactMetadata` (`UserFacing: true`, `RequestFeedback: false`, `Overwrite: true`) para que el usuario pueda abrirlo e interactuar directamente en Antigravity.

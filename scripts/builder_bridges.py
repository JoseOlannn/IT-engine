#!/usr/bin/env python3
"""IT Engine Lab — Build-time Multi-IDE & CLI Bridge Generator.

Generates GEMINI.md, .gemini/, .vscode/, .github/, and .cursor/ bridges.
Build-time tool only (NOT part of `RUNTIME_SCRIPT_FILES`). Pure Python 3 stdlib.
Depends only on `harness_meta.HARNESS_VERSION`.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

try:
    from harness_meta import HARNESS_VERSION
except ImportError:
    from .harness_meta import HARNESS_VERSION


def parse_rule_frontmatter_for_bridge(text: str) -> tuple[str, str] | None:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    end_idx = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end_idx is None:
        return None
    globs = "**/*"
    for line in lines[1:end_idx]:
        if line.startswith("globs:"):
            globs = line.split(":", 1)[1].strip().strip('"').strip("'")
            break
    body = "\n".join(lines[end_idx + 1 :]).lstrip("\n")
    return globs, body


def _vs_task(label: str, args_list: list[str], is_bg: bool = False) -> dict[str, Any]:
    task: dict[str, Any] = {
        "label": label,
        "type": "shell",
        "command": "python3",
        "windows": {"command": "python"},
        "args": args_list,
        "problemMatcher": [],
    }
    if is_bg:
        task["isBackground"] = True
    return task


def _write_gemini_bridge(root: Path) -> None:
    gemini_md = (
        f"# IT Engine Lab — Gemini CLI / Multi-IDE (v{HARNESS_VERSION})\n\n"
        "Sigue `CONSTITUTION.md` y `AGENTS.md` (`harness/models/routing.yaml`). Respuesta silenciosa: 3-6 líneas.\n"
        "CLI (`python scripts/harness_cli.py` | `it-engine`): `wizard|ship|doctor|analyze|impact|eval|data|evidence|health|drift|start|gate check|audit|token-audit|handoff|office --serve --open`\n"
    )
    (root / "GEMINI.md").write_text(gemini_md, encoding="utf-8", newline="\n")

    gemini_dir = root / ".gemini"
    gemini_dir.mkdir(parents=True, exist_ok=True)
    gemini_settings = {
        "mcpServers": {
            "it-engine-office": {
                "command": "python",
                "args": [".agents/scripts/office_mcp_server.py"],
                "env": {"ANTIGRAVITY_WORKSPACE": "."},
            }
        },
        "hooks": {
            "BeforeTool": [
                {
                    "matcher": "run_shell_command",
                    "hooks": [{"type": "command", "command": "python .agents/scripts/agy_hooks.py guard-command"}],
                },
                {
                    "matcher": "read_file|write_file|replace",
                    "hooks": [{"type": "command", "command": "python .agents/scripts/agy_hooks.py protect-files"}],
                },
            ],
            "AfterTool": [
                {
                    "matcher": "*",
                    "hooks": [{"type": "command", "command": "python .agents/scripts/agy_hooks.py audit-and-verify"}],
                }
            ],
        },
    }
    (gemini_dir / "settings.json").write_text(json.dumps(gemini_settings, indent=2) + "\n", encoding="utf-8", newline="\n")


def _write_vscode_bridge(root: Path) -> None:
    vscode_dir = root / ".vscode"
    vscode_dir.mkdir(parents=True, exist_ok=True)
    vscode_mcp = {
        "servers": {
            "it-engine-office": {
                "type": "stdio",
                "command": "python",
                "args": [".agents/scripts/office_mcp_server.py"],
            }
        }
    }
    (vscode_dir / "mcp.json").write_text(json.dumps(vscode_mcp, indent=2) + "\n", encoding="utf-8", newline="\n")

    vscode_tasks = {
        "version": "2.0.0",
        "tasks": [
            _vs_task("IT Engine: Asistente Interactivo (wizard)", [".agents/scripts/harness_cli.py", "wizard"]),
            _vs_task("IT Engine: Abrir Oficina 3D", [".agents/scripts/harness_cli.py", "office", "--open"]),
            _vs_task("IT Engine: Oficina 3D en Vivo (--serve)", [".agents/scripts/harness_cli.py", "office", "--serve", "--open"], is_bg=True),
            _vs_task("IT Engine: Salud y Modelos en Vivo (health)", [".agents/scripts/harness_cli.py", "health"]),
            _vs_task("IT Engine: Reporte FinOps (cost-report)", [".agents/scripts/harness_cli.py", "cost-report"]),
            _vs_task("IT Engine: Modelos Gemini 4 y Ruteo", [".agents/scripts/harness_cli.py", "models"]),
            _vs_task("IT Engine: Doctor Self-Check", [".agents/skills/harness-doctor/scripts/validate.py"]),
            _vs_task("IT Engine: Estado del Proyecto", [".agents/scripts/harness_cli.py", "status"]),
            _vs_task("IT Engine: Verificar Compuertas G1-G7 (gate check)", [".agents/scripts/harness_cli.py", "gate", "check"]),
            _vs_task("IT Engine: Auditoria de Tokens (token-audit)", [".agents/scripts/harness_cli.py", "token-audit"]),
            _vs_task("IT Engine: Generar Handoff /compact (handoff)", [".agents/scripts/harness_cli.py", "handoff"]),
            _vs_task("IT Engine: Mapa del Codebase (map)", [".agents/scripts/harness_cli.py", "map"]),
            _vs_task("IT Engine: Presupuesto de Sesion (budget)", [".agents/scripts/harness_cli.py", "budget"]),
            _vs_task("IT Engine: Reporte Ejecutivo (report)", [".agents/scripts/harness_cli.py", "report"]),
            _vs_task("IT Engine: Verificar Drift y Sync (drift)", [".agents/scripts/harness_cli.py", "drift"]),
            _vs_task("IT Engine: Listar Proyectos SDD (projects)", [".agents/scripts/harness_cli.py", "projects"]),
            _vs_task("IT Engine: Replay de Sesion y FinOps USD (replay)", [".agents/scripts/harness_cli.py", "replay"]),
            _vs_task("IT Engine: Auditoria Scorecard /80 (audit)", [".agents/scripts/harness_cli.py", "audit"]),
            _vs_task("IT Engine: Instintos Aprendidos (instinct status)", [".agents/scripts/harness_cli.py", "instinct", "status"]),
            _vs_task("IT Engine: Checkpoints Git (checkpoint list)", [".agents/scripts/harness_cli.py", "checkpoint", "list"]),
            _vs_task("IT Engine: Detectar Modelos Reales (models --detect)", [".agents/scripts/harness_cli.py", "models", "--detect"]),
            _vs_task("IT Engine: Plan Ultra-Eco (eco --plan)", [".agents/scripts/harness_cli.py", "eco", "--plan"]),
            _vs_task("IT Engine: Empresa TI (company show)", [".agents/scripts/harness_cli.py", "company", "show"]),
            _vs_task("IT Engine: Squads Multi-Dept (squad list)", [".agents/scripts/harness_cli.py", "squad", "list"]),
        ],
    }
    (vscode_dir / "tasks.json").write_text(json.dumps(vscode_tasks, indent=2) + "\n", encoding="utf-8", newline="\n")


def _write_copilot_and_cursor_bridges(root: Path) -> None:
    gh_dir = root / ".github"
    gh_dir.mkdir(parents=True, exist_ok=True)
    copilot_md = (
        f"# IT Engine Lab — VS Code Copilot & Multi-Agent Instructions (v{HARNESS_VERSION})\n\n"
        "Aplica las reglas de `CONSTITUTION.md` y el flujo `spec.md -> plan.md -> tasks.md` (`AGENTS.md`).\n\n"
        "- **Evidencia obligatoria**: cita `path:line` o salida de comando; si no se verificó, marca `UNVERIFIED`.\n"
        "- **Secretos**: nunca leas `.env` ni imprimas credenciales; usa `.env.example`.\n"
        "- **Acciones críticas**: dry-run / plan / diff y confirmación explícita antes de `prod`, `iam`, `delete`, `destroy` o `force-push`.\n"
        "- **Modelos Gemini 4 (`harness/models/routing.yaml`)**: `Gemini 4 Hydrogen` (`T0`), `Gemini Helium` (`T1_fast`), `Gemini 4 Neon` (`T1`), `Gemini 4 Carbon` (`T2/T3`).\n"
    )
    (gh_dir / "copilot-instructions.md").write_text(copilot_md, encoding="utf-8", newline="\n")

    instr_dir = gh_dir / "instructions"
    if instr_dir.exists():
        shutil.rmtree(instr_dir)
    instr_dir.mkdir(parents=True, exist_ok=True)

    cursor_dir = root / ".cursor"
    cursor_dir.mkdir(parents=True, exist_ok=True)
    cursor_mcp = {
        "mcpServers": {
            "it-engine-office": {
                "command": "python",
                "args": [".agents/scripts/office_mcp_server.py"],
            }
        }
    }
    (cursor_dir / "mcp.json").write_text(json.dumps(cursor_mcp, indent=2) + "\n", encoding="utf-8", newline="\n")

    cursor_rules = cursor_dir / "rules"
    if cursor_rules.exists():
        shutil.rmtree(cursor_rules)
    cursor_rules.mkdir(parents=True, exist_ok=True)
    cursor_core = (
        "---\n"
        f"description: IT Engine Lab Core Governance & Gemini 4 Routing (v{HARNESS_VERSION})\n"
        "alwaysApply: true\n"
        "---\n\n"
        f"# IT Engine Lab — Reglas Constitucionales (v{HARNESS_VERSION})\n\n"
        "- Sigue `CONSTITUTION.md` (11 artículos) y `AGENTS.md`: `spec.md -> plan.md -> tasks.md` antes de implementar.\n"
        "- Evidencia obligatoria (`path:line` o comando + salida) o marca `UNVERIFIED`.\n"
        "- Nunca imprimas ni commits secretos; usa `python scripts/harness_cli.py install-git-hooks`.\n"
        "- Enruta tareas por tier Gemini 4: `Hydrogen` (`T0`), `Helium` (`T1_fast`), `Neon` (`T1`), `Carbon` (`T2/T3`).\n"
    )
    (cursor_rules / "it-engine-core.mdc").write_text(cursor_core, encoding="utf-8", newline="\n")

    for rf in sorted((root / ".agents" / "rules").glob("*.md")):
        parsed = parse_rule_frontmatter_for_bridge(rf.read_text(encoding="utf-8"))
        if not parsed:
            continue
        globs, body = parsed
        instr_txt = f"---\napplyTo: \"{globs}\"\n---\n\n{body.strip()}\n"
        (instr_dir / f"{rf.stem}.instructions.md").write_text(instr_txt, encoding="utf-8", newline="\n")
        mdc_txt = (
            "---\n"
            f"description: IT Engine Lab rule ({rf.stem})\n"
            f"globs: {globs}\n"
            "alwaysApply: false\n"
            "---\n\n"
            f"{body.strip()}\n"
        )
        (cursor_rules / f"{rf.stem}.mdc").write_text(mdc_txt, encoding="utf-8", newline="\n")


def _write_windsurf_bridge(root: Path) -> None:
    ws_dir = root / ".windsurf"
    ws_rules = ws_dir / "rules"
    ws_rules.mkdir(parents=True, exist_ok=True)
    ws_mcp = {
        "mcpServers": {
            "it-engine-office": {
                "command": "python",
                "args": [".agents/scripts/office_mcp_server.py"],
            }
        }
    }
    (ws_dir / "mcp_config.json").write_text(json.dumps(ws_mcp, indent=2) + "\n", encoding="utf-8", newline="\n")
    ws_core = (
        f"# IT Engine Lab — Windsurf Rules (v{HARNESS_VERSION})\n\n"
        "- Follow `CONSTITUTION.md` (11 articles) and `AGENTS.md`: `spec.md -> plan.md -> tasks.md`.\n"
        "- Evidence required (`path:line` or command output); mark `UNVERIFIED` otherwise.\n"
        "- Never print, log, or commit secrets; use `.env.example` only.\n"
        "- Route tasks via `it-engine route` / `it-engine adapters` (`T0..T3`).\n"
    )
    (ws_rules / "it-engine-core.md").write_text(ws_core, encoding="utf-8", newline="\n")


def build_multi_ide_bridges(root: Path) -> None:
    """Generate native Gemini CLI, VS Code (MCP/Tasks/Copilot), Cursor, Windsurf, and universal CLI configs."""
    _write_gemini_bridge(root)
    _write_vscode_bridge(root)
    _write_copilot_and_cursor_bridges(root)
    _write_windsurf_bridge(root)

#!/usr/bin/env python3
"""IT Engine Lab — Build-time Rule, Agent & Skill Converters + Description Compactor.

Build-time tool only (NOT part of `RUNTIME_SCRIPT_FILES`). Pure Python 3 stdlib.
Depends only on `builder_templates`.
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

try:
    from builder_templates import (
        AGENT_CONFIGS,
        HARNESS_DOCTOR_SKILL_MD,
        PARALLEL_WORKFLOWS_SKILL_MD,
        RULE_DESCRIPTIONS,
        VALIDATE_PY,
        VIRTUAL_OFFICE_SKILL_MD,
    )
except ImportError:
    from .builder_templates import (
        AGENT_CONFIGS,
        HARNESS_DOCTOR_SKILL_MD,
        PARALLEL_WORKFLOWS_SKILL_MD,
        RULE_DESCRIPTIONS,
        VALIDATE_PY,
        VIRTUAL_OFFICE_SKILL_MD,
    )


def expand_brace_pattern(pat: str) -> list[str]:
    m = re.search(r"\{([^}]+)\}", pat)
    if not m:
        return [pat]
    opts = [o.strip() for o in m.group(1).split(",") if o.strip()]
    prefix = pat[: m.start()]
    suffix = pat[m.end() :]
    results: list[str] = []
    for opt in opts:
        results.extend(expand_brace_pattern(f"{prefix}{opt}{suffix}"))
    return results


def convert_rule_file(src: Path, dst: Path) -> None:
    text = src.read_text(encoding="utf-8")
    lines = text.splitlines()
    assert lines[0].strip() == "---", f"Missing frontmatter in {src}"
    end_idx = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    fm_lines = lines[1:end_idx]
    body = "\n".join(lines[end_idx + 1 :]).lstrip("\n")

    raw_paths: list[str] = []
    for line in fm_lines:
        s = line.strip()
        if s.startswith("- "):
            raw_paths.append(s[2:].strip().strip('"').strip("'"))

    expanded: list[str] = []
    for p in raw_paths:
        for ep in expand_brace_pattern(p):
            if not ep.startswith("**/") and not ep.startswith("*"):
                ep = "**/" + ep.lstrip("./")
            if ep not in expanded:
                expanded.append(ep)

    if src.name == "shell.md" and "**/*.ps1" not in expanded:
        expanded.append("**/*.ps1")
        body += (
            "\n- PowerShell (`.ps1`): `Set-StrictMode -Version Latest`, `$ErrorActionPreference = 'Stop'`, "
            "validate with `[System.Management.Automation.Language.Parser]::ParseFile(...)` and PSScriptAnalyzer when installed; "
            "never use `Invoke-Expression` (`iex`) on untrusted input.\n"
        )

    globs_str = ", ".join(expanded)
    desc = RULE_DESCRIPTIONS.get(src.name, f"Coding and operational guidelines from {src.name}")
    out = (
        f"---\n"
        f"trigger: glob\n"
        f'description: "{desc}"\n'
        f'globs: "{globs_str}"\n'
        f"---\n\n"
        f"{body.rstrip()}\n"
    )
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(out, encoding="utf-8", newline="\n")


_ANTIGRAVITY_REPLACEMENTS: tuple[tuple[str, str], ...] = (
    (
        "> Harness root (templates, phase files, `routing.yaml`, guardrail documents): `${CLAUDE_SKILL_DIR}/../../..` — the project itself in workspace/embedded mode, the plugin directory in plugin mode. Project artifacts (`harness/state/`, `harness/specs/projects/`, `harness/feedback/LESSONS.md`) always live in the project; `RETRO-TEMPLATE.md` and the other method files live at the harness root.",
        "> Harness root (templates, phase files, `routing.yaml`, guardrail documents): check `harness/` in the current workspace first; if absent (global plugin mode), read from `~/.gemini/config/plugins/it-engine-lab/harness/`. Project artifacts (`harness/state/`, `harness/specs/projects/`, `harness/feedback/LESSONS.md`) always live in the active project.",
    ),
    (
        "Harness root (phase files, templates, `routing.yaml`, guardrail documents): `${CLAUDE_SKILL_DIR}/../../..`\n— the project itself in workspace/embedded mode, the plugin directory in plugin mode.",
        "Harness root (phase files, templates, `routing.yaml`, guardrail documents): workspace `harness/` or `~/.gemini/config/plugins/it-engine-lab/harness/` in global plugin mode.",
    ),
    ("${CLAUDE_SKILL_DIR}/../../..", "<harness-root>"),
    ("CLAUDE.harness.md", "AGENTS.harness.md"),
    ("CLAUDE.local.md", "AGENTS.local.md"),
    ("CLAUDE.md", "AGENTS.md"),
    (".claude/rules/", ".agents/rules/"),
    (".claude/agents/", ".agents/agents/"),
    (".claude/skills/", ".agents/skills/"),
    (".claude/hooks/", ".agents/scripts/"),
    (".claude/settings.json", ".agents/hooks.json"),
    ("AskUserQuestion", "ask_question"),
    ("`Skill` tool", "`read_file` tool on the skill's `SKILL.md`"),
    ("with the `Skill` tool", "(via `read_file` on its `SKILL.md`)"),
    ("MultiEdit, NotebookEdit", "edit_file"),
    ("`Grep`/`Glob`/`Read`", "`read_file` / `run_command`"),
    ("`Grep`, `Read`", "`run_command`, `read_file`"),
    ("`Read`, `Glob`, `Grep`", "`read_file`, `run_command`"),
    ("`Write` tool", "`write_file` tool"),
    ("`Edit` tool", "`edit_file` tool"),
    ("`Bash`", "`run_command`"),
    ("`Agent` tool", "`invoke_subagent` tool"),
    ("`Agent(subagent_type:", "`invoke_subagent(TypeName:"),
    ("`/credentials`", "`/harness-credentials`"),
    ("/it-engine-lab:credentials", "/harness-credentials"),
    ("/it-engine-lab:", "/"),
    ("(T0 haiku / T1 sonnet / T2 opus / T3 fable)", "(T0 Gemini 4 Hydrogen / T1_fast Helium / T1 Neon / T2-T3 Carbon)"),
    ("`haiku`", "`Gemini 4 Hydrogen` (slot `flash_lite`)"),
    ("`sonnet`", "`Gemini 4 Neon`/`Helium` (slot `flash`)"),
    ("`opus`", "`Gemini 4 Carbon` (slot `pro`)"),
    ("`fable`", "`Gemini 4 Carbon` T3 (slot `pro`)"),
    ("Opus tier", "`Gemini 4 Carbon` (T2) tier"),
    ("opus tier", "`Gemini 4 Carbon` (T2) tier"),
    ("on haiku", "on `Gemini 4 Hydrogen`"),
    ("on opus", "on `Gemini 4 Carbon`"),
    ("/model opusplan", "Antigravity Plan/Execute mode (Carbon plan / Neon execute)"),
    ("CLAUDE_CODE_SUBAGENT_MODEL", "Model parameter on invoke_subagent / routing.yaml"),
)


def adapt_text_for_antigravity(text: str, is_skill: bool = False) -> str:
    for old, new in _ANTIGRAVITY_REPLACEMENTS:
        text = text.replace(old, new)

    if is_skill:
        text = text.replace("Arguments: `$ARGUMENTS`.", "Apply this workflow to the arguments or request provided by the user.")
        text = text.replace("Arguments: `$ARGUMENTS`", "Apply this workflow to the arguments or request provided by the user.")
        text = text.replace("Argument: `$ARGUMENTS`", "Target argument provided by the user")
        text = text.replace("Input:\n`$ARGUMENTS`", "Input: the user's request")
        text = text.replace("Input: `$ARGUMENTS`", "Input: the user's request")
        text = text.replace("`$ARGUMENTS`", "the user's request")
    return text


def convert_agent_file(src: Path, dst: Path) -> None:
    name = src.stem
    cfg = AGENT_CONFIGS[name]
    text = src.read_text(encoding="utf-8")
    lines = text.splitlines()
    end_idx = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    fm_lines = lines[1:end_idx]
    body = "\n".join(lines[end_idx + 1 :]).lstrip("\n")

    desc = ""
    for line in fm_lines:
        if line.startswith("description:"):
            desc = line.split(":", 1)[1].strip().strip('"').strip("'")
            break

    desc = adapt_text_for_antigravity(desc)
    body = adapt_text_for_antigravity(body)

    if name == "evaluator":
        body = body.replace(
            "the UI through the\n   Playwright CLI or Playwright Test",
            "live web UI journeys via Antigravity's built-in `browser` subagent (or Playwright CLI/Test)",
        )
        body += (
            "\n\nAntigravity Note: For web frontends, you may also ask the orchestrator to delegate interactive browser "
            "verification to Antigravity's built-in `browser` subagent and inspect its reported state."
        )

    tools_yaml = "\n".join(f"  - {t}" for t in cfg["tools"])
    out = (
        f"---\n"
        f"name: {name}\n"
        f"description: {json.dumps(desc, ensure_ascii=False)}\n"
        f"model: {cfg['model']}\n"
        f"subagent: true\n"
        f"mainAgent: false\n"
        f"tools:\n{tools_yaml}\n"
        f"---\n\n"
        f"{body.rstrip()}\n"
    )
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(out, encoding="utf-8", newline="\n")


def convert_skill_dir(src_dir: Path, dst_dir: Path, target_name: str) -> None:
    if dst_dir.exists():
        shutil.rmtree(dst_dir)
    shutil.copytree(src_dir, dst_dir)

    if target_name == "harness-doctor":
        scripts_dir = dst_dir / "scripts"
        if scripts_dir.exists():
            shutil.rmtree(scripts_dir)
        scripts_dir.mkdir(parents=True, exist_ok=True)
        (scripts_dir / "validate.py").write_text(VALIDATE_PY, encoding="utf-8", newline="\n")
        (dst_dir / "SKILL.md").write_text(HARNESS_DOCTOR_SKILL_MD, encoding="utf-8", newline="\n")
        return

    skill_md = dst_dir / "SKILL.md"
    raw = skill_md.read_text(encoding="utf-8")
    lines = raw.splitlines()
    end_idx = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    fm_lines = lines[1:end_idx]
    body = "\n".join(lines[end_idx + 1 :]).lstrip("\n")

    desc = ""
    for line in fm_lines:
        if line.startswith("description:"):
            desc = line.split(":", 1)[1].strip()
            if (desc.startswith('"') and desc.endswith('"')) or (desc.startswith("'") and desc.endswith("'")):
                desc = desc[1:-1]
            break

    desc = adapt_text_for_antigravity(desc, is_skill=True)
    if len(desc) > 1020:
        desc = desc[:1017].rstrip() + "..."
    body = adapt_text_for_antigravity(body, is_skill=True)
    if target_name == "harness-credentials":
        body = body.replace("# /credentials", "# /harness-credentials")
    if target_name == "protocol":
        body += (
            "\n\n## Reinicio de compuertas (`G1..G7`) y `/protocol reset`\n\n"
            "- Al iniciar un proyecto nuevo con `/protocol` (o cuando `PROGRESS.md` está en `phase: 7 / completed`), "
            "ejecuta siempre `python scripts/harness_cli.py start <slug> \"<brief>\"` (o `python scripts/harness_cli.py reset`) "
            "para reiniciar `phase: 1`, `phase_status: in_progress`, `gates: {G1..G7: pending}` y limpiar `live-activity.json` antes de iniciar `G1`.\n"
            "- Al retroceder con `/protocol <N>`, devuelve `G(N+1)..G7` a `pending` para exigir nueva verificación.\n"
        )
    if target_name == "role-developer":
        body += (
            "\n\n## Esfuerzo Adaptativo por Complejidad (`Bajo -> Muy Alto`)\n\n"
            "- **Bajo (`T0 · flash_lite`)**: typos, docstrings, comentarios, formato o traducciones simples.\n"
            "- **Bajo-Medio (`T1_fast · flash`)**: búsquedas rápidas, consultas SQL S o inspección puntual.\n"
            "- **Medio (`T1 · flash`)**: implementación S/M, bugs normales, endpoints y pruebas unitarias.\n"
            "- **Alto (`T2 · pro`)** / **Muy Alto (`T3 · pro + /boost`)**: diseño arquitectónico, migraciones grandes, seguridad OWASP o cambios en `prod`/`iam`.\n"
        )

    fm_out = [
        "---",
        f"name: {target_name}",
        f"description: {json.dumps(desc, ensure_ascii=False)}",
        "---",
    ]
    skill_md.write_text("\n".join(fm_out) + "\n\n" + body.rstrip() + "\n", encoding="utf-8", newline="\n")

    for ref_md in dst_dir.rglob("*.md"):
        if ref_md == skill_md:
            continue
        rtxt = ref_md.read_text(encoding="utf-8", errors="replace")
        ref_md.write_text(adapt_text_for_antigravity(rtxt, is_skill=False), encoding="utf-8", newline="\n")


def add_custom_skills(skills_dst: Path) -> None:
    vo_dir = skills_dst / "virtual-office"
    vo_dir.mkdir(parents=True, exist_ok=True)
    (vo_dir / "SKILL.md").write_text(VIRTUAL_OFFICE_SKILL_MD, encoding="utf-8", newline="\n")

    pw_dir = skills_dst / "parallel-workflows"
    pw_dir.mkdir(parents=True, exist_ok=True)
    (pw_dir / "SKILL.md").write_text(PARALLEL_WORKFLOWS_SKILL_MD, encoding="utf-8", newline="\n")


def _extract_yaml_desc(fm_lines: list[str], start_idx: int) -> tuple[str, int]:
    val = fm_lines[start_idx].split(":", 1)[1].strip()
    if val in (">-", ">", "|-", "|"):
        block: list[str] = []
        i = start_idx + 1
        while i < len(fm_lines) and (fm_lines[i].startswith("  ") or not fm_lines[i].strip()):
            block.append(fm_lines[i].strip())
            i += 1
        return " ".join(b for b in block if b), i
    if val.startswith('"') and val.endswith('"'):
        try:
            return str(json.loads(val)), start_idx + 1
        except Exception:
            return val[1:-1], start_idx + 1
    if val.startswith("'") and val.endswith("'"):
        return val[1:-1], start_idx + 1
    return val, start_idx + 1


def _truncate_desc(desc: str, max_len: int) -> str:
    clean = " ".join(desc.split())
    if len(clean) <= max_len:
        return clean
    first_s = clean.split(". ", 1)[0].rstrip(".")
    first_d = clean.split(" — ", 1)[0].strip()
    if 45 <= len(first_s) <= max_len:
        return first_s + ("." if len(first_s) + 1 <= max_len else "")
    if 45 <= len(first_d) <= max_len:
        return first_d
    cut = clean[: max_len - 3].rsplit(" ", 1)[0].rstrip(",;:-")
    return (cut if len(cut) >= 30 else clean[: max_len - 3].rstrip()) + "..."


def _compact_frontmatter_files(md_files: list[Path], max_len: int) -> tuple[int, int]:
    before_bytes = 0
    after_bytes = 0
    for md_path in md_files:
        lines = md_path.read_text(encoding="utf-8", errors="replace").splitlines()
        if not lines or lines[0].strip() != "---":
            continue
        end_idx = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
        if end_idx is None:
            continue
        fm_lines = lines[1:end_idx]
        body = "\n".join(lines[end_idx + 1 :])

        new_fm: list[str] = []
        i = 0
        while i < len(fm_lines):
            if fm_lines[i].startswith("description:"):
                raw_desc, i = _extract_yaml_desc(fm_lines, i)
                before_bytes += len(raw_desc.encode("utf-8"))
                compacted = _truncate_desc(raw_desc, max_len)
                after_bytes += len(compacted.encode("utf-8"))
                new_fm.append(f"description: {json.dumps(compacted, ensure_ascii=False)}")
                continue
            new_fm.append(fm_lines[i])
            i += 1

        out = "\n".join(["---", *new_fm, "---"]) + "\n" + body.rstrip() + "\n"
        md_path.write_text(out, encoding="utf-8", newline="\n")
    return before_bytes, after_bytes


def compact_skill_descriptions(skills_dst: Path, max_len: int = 85) -> tuple[int, int]:
    """Compact every SKILL.md YAML description to <= max_len chars while preserving body & frontmatter."""
    return _compact_frontmatter_files(sorted(skills_dst.glob("*/SKILL.md")), max_len)


def compact_agent_descriptions(agents_dst: Path, max_len: int = 75) -> tuple[int, int]:
    """Compact every agent YAML description to <= max_len chars while preserving body & frontmatter."""
    return _compact_frontmatter_files(sorted(agents_dst.glob("*.md")), max_len)

#!/usr/bin/env python3
"""Builds the native Antigravity + Multi-IDE/CLI Enterprise harness (facade & CLI entrypoint).

Delegates build-time templates, converters, and multi-IDE bridges to flat sibling modules:
  - `builder_templates.py`:  static templates & embedded validator source
  - `builder_converters.py`: rule/agent/skill conversion & unified description compactor
  - `builder_bridges.py`:    GEMINI.md, .gemini/, .vscode/, .github/, .cursor/ generators
"""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from harness_meta import HARNESS_VERSION, RUNTIME_SCRIPT_FILES  # noqa: E402
try:
    from builder_bridges import (  # noqa: E402
        build_multi_ide_bridges,
        parse_rule_frontmatter_for_bridge,
    )
    from builder_converters import (  # noqa: E402
        adapt_text_for_antigravity,
        add_custom_skills,
        compact_agent_descriptions,
        compact_skill_descriptions,
        convert_agent_file,
        convert_rule_file,
        convert_skill_dir,
        expand_brace_pattern,
    )
    from builder_templates import (  # noqa: E402
        AGENT_CONFIGS,
        AGENTS_MD_ROUTER,
        ANTIGRAVITY_ROUTING_YAML,
        HARNESS_DOCTOR_SKILL_MD,
        PARALLEL_WORKFLOWS_SKILL_MD,
        PLUGIN_README_MD,
        RULE_DESCRIPTIONS,
        VALIDATE_PY,
        VIRTUAL_OFFICE_SKILL_MD,
        WINDOWS_CRITICAL_RULES,
    )
except ImportError:
    from .builder_bridges import (  # noqa: E402
        build_multi_ide_bridges,
        parse_rule_frontmatter_for_bridge,
    )
    from .builder_converters import (  # noqa: E402
        adapt_text_for_antigravity,
        add_custom_skills,
        compact_agent_descriptions,
        compact_skill_descriptions,
        convert_agent_file,
        convert_rule_file,
        convert_skill_dir,
        expand_brace_pattern,
    )
    from .builder_templates import (  # noqa: E402
        AGENT_CONFIGS,
        AGENTS_MD_ROUTER,
        ANTIGRAVITY_ROUTING_YAML,
        HARNESS_DOCTOR_SKILL_MD,
        PARALLEL_WORKFLOWS_SKILL_MD,
        PLUGIN_README_MD,
        RULE_DESCRIPTIONS,
        VALIDATE_PY,
        VIRTUAL_OFFICE_SKILL_MD,
        WINDOWS_CRITICAL_RULES,
    )


WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
UPSTREAM = WORKSPACE_ROOT / "it-engine-lab"
PLUGIN_DIR = WORKSPACE_ROOT / "plugin" / "it-engine-lab"

_PRESERVE_ITEMS: tuple[str, ...] = (
    "benchmarks",
    "company/BRAND-CONTEXT.md",
    "specs/projects",
    "state/PROGRESS.md",
    "state/DECISIONS.md",
    "state/audit.jsonl",
    "state/live-activity.json",
    "state/last-test-output.log",
    "state/CODEBASE-MAP.md",
    "state/HANDOFF.md",
    "state/active-mode.json",
    "state/hook-profile.json",
    "state/checkpoints.jsonl",
    "feedback/LESSONS.md",
    "feedback/instincts",
)

_EPHEMERAL_STATE_FILES: tuple[str, ...] = (
    ".unverified",
    "audit.jsonl",
    "last-test-output.log",
    ".pending-lint-errors",
    "compact-snapshot.md",
    ".session-state-seed.json",
    "orchestration.jsonl",
)


def _backup_preserved_state(dst_harness: Path) -> tuple[tempfile.TemporaryDirectory[str] | None, Path | None]:
    if not dst_harness.exists():
        return None, None
    tmp_obj: tempfile.TemporaryDirectory[str] = tempfile.TemporaryDirectory()
    backup_dir = Path(tmp_obj.name)
    for rel in _PRESERVE_ITEMS:
        src_p = dst_harness / rel
        if src_p.exists():
            dst_p = backup_dir / rel
            dst_p.parent.mkdir(parents=True, exist_ok=True)
            if src_p.is_dir():
                shutil.copytree(src_p, dst_p)
            else:
                shutil.copy2(src_p, dst_p)
    return tmp_obj, backup_dir


def _restore_preserved_state(dst_harness: Path, tmp_obj: tempfile.TemporaryDirectory[str] | None, backup_dir: Path | None) -> None:
    if backup_dir is None:
        return
    try:
        for rel in _PRESERVE_ITEMS:
            saved = backup_dir / rel
            if saved.exists():
                target_p = dst_harness / rel
                target_p.parent.mkdir(parents=True, exist_ok=True)
                if saved.is_dir():
                    shutil.copytree(saved, target_p, dirs_exist_ok=True)
                else:
                    shutil.copy2(saved, target_p)
    finally:
        if tmp_obj is not None:
            tmp_obj.cleanup()


def _patch_critical_actions(crit_path: Path) -> None:
    crit_txt = crit_path.read_text(encoding="utf-8").rstrip()
    if "# ---- Windows & PowerShell" not in crit_txt:
        crit_path.write_text(crit_txt + "\n" + WINDOWS_CRITICAL_RULES.lstrip("\n"), encoding="utf-8", newline="\n")
    elif "# ---- Modern Cloud, SaaS & Supply-Chain" not in crit_txt:
        v6_block = WINDOWS_CRITICAL_RULES.split("# ---- Modern Cloud, SaaS & Supply-Chain", 1)[1]
        crit_path.write_text(crit_txt + "\n\n# ---- Modern Cloud, SaaS & Supply-Chain" + v6_block, encoding="utf-8", newline="\n")
    elif "# ---- Anti-Bypass Git (v6.2)" not in crit_txt:
        v62_block = WINDOWS_CRITICAL_RULES.split("# ---- Anti-Bypass Git (v6.2)", 1)[1]
        crit_path.write_text(crit_txt + "\n\n# ---- Anti-Bypass Git (v6.2)" + v62_block, encoding="utf-8", newline="\n")


def _write_context_profiles(dst_harness: Path) -> None:
    ctx_dir = dst_harness / "contexts"
    ctx_dir.mkdir(parents=True, exist_ok=True)
    (ctx_dir / "dev.md").write_text(
        "# Mode: dev\n- Prioriza implementacion directa y commits atomicos.\n- Ejecuta pruebas reales tras cada cambio y evita relajar linters.\n",
        encoding="utf-8",
        newline="\n",
    )
    (ctx_dir / "review.md").write_text(
        "# Mode: review\n- Lee a fondo y prioriza CRITICAL -> HIGH -> MEDIUM -> LOW con path:line.\n- Reporta evidencia verificada; no edites archivos salvo peticion.\n",
        encoding="utf-8",
        newline="\n",
    )
    (ctx_dir / "research.md").write_text(
        "# Mode: research\n- Explora CODEBASE-MAP.md y docs antes de escribir codigo.\n- Documenta hallazgos y aclara ambiguedades primero.\n",
        encoding="utf-8",
        newline="\n",
    )


def build_harness_tree(dst_harness: Path, preserve_user_state: bool = False) -> None:
    tmp_obj, backup_dir = _backup_preserved_state(dst_harness) if preserve_user_state else (None, None)

    src_harness = (UPSTREAM / "harness") if (UPSTREAM / "harness").is_dir() else (WORKSPACE_ROOT / "harness")
    if src_harness.resolve() != dst_harness.resolve():
        if dst_harness.exists():
            shutil.rmtree(dst_harness)
        shutil.copytree(src_harness, dst_harness)

    _patch_critical_actions(dst_harness / "restrictions" / "critical-actions.txt")
    _write_context_profiles(dst_harness)
    (dst_harness / "models" / "routing.yaml").write_text(ANTIGRAVITY_ROUTING_YAML, encoding="utf-8", newline="\n")

    wf_src = WORKSPACE_ROOT / "scripts" / "workflows_src"
    if wf_src.is_dir():
        shutil.copytree(wf_src, dst_harness / "workflows", dirs_exist_ok=True)

    for md in dst_harness.rglob("*.md"):
        txt = adapt_text_for_antigravity(md.read_text(encoding="utf-8", errors="replace"))
        if md.name == "MODEL-ROUTING.md":
            txt = (
                txt.replace("`opusplan`", "`Gemini 4 Carbon` planning + `Gemini 4 Neon/Helium` execution")
                .replace("CLAUDE_CODE_SUBAGENT_MODEL=flash", "Model slot on invoke_subagent or `harness_cli.py route --runtime <cli>`")
            )
        md.write_text(txt, encoding="utf-8", newline="\n")

    for fname in _EPHEMERAL_STATE_FILES:
        p = dst_harness / "state" / fname
        if p.exists():
            p.unlink()

    _restore_preserved_state(dst_harness, tmp_obj, backup_dir)


def build_templates(dst_templates: Path) -> None:
    if (UPSTREAM / "templates").is_dir():
        if dst_templates.exists():
            shutil.rmtree(dst_templates)
        shutil.copytree(UPSTREAM / "templates", dst_templates)
        scaff = dst_templates / "project-scaffold"
        old_claude = scaff / "CLAUDE.md"
        if old_claude.is_file():
            txt = old_claude.read_text(encoding="utf-8")
            txt = txt.replace("Claude Code pointer", "Antigravity pointer")
            txt = txt.replace("Claude cannot infer", "the agent cannot infer")
            txt = txt.replace(".claude/", ".agents/").replace("scripts/install.sh", "scripts/install_antigravity.py")
            (scaff / "AGENTS.md").write_text(txt, encoding="utf-8", newline="\n")
            old_claude.unlink()
    if not dst_templates.is_dir():
        return
    for tf in dst_templates.rglob("*"):
        if tf.is_file() and (tf.suffix.lower() in {".md", ".txt", ".yaml", ".yml", ".json", ".py", ".sh", ".example"} or tf.name in {".gitignore", ".env.example"}):
            raw = tf.read_bytes()
            if b"\r\n" in raw:
                tf.write_bytes(raw.replace(b"\r\n", b"\n"))


def sync_workspace_scripts_and_assets() -> None:
    agents_scripts = WORKSPACE_ROOT / ".agents" / "scripts"
    agents_scripts.mkdir(parents=True, exist_ok=True)
    shutil.copy2(WORKSPACE_ROOT / "scripts" / "agy_hooks_src.py", agents_scripts / "agy_hooks.py")
    for name in RUNTIME_SCRIPT_FILES:
        shutil.copy2(WORKSPACE_ROOT / "scripts" / name, agents_scripts / name)

    for legacy_tpl in (
        WORKSPACE_ROOT / "assets" / "office_template.html",
        WORKSPACE_ROOT / ".agents" / "assets" / "office_template.html",
    ):
        if legacy_tpl.is_file():
            legacy_tpl.unlink()

    agents_assets = WORKSPACE_ROOT / ".agents" / "assets"
    agents_assets.mkdir(parents=True, exist_ok=True)
    if (WORKSPACE_ROOT / "assets" / "office").is_dir():
        dst_office = agents_assets / "office"
        if dst_office.exists():
            shutil.rmtree(dst_office)
        shutil.copytree(WORKSPACE_ROOT / "assets" / "office", dst_office)


def build_inventory_file() -> None:
    entries: list[str] = [
        "AGENTS.md",
        "CONSTITUTION.md",
        ".agents/hooks.json",
        ".agents/scripts/agy_hooks.py",
        *[f".agents/scripts/{fn}" for fn in RUNTIME_SCRIPT_FILES],
        ".agents/assets/office/index.html",
        ".agents/assets/office/js/renderer-details.js",
        ".agents/assets/office/js/ui-finops.js",
        ".agents/assets/office/js/ui-actions.js",
        ".agents/assets/office/js/mcp-bridge.js",
        "harness/models/routing.yaml",
        "harness/restrictions/critical-actions.txt",
        "harness/workflows/phase5_parallel_dev.py",
        "harness/workflows/phase6_review_committee.py",
        "harness/workflows/behavioural_evals.py",
        "harness/workflows/company_proposal_squad.py",
        "harness/workflows/company_incident_squad.py",
        "harness/workflows/company_launch_squad.py",
        "harness/workflows/company_audit_client_squad.py",
        "harness/workflows/company_rfp_squad.py",
        "harness/workflows/company_redteam_squad.py",
    ]
    for rf in sorted((WORKSPACE_ROOT / ".agents" / "rules").glob("*.md")):
        entries.append(f".agents/rules/{rf.name}")
    for af in sorted((WORKSPACE_ROOT / ".agents" / "agents").glob("*.md")):
        entries.append(f".agents/agents/{af.name}")
    for sd in sorted((WORKSPACE_ROOT / ".agents" / "skills").iterdir()):
        if sd.is_dir():
            entries.append(f".agents/skills/{sd.name}/SKILL.md")
    entries.extend(
        [
            "[ws] scripts/install_antigravity.py",
            "[ws] scripts/routing_engine.py",
            "[ws] scripts/harness_cli.py",
            "[ws] scripts/test_hooks.py",
            "[ws] scripts/run_evals_offline.py",
            "[ws] plugin/it-engine-lab/plugin.json",
            "[ws] plugin/it-engine-lab/mcp_config.json",
        ]
    )

    inv_text = "\n".join(entries) + "\n"
    (WORKSPACE_ROOT / "scripts" / "inventory.txt").write_text(inv_text, encoding="utf-8", newline="\n")
    (WORKSPACE_ROOT / ".agents" / "skills" / "harness-doctor" / "scripts" / "inventory.txt").write_text(
        inv_text, encoding="utf-8", newline="\n"
    )


def build_plugin_bundle(*, standalone: bool = False) -> None:
    if PLUGIN_DIR.exists():
        shutil.rmtree(PLUGIN_DIR)
    PLUGIN_DIR.mkdir(parents=True, exist_ok=True)

    plugin_json = {
        "name": "it-engine-lab",
        "displayName": "IT Engine Lab",
        "version": HARNESS_VERSION,
        "description": f"Enterprise & engineering multi-runtime harness (v{HARNESS_VERSION} · 56 specialists, 59 skills, 17 subagents, 124 guardrails & 3D Control Center Office).",
        "logo": "assets/logo.svg",
        "suggestedPrompts": [
            "Open the Virtual Agent Office with /virtual-office",
            "Run /harness-doctor to verify the IT Engine Lab guardrails and components",
            "Start a new project spec with /protocol start my-service",
        ],
        "author": {
            "name": "JoseOlannn",
            "url": "https://github.com/JoseOlannn/IT-engine",
        },
        "homepage": "https://github.com/JoseOlannn/IT-engine#readme",
        "repository": "https://github.com/JoseOlannn/IT-engine",
    }
    (PLUGIN_DIR / "plugin.json").write_text(json.dumps(plugin_json, indent=2) + "\n", encoding="utf-8", newline="\n")
    (PLUGIN_DIR / "README.md").write_text(PLUGIN_README_MD, encoding="utf-8", newline="\n")

    mcp_config = {
        "mcpServers": {
            "office": {
                "command": "python",
                "args": ["${PLUGIN_ROOT}/scripts/office_mcp_server.py"],
                "env": {
                    "PLUGIN_ROOT": "${PLUGIN_ROOT}",
                    "PLUGIN_DATA": "${PLUGIN_DATA}",
                },
            }
        }
    }
    (PLUGIN_DIR / "mcp_config.json").write_text(json.dumps(mcp_config, indent=2) + "\n", encoding="utf-8", newline="\n")

    assets_dir = PLUGIN_DIR / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    custom_logo = WORKSPACE_ROOT / "assets" / "logo.svg"
    logo_src = custom_logo if custom_logo.is_file() else (UPSTREAM / ".claude-plugin" / "icon.svg")
    if logo_src.is_file():
        shutil.copy2(logo_src, assets_dir / "logo.svg")
    if (WORKSPACE_ROOT / "assets" / "office").is_dir():
        shutil.copytree(WORKSPACE_ROOT / "assets" / "office", assets_dir / "office")

    shutil.copy2(WORKSPACE_ROOT / "CONSTITUTION.md", PLUGIN_DIR / "CONSTITUTION.md")
    shutil.copy2(WORKSPACE_ROOT / ".agents" / "hooks.json", PLUGIN_DIR / "hooks.json")

    shutil.copytree(WORKSPACE_ROOT / ".agents" / "scripts", PLUGIN_DIR / "scripts")
    shutil.copy2(WORKSPACE_ROOT / "scripts" / "install_antigravity.py", PLUGIN_DIR / "scripts" / "install_antigravity.py")

    shutil.copytree(WORKSPACE_ROOT / ".agents" / "agents", PLUGIN_DIR / "agents")
    shutil.copytree(WORKSPACE_ROOT / ".agents" / "skills", PLUGIN_DIR / "skills")
    shutil.copytree(WORKSPACE_ROOT / ".agents" / "rules", PLUGIN_DIR / "rules")
    shutil.copy2(WORKSPACE_ROOT / "AGENTS.md", PLUGIN_DIR / "rules" / "AGENTS.md")

    if standalone or not UPSTREAM.is_dir():
        dst_h = PLUGIN_DIR / "harness"
        dst_h.mkdir(parents=True, exist_ok=True)
        for sub in ("protocol", "guardrails", "context", "contexts", "loop", "stack", "repos", "workflows", "restrictions", "models", "specs", "feedback", "company"):
            src_sub = WORKSPACE_ROOT / "harness" / sub
            if src_sub.is_dir():
                if sub == "specs":
                    dst_sp = dst_h / "specs"
                    dst_sp.mkdir(parents=True, exist_ok=True)
                    for tpl in src_sub.glob("TEMPLATE-*.md"):
                        shutil.copy2(tpl, dst_sp / tpl.name)
                    proj_readme_src = src_sub / "projects" / "README.md"
                    if proj_readme_src.is_file():
                        (dst_sp / "projects").mkdir(parents=True, exist_ok=True)
                        shutil.copy2(proj_readme_src, dst_sp / "projects" / "README.md")
                elif sub == "feedback":
                    dst_fb = dst_h / "feedback"
                    dst_fb.mkdir(parents=True, exist_ok=True)
                    if (src_sub / "RETRO-TEMPLATE.md").is_file():
                        shutil.copy2(src_sub / "RETRO-TEMPLATE.md", dst_fb / "RETRO-TEMPLATE.md")
                else:
                    shutil.copytree(src_sub, dst_h / sub, dirs_exist_ok=True)
        if (WORKSPACE_ROOT / "harness" / "README.md").is_file():
            shutil.copy2(WORKSPACE_ROOT / "harness" / "README.md", dst_h / "README.md")
    else:
        build_harness_tree(PLUGIN_DIR / "harness")
        comp_src = WORKSPACE_ROOT / "harness" / "company"
        if comp_src.is_dir():
            shutil.copytree(comp_src, PLUGIN_DIR / "harness" / "company", dirs_exist_ok=True)


def main(argv: list[str] | None = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    standalone = ("--standalone" in raw_argv) or (not UPSTREAM.is_dir())
    if standalone:
        print(f"[standalone] Rebuilding distributables without external upstream clone (v{HARNESS_VERSION})...")
        (WORKSPACE_ROOT / "AGENTS.md").write_text(AGENTS_MD_ROUTER, encoding="utf-8", newline="\n")
        sync_workspace_scripts_and_assets()
        build_inventory_file()
        build_multi_ide_bridges(WORKSPACE_ROOT)
        build_templates(WORKSPACE_ROOT / "templates")
        build_plugin_bundle(standalone=True)
        print(f"Done (standalone rebuild IT Engine Lab Multi-Runtime v{HARNESS_VERSION}).")
        return 0

    print("1/7 Writing AGENTS.md router & syncing hook/office/CLI scripts...")
    (WORKSPACE_ROOT / "AGENTS.md").write_text(AGENTS_MD_ROUTER, encoding="utf-8", newline="\n")
    sync_workspace_scripts_and_assets()

    print("2/7 Building workspace harness/ tree + workflows (preserving active project state)...")
    build_harness_tree(WORKSPACE_ROOT / "harness", preserve_user_state=True)

    print("3/7 Converting 11 path-scoped rules -> .agents/rules/...")
    rules_dst = WORKSPACE_ROOT / ".agents" / "rules"
    if rules_dst.exists():
        shutil.rmtree(rules_dst)
    for rf in sorted((UPSTREAM / ".claude" / "rules").glob("*.md")):
        convert_rule_file(rf, rules_dst / rf.name)

    print("4/7 Converting 10 upstream subagents + 7 v4/v5 subagents (17 total) -> .agents/agents/...")
    agents_dst = WORKSPACE_ROOT / ".agents" / "agents"
    if agents_dst.exists():
        shutil.rmtree(agents_dst)
    for af in sorted((UPSTREAM / ".claude" / "agents").glob("*.md")):
        convert_agent_file(af, agents_dst / af.name)

    print("5/7 Converting 27 upstream skills + 27 Antigravity/Enterprise skills (54 total) -> .agents/skills/...")
    skills_dst = WORKSPACE_ROOT / ".agents" / "skills"
    if skills_dst.exists():
        shutil.rmtree(skills_dst)
    for sd in sorted((UPSTREAM / ".claude" / "skills").iterdir()):
        if not sd.is_dir():
            continue
        target_name = "harness-credentials" if sd.name == "credentials" else sd.name
        convert_skill_dir(sd, skills_dst / target_name, target_name)
    add_custom_skills(skills_dst)

    from extra_pack_v4 import add_extra_v4_pack
    from enterprise_pack_v5 import add_enterprise_v5_pack
    from company_pack_v7 import add_company_v7_pack

    add_extra_v4_pack(agents_dst, skills_dst)
    add_enterprise_v5_pack(agents_dst, skills_dst, WORKSPACE_ROOT / "harness" / "company")
    add_company_v7_pack(skills_dst)
    before_b, after_b = compact_skill_descriptions(skills_dst)
    ab_before, ab_after = compact_agent_descriptions(agents_dst)
    print(f"   Compacted skill descriptions: {before_b}B -> {after_b}B | agents: {ab_before}B -> {ab_after}B")
    build_inventory_file()

    print("6/7 Building Multi-IDE/CLI bridges (GEMINI.md, .gemini/, .vscode/, .github/, .cursor/)...")
    build_multi_ide_bridges(WORKSPACE_ROOT)

    print("7/7 Building templates/ and plugin/it-engine-lab/...")
    build_templates(WORKSPACE_ROOT / "templates")
    build_plugin_bundle()

    print(f"Done (IT Engine Lab Multi-Runtime v{HARNESS_VERSION}).")
    return 0


__all__ = [
    "WORKSPACE_ROOT",
    "UPSTREAM",
    "PLUGIN_DIR",
    "RULE_DESCRIPTIONS",
    "AGENT_CONFIGS",
    "AGENTS_MD_ROUTER",
    "WINDOWS_CRITICAL_RULES",
    "ANTIGRAVITY_ROUTING_YAML",
    "HARNESS_DOCTOR_SKILL_MD",
    "VIRTUAL_OFFICE_SKILL_MD",
    "PARALLEL_WORKFLOWS_SKILL_MD",
    "PLUGIN_README_MD",
    "VALIDATE_PY",
    "expand_brace_pattern",
    "convert_rule_file",
    "adapt_text_for_antigravity",
    "convert_agent_file",
    "convert_skill_dir",
    "add_custom_skills",
    "compact_skill_descriptions",
    "compact_agent_descriptions",
    "parse_rule_frontmatter_for_bridge",
    "build_multi_ide_bridges",
    "build_harness_tree",
    "build_templates",
    "sync_workspace_scripts_and_assets",
    "build_inventory_file",
    "build_plugin_bundle",
    "main",
]


if __name__ == "__main__":
    raise SystemExit(main())

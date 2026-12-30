#!/usr/bin/env python3
"""IT Engine Lab — Antigravity installer, repair, and management CLI.

Usage:
  python scripts/install_antigravity.py --preflight
  python scripts/install_antigravity.py --check
  python scripts/install_antigravity.py --test
  python scripts/install_antigravity.py --install-plugin
  python scripts/install_antigravity.py --uninstall-plugin
  python scripts/install_antigravity.py --into <target-repo>
  python scripts/install_antigravity.py --rules-into <target-repo>
  python scripts/install_antigravity.py --repair [--from-git] [--test]
  python scripts/install_antigravity.py --scaffold <dir> <slug>
  python scripts/install_antigravity.py --office [--out <html-path>]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import sysconfig
from datetime import datetime, timezone
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
for _s in (sys.stdout, sys.stderr):
    _reconf = getattr(_s, "reconfigure", None)
    if callable(_reconf):
        try:
            _reconf(encoding="utf-8", errors="replace")
        except Exception:
            pass

from harness_meta import (  # noqa: E402
    BUSINESS_CORE_AGENTS,
    BUSINESS_CORE_SKILLS,
    ENTERPRISE_AGENT_NAMES,
    ENTERPRISE_SKILL_NAMES,
    GLOBAL_PLUGIN_DIR as GLOBAL_PLUGIN_DST,
    LEAN_CORE_AGENTS,
    LEAN_CORE_SKILLS,
    NANO_CORE_AGENTS,
    NANO_CORE_SKILLS,
    RUNTIME_SCRIPT_FILES,
    load_custom_profile,
)

# Works both from repo/scripts/ and plugin/scripts/
if (SCRIPT_DIR.parent / "plugin.json").is_file():
    ROOT = SCRIPT_DIR.parent
    IS_PLUGIN_CTX = True
else:
    ROOT = SCRIPT_DIR.parent
    IS_PLUGIN_CTX = False

PLUGIN_SRC = ROOT if IS_PLUGIN_CTX else (ROOT / "plugin" / "it-engine-lab")


def apply_profile_filter(target: Path, profile: str) -> None:
    """Filter target .agents/skills, .agents/agents, and company context by install profile."""
    skills_dir = target / ".agents" / "skills"
    agents_dir = target / ".agents" / "agents"
    if profile == "auto" and load_custom_profile(target) is None:
        from harness_eco import detect_repo_profile  # noqa: E402

        auto_prof = detect_repo_profile(target)
        prof_path = target / ".harness-profile.json"
        prof_path.write_text(
            json.dumps(
                {
                    "profile": "auto",
                    "stacks": auto_prof["stacks"],
                    "skills": auto_prof["skills"],
                    "agents": auto_prof["agents"],
                    "rules": auto_prof["rules"],
                },
                indent=2,
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
            newline="\n",
        )
    custom = load_custom_profile(target)
    if custom is not None:
        keep_sk = set(custom.get("skills") or [])
        keep_ag = set(custom.get("agents") or [])
        if keep_sk and skills_dir.is_dir():
            for sd in list(skills_dir.iterdir()):
                if sd.is_dir() and sd.name not in keep_sk:
                    shutil.rmtree(sd)
        if keep_ag and agents_dir.is_dir():
            for af in list(agents_dir.glob("*.md")):
                if af.stem not in keep_ag:
                    af.unlink()
        profile = "custom"
    elif profile == "tech":
        for sname in ENTERPRISE_SKILL_NAMES:
            p = skills_dir / sname
            if p.is_dir():
                shutil.rmtree(p)
        for aname in ENTERPRISE_AGENT_NAMES:
            af = agents_dir / f"{aname}.md"
            if af.is_file():
                af.unlink()
    elif profile in ("business", "lean", "nano"):
        keep_skills = BUSINESS_CORE_SKILLS if profile == "business" else (NANO_CORE_SKILLS if profile == "nano" else LEAN_CORE_SKILLS)
        keep_agents = BUSINESS_CORE_AGENTS if profile == "business" else (NANO_CORE_AGENTS if profile == "nano" else LEAN_CORE_AGENTS)
        if skills_dir.is_dir():
            for sd in list(skills_dir.iterdir()):
                if sd.is_dir() and sd.name not in keep_skills:
                    shutil.rmtree(sd)
        if agents_dir.is_dir():
            for af in list(agents_dir.glob("*.md")):
                if af.stem not in keep_agents:
                    af.unlink()
        if profile == "nano":
            nano_agents_md = (
                "# IT Engine Lab — Nano Mode (11 Articulos)\n"
                "1.Evidencia `path:line`/output o `UNVERIFIED`. 2.Spec->plan->tasks. "
                "3.Dry-run+OK en prod/IAM/secrets/delete/force-push/spend. 4.Sin secretos. "
                "5.Verifica test/lint. 6.Lee con rango (`StartLine`/`EndLine`). 7.Una tarea en `PROGRESS.md`. "
                "8.Simple. 9.Memoria `DECISIONS.md`/`LESSONS.md`. 10.Tiers: T0 Hydrogen/T1_fast Helium/T1 Neon/T2 Carbon. "
                "11.Transparencia.\n"
                "CLI: `it-engine health|eco|models --detect|gate check|office --serve --open`.\n"
            )
            (target / "AGENTS.md").write_text(nano_agents_md, encoding="utf-8", newline="\n")
    if profile in ("enterprise", "business"):
        brand_src = ROOT / "harness" / "company" / "BRAND-CONTEXT.md"
        if not brand_src.is_file() and IS_PLUGIN_CTX:
            brand_src = PLUGIN_SRC / "harness" / "company" / "BRAND-CONTEXT.md"
        brand_dst = target / "harness" / "company" / "BRAND-CONTEXT.md"
        if brand_src.is_file() and not brand_dst.is_file():
            brand_dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(brand_src, brand_dst)
    hdir = target / "harness"
    hdir.mkdir(parents=True, exist_ok=True)
    (hdir / ".install-profile").write_text(f"{profile}\n", encoding="utf-8", newline="\n")


def cmd_preflight() -> int:
    fails = 0
    warns = 0
    print("== IT Engine Lab Antigravity preflight ==")
    v = sys.version_info
    if (v.major, v.minor) >= (3, 11):
        print(f"  OK    Python {v.major}.{v.minor}.{v.micro} ({sys.executable})")
    else:
        print(f"  FAIL  Python {v.major}.{v.minor} < 3.11 required")
        fails += 1

    try:
        from runtime_detector import detect_platform_profile  # noqa: E402

        prof = detect_platform_profile()
        distro_lbl = f"{prof['distro_name']} ({prof['linux_family']})" if prof["os_family"] == "linux" else prof["os_family"]
        print(
            f"  INFO  platform: {distro_lbl} | arch={prof['arch']} | libc={prof['libc']} | "
            f"init={prof['init_system']} | desktop={prof['desktop_env']} | clipboard={prof['clipboard_backend']}"
        )
        if prof["is_headless"]:
            print("  INFO  headless session detected (browser auto-open disabled; use HTTP URL manually)")
    except Exception:
        pass

    for tool, required in (("git", True), ("node", False)):
        path = shutil.which(tool)
        if path:
            print(f"  OK    {tool} -> {path}")
        elif required:
            print(f"  FAIL  {tool} not found on PATH")
            fails += 1
        else:
            print(f"  WARN  {tool} not found (optional JS syntax check skipped)")
            warns += 1

    gemini_cfg = Path.home() / ".gemini" / "config"
    if gemini_cfg.is_dir():
        print(f"  OK    Antigravity config dir -> {gemini_cfg}")
    else:
        print(f"  WARN  Antigravity config dir not found yet ({gemini_cfg})")
        warns += 1

    linters = [t for t in ("ruff", "mypy", "terraform", "gofmt", "shellcheck", "hadolint", "yamllint") if shutil.which(t)]
    print(f"  INFO  optional linters: {', '.join(linters) if linters else 'none detected'}")
    scanners = [t for t in ("trivy", "checkov", "tfsec", "semgrep", "gitleaks") if shutil.which(t)]
    print(f"  INFO  optional security scanners: {', '.join(scanners) if scanners else 'none detected'}")
    print(f"== preflight: {fails} fail, {warns} warn ==")
    return 1 if fails > 0 else 0


def cmd_check() -> int:
    ws_val = ROOT / ".agents" / "skills" / "harness-doctor" / "scripts" / "validate.py"
    pl_val = PLUGIN_SRC / "skills" / "harness-doctor" / "scripts" / "validate.py"
    rc1 = subprocess.run([sys.executable, str(ws_val), str(ROOT)]).returncode
    rc2 = subprocess.run([sys.executable, str(pl_val), str(PLUGIN_SRC)]).returncode
    return 0 if (rc1 == 0 and rc2 == 0) else 1


def cmd_test() -> int:
    test_script = ROOT / "scripts" / "test_hooks.py"
    return subprocess.run([sys.executable, str(test_script)]).returncode


def safe_sync_tree(src: Path, dst: Path) -> None:
    """Replace dst with src cleanly; falls back to in-place overwrite on Windows file locks."""
    if dst.exists():
        try:
            shutil.rmtree(dst)
        except PermissionError:
            # Running MCP server or editor may hold a handle; overwrite files in place
            shutil.copytree(src, dst, dirs_exist_ok=True)
            return
    shutil.copytree(src, dst)


def cmd_install_plugin() -> int:
    if not PLUGIN_SRC.is_dir():
        print(f"ERROR: plugin bundle missing at {PLUGIN_SRC}", file=sys.stderr)
        return 1
    GLOBAL_PLUGIN_DST.parent.mkdir(parents=True, exist_ok=True)
    safe_sync_tree(PLUGIN_SRC, GLOBAL_PLUGIN_DST)
    print(f"Installed Antigravity plugin to: {GLOBAL_PLUGIN_DST}")
    val_script = GLOBAL_PLUGIN_DST / "skills" / "harness-doctor" / "scripts" / "validate.py"
    return subprocess.run([sys.executable, str(val_script), str(GLOBAL_PLUGIN_DST)]).returncode


def cmd_uninstall_plugin() -> int:
    if GLOBAL_PLUGIN_DST.exists():
        shutil.rmtree(GLOBAL_PLUGIN_DST)
        print(f"Removed Antigravity plugin from: {GLOBAL_PLUGIN_DST}")
    else:
        print(f"Plugin not installed at: {GLOBAL_PLUGIN_DST}")
    return 0


def copy_tree_with_backup(src: Path, dst: Path) -> int:
    backups = 0
    for item in src.rglob("*"):
        if item.is_dir() or item.name == ".DS_Store":
            continue
        rel = item.relative_to(src)
        target = dst / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.is_file() and target.read_bytes() != item.read_bytes():
            shutil.copy2(target, Path(str(target) + ".bak"))
            backups += 1
        shutil.copy2(item, target)
    return backups


def ensure_gitignore_lines(target_repo: Path) -> None:
    gi = target_repo / ".gitignore"
    existing = gi.read_text(encoding="utf-8").splitlines() if gi.is_file() else []
    needed = [
        "AGENTS.local.md",
        "harness/state/audit.jsonl",
        "harness/state/live-activity.json",
        "harness/state/last-test-output.log",
        "harness/state/compact-snapshot.md",
        "harness/state/eval/",
        "harness/state/.unverified",
        "harness/state/.pending-lint-errors",
        "harness/state/.preinv-*.json",
        "harness/state/.session-state-seed.json",
        "harness/state/active-mode.json",
        "harness/state/workspace.json",
        "harness/state/checkpoints.jsonl",
        "harness/state/orchestration.jsonl",
        "harness/state/agent-memory/",
        "harness/state/orchestration-artifacts/",
        ".harness-universal.local.json",
        "PROJECT-REPORT.md",
    ]
    added = [line for line in needed if line not in existing]
    if added:
        with gi.open("a", encoding="utf-8", newline="\n") as fh:
            if existing and existing[-1] != "":
                fh.write("\n")
            fh.write("# IT Engine Lab runtime state\n")
            for line in added:
                fh.write(line + "\n")


def cmd_rules_into(target_str: str) -> int:
    target = Path(target_str).resolve()
    if not target.is_dir():
        print(f"ERROR: target directory not found: {target}", file=sys.stderr)
        return 1
    src_rules = (PLUGIN_SRC / "rules") if IS_PLUGIN_CTX else (ROOT / ".agents" / "rules")
    dst_rules = target / ".agents" / "rules"
    dst_rules.mkdir(parents=True, exist_ok=True)

    copied = 0
    kept = 0
    for rf in sorted(src_rules.glob("*.md")):
        if rf.name in ("AGENTS.md", "GEMINI.md"):
            continue
        dst_f = dst_rules / rf.name
        if dst_f.is_file() and dst_f.read_bytes() != rf.read_bytes():
            print(f"  kept existing .agents/rules/{rf.name}")
            kept += 1
        else:
            shutil.copy2(rf, dst_f)
            copied += 1

    const_src = ROOT / "CONSTITUTION.md"
    const_dst = target / "CONSTITUTION.md"
    if const_src.is_file():
        if const_dst.is_file() and const_dst.read_bytes() != const_src.read_bytes():
            shutil.copy2(const_dst, Path(str(const_dst) + ".bak"))
        shutil.copy2(const_src, const_dst)

    ensure_gitignore_lines(target)
    print(f"Rules installed into {target}: {copied} copied, {kept} existing kept, CONSTITUTION.md + .gitignore updated.")
    return 0


def copy_ide_bridges(src_root: Path, target: Path) -> None:
    """Copy Gemini CLI, VS Code (MCP/Tasks/Copilot), Cursor, and multi-runtime bridges to target repo."""
    for rel_file in (
        Path("GEMINI.md"),
        Path(".gemini/settings.json"),
        Path(".vscode/mcp.json"),
        Path(".vscode/tasks.json"),
        Path(".github/copilot-instructions.md"),
        Path(".cursor/mcp.json"),
        Path(".windsurf/mcp_config.json"),
    ):
        src_f = src_root / rel_file
        if src_f.is_file():
            dst_f = target / rel_file
            dst_f.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_f, dst_f)

    for rel_dir in (Path(".github/instructions"), Path(".cursor/rules"), Path(".windsurf/rules")):
        src_d = src_root / rel_dir
        if src_d.is_dir():
            copy_tree_with_backup(src_d, target / rel_dir)

    scripts_dst = target / ".agents" / "scripts"
    scripts_dst.mkdir(parents=True, exist_ok=True)
    hook_src = (src_root / "scripts" / "agy_hooks.py") if IS_PLUGIN_CTX else (src_root / ".agents" / "scripts" / "agy_hooks.py")
    if not hook_src.is_file():
        hook_src = src_root / "scripts" / "agy_hooks_src.py"
    if hook_src.is_file():
        shutil.copy2(hook_src, scripts_dst / "agy_hooks.py")
    for fname in RUNTIME_SCRIPT_FILES:
        cand = (src_root / ".agents" / "scripts" / fname) if (src_root / ".agents" / "scripts" / fname).is_file() else (src_root / "scripts" / fname)
        if cand.is_file():
            shutil.copy2(cand, scripts_dst / fname)
    office_src = (src_root / "assets" / "office") if (src_root / "assets" / "office").is_dir() else (src_root / ".agents" / "assets" / "office")
    if office_src.is_dir():
        copy_tree_with_backup(office_src, target / ".agents" / "assets" / "office")

    for rel_harness in (Path("harness/restrictions/critical-actions.txt"), Path("harness/models/routing.yaml")):
        h_src = src_root / rel_harness
        if h_src.is_file():
            h_dst = target / rel_harness
            h_dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(h_src, h_dst)

    val_src = (
        (src_root / "skills" / "harness-doctor" / "scripts" / "validate.py")
        if IS_PLUGIN_CTX
        else (src_root / ".agents" / "skills" / "harness-doctor" / "scripts" / "validate.py")
    )
    if not val_src.is_file():
        val_src = src_root / "scripts" / "validate.py"
    if val_src.is_file():
        val_dst = target / ".agents" / "skills" / "harness-doctor" / "scripts" / "validate.py"
        val_dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(val_src, val_dst)


def cmd_ide_into(target_str: str, profile: str = "enterprise") -> int:
    target = Path(target_str).resolve()
    if not target.is_dir():
        print(f"ERROR: target directory not found: {target}", file=sys.stderr)
        return 1
    copy_ide_bridges(ROOT, target)
    for fname in ("CONSTITUTION.md",):
        src_f = ROOT / fname
        if src_f.is_file():
            shutil.copy2(src_f, target / fname)
    agents_src = (PLUGIN_SRC / "rules" / "AGENTS.md") if IS_PLUGIN_CTX else (ROOT / "AGENTS.md")
    if agents_src.is_file():
        shutil.copy2(agents_src, target / "AGENTS.md")
    apply_profile_filter(target, profile)
    ensure_gitignore_lines(target)
    print(f"Multi-IDE & CLI bridges (profile={profile}) installed into {target}")
    return 0


def cmd_into(target_str: str, profile: str = "enterprise", no_duplicate: bool = False) -> int:
    target = Path(target_str).resolve()
    if not target.is_dir():
        print(f"ERROR: target directory not found: {target}", file=sys.stderr)
        return 1
    print(f"Embedding Antigravity IT Engine Lab into {target} ...")
    backups = 0
    plugin_layout = (ROOT / "plugin.json").is_file() and not (ROOT / ".agents").is_dir()
    if plugin_layout:
        dst_ag = target / ".agents"
        dst_ag.mkdir(parents=True, exist_ok=True)
        for sub_name in ("agents", "skills", "rules", "scripts"):
            src_sub = ROOT / sub_name
            if not src_sub.is_dir():
                continue
            for item in src_sub.rglob("*"):
                if item.is_dir() or item.name in (".DS_Store",) or "__pycache__" in item.parts or item.suffix in (".pyc", ".pyo"):
                    continue
                if sub_name == "rules" and item.name == "AGENTS.md":
                    continue
                if sub_name == "scripts" and item.name == "install_antigravity.py":
                    continue
                rel = item.relative_to(src_sub)
                dst_f = dst_ag / sub_name / rel
                dst_f.parent.mkdir(parents=True, exist_ok=True)
                if dst_f.is_file() and dst_f.read_bytes() != item.read_bytes():
                    shutil.copy2(dst_f, Path(str(dst_f) + ".bak"))
                    backups += 1
                shutil.copy2(item, dst_f)
        if (ROOT / "assets" / "office").is_dir():
            backups += copy_tree_with_backup(ROOT / "assets" / "office", dst_ag / "assets" / "office")
        if (ROOT / "hooks.json").is_file():
            shutil.copy2(ROOT / "hooks.json", dst_ag / "hooks.json")
    else:
        backups += copy_tree_with_backup(ROOT / ".agents", target / ".agents")
    for sub in ("protocol", "guardrails", "context", "loop", "stack", "repos", "workflows"):
        sub_dir = ROOT / "harness" / sub
        if sub_dir.is_dir():
            backups += copy_tree_with_backup(sub_dir, target / "harness" / sub)

    # User-customizable files: write .harness.new if already modified
    for rel in (
        Path("restrictions/critical-actions.txt"),
        Path("restrictions/RESTRICTIONS.md"),
        Path("models/routing.yaml"),
        Path("models/MODEL-ROUTING.md"),
    ):
        src_f = ROOT / "harness" / rel
        dst_f = target / "harness" / rel
        dst_f.parent.mkdir(parents=True, exist_ok=True)
        if dst_f.is_file() and dst_f.read_bytes() != src_f.read_bytes():
            shutil.copy2(src_f, Path(str(dst_f) + ".harness.new"))
            print(f"  kept existing harness/{rel.as_posix()} (wrote .harness.new beside it)")
        else:
            shutil.copy2(src_f, dst_f)

    # Templates, lessons, state
    (target / "harness" / "specs" / "projects").mkdir(parents=True, exist_ok=True)
    for tpl in (ROOT / "harness" / "specs").glob("TEMPLATE-*.md"):
        shutil.copy2(tpl, target / "harness" / "specs" / tpl.name)
    proj_readme = target / "harness" / "specs" / "projects" / "README.md"
    src_proj_readme = ROOT / "harness" / "specs" / "projects" / "README.md"
    if not proj_readme.is_file() and src_proj_readme.is_file():
        shutil.copy2(src_proj_readme, proj_readme)

    (target / "harness" / "feedback").mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "harness" / "feedback" / "RETRO-TEMPLATE.md", target / "harness" / "feedback" / "RETRO-TEMPLATE.md")
    lessons_dst = target / "harness" / "feedback" / "LESSONS.md"
    if not lessons_dst.is_file():
        lessons_dst.write_text("# Lessons (append-only)\n\n", encoding="utf-8", newline="\n")

    (target / "harness" / "state").mkdir(parents=True, exist_ok=True)
    (target / "harness" / ".install-mode").write_text("embedded\n", encoding="utf-8", newline="\n")
    shutil.copy2(ROOT / "harness" / "README.md", target / "harness" / "README.md")
    prog_dst = target / "harness" / "state" / "PROGRESS.md"
    if not prog_dst.is_file():
        today_s = datetime.now(timezone.utc).date().isoformat()
        prog_dst.write_text(
            "---\n"
            "project: none\n"
            "slug: none\n"
            "phase: 0\n"
            "phase_status: idle\n"
            "gates: {G1: pending, G2: pending, G3: pending, G4: pending, G5: pending, G6: pending, G7: pending}\n"
            'next: "Listo para trabajar en modo rapido o iniciar con /protocol start <slug>"\n'
            f"updated: {today_s}\n"
            "---\n\n"
            "# Progress\n\n"
            "## Log\n\n"
            f"- {today_s}: IT Engine Lab instalado en `{target.name}`.\n",
            encoding="utf-8",
            newline="\n",
        )
    if not (target / "harness" / "state" / "DECISIONS.md").is_file():
        (target / "harness" / "state" / "DECISIONS.md").write_text("# Decisions (ADR-lite log)\n", encoding="utf-8", newline="\n")

    # CONSTITUTION.md & AGENTS.md
    const_dst = target / "CONSTITUTION.md"
    if const_dst.is_file() and const_dst.read_bytes() != (ROOT / "CONSTITUTION.md").read_bytes():
        shutil.copy2(const_dst, Path(str(const_dst) + ".bak"))
        backups += 1
    shutil.copy2(ROOT / "CONSTITUTION.md", const_dst)

    agents_src = (ROOT / "rules" / "AGENTS.md") if plugin_layout else (ROOT / "AGENTS.md")
    agents_dst = target / "AGENTS.md"
    if agents_dst.is_file() and "# IT Engine Lab" not in agents_dst.read_text(encoding="utf-8", errors="replace"):
        shutil.copy2(agents_src, target / "AGENTS.harness.md")
        print("  AGENTS.md exists — wrote harness router as AGENTS.harness.md (include it from AGENTS.md)")
    else:
        shutil.copy2(agents_src, agents_dst)

    copy_ide_bridges(ROOT, target)
    apply_profile_filter(target, profile)
    if no_duplicate and (
        (GLOBAL_PLUGIN_DST / "plugin.json").is_file() or os.environ.get("IT_ENGINE_LAB_ASSUME_PLUGIN") == "1"
    ):
        for rel_d in (target / ".agents" / "skills", target / ".agents" / "agents"):
            if rel_d.is_dir():
                shutil.rmtree(rel_d)
        (target / "harness" / ".install-mode").write_text("plugin-dedup\n", encoding="utf-8", newline="\n")
        print("  --no-duplicate: global plugin detected; omitted local .agents/skills and .agents/agents.")
    ensure_gitignore_lines(target)
    if backups:
        print(f"  {backups} existing file(s) backed up as *.bak")
    print(f"Done (profile={profile}). Open {target} in Antigravity, VS Code, or Gemini CLI and run /harness-doctor.")
    return 0


def cmd_repair(from_git: bool, run_tests: bool) -> int:
    print(f"== IT Engine Lab repair @ {ROOT} ==")
    mode_file = ROOT / "harness" / ".install-mode"
    mode = mode_file.read_text(encoding="utf-8").splitlines()[0].strip() if mode_file.is_file() else "workspace"

    inv_candidates = [
        ROOT / "scripts" / "inventory.txt",
        ROOT / ".agents" / "skills" / "harness-doctor" / "scripts" / "inventory.txt",
    ]
    inv_path = next((p for p in inv_candidates if p.is_file() and p.stat().st_size > 0), None)
    if inv_path is None:
        print("FAIL inventory.txt missing; run `python scripts/build_antigravity_harness.py` first.")
        return 2

    missing: list[str] = []
    empty: list[str] = []
    total = 0
    for raw in inv_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("[ws] "):
            if mode == "embedded":
                continue
            line = line[5:].strip()
        total += 1
        p = ROOT / line
        if not p.exists():
            missing.append(line)
        elif p.is_file() and p.stat().st_size == 0:
            empty.append(line)

    if (missing or empty) and from_git and shutil.which("git") and (ROOT / ".git").exists():
        restored = 0
        for rel in list(missing) + list(empty):
            proc = subprocess.run(["git", "-C", str(ROOT), "checkout", "HEAD", "--", rel], capture_output=True)
            if proc.returncode == 0 and (ROOT / rel).is_file() and (ROOT / rel).stat().st_size > 0:
                print(f"  restored from git: {rel}")
                restored += 1
                if rel in missing:
                    missing.remove(rel)
                if rel in empty:
                    empty.remove(rel)
        if restored:
            print(f"PASS restored {restored} file(s) from git")

    if missing or empty:
        print(f"FAIL inventory: {len(missing)} missing, {len(empty)} empty (of {total})")
        for m in missing:
            print(f"  missing: {m}")
        for e in empty:
            print(f"  empty:   {e}")
        return 2
    print(f"PASS inventory: {total}/{total} required files present and non-empty")

    # Recreate runtime state files if missing
    state_dir = ROOT / "harness" / "state"
    state_dir.mkdir(parents=True, exist_ok=True)
    (ROOT / "harness" / "specs" / "projects").mkdir(parents=True, exist_ok=True)
    (ROOT / "harness" / "feedback").mkdir(parents=True, exist_ok=True)

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    prog = state_dir / "PROGRESS.md"
    if not prog.is_file() or prog.stat().st_size == 0:
        prog.write_text(
            f"---\nproject: none\nslug: none\nphase: 0\nphase_status: idle\ngates: {{}}\n"
            f'next: Start a project with /protocol start <slug> "<brief>", or run a quick task.\n'
            f"updated: {today}\n---\n\n# Progress\n\n## Log\n\n"
            f"- {today} · harness · state recreated by install_antigravity.py --repair. No active project.\n",
            encoding="utf-8",
            newline="\n",
        )
        print("WARN recreated missing harness/state/PROGRESS.md")

    dec = state_dir / "DECISIONS.md"
    if not dec.is_file() or dec.stat().st_size == 0:
        dec.write_text("# Decisions (ADR-lite log)\n\n", encoding="utf-8", newline="\n")
        print("WARN recreated missing harness/state/DECISIONS.md")

    lessons = ROOT / "harness" / "feedback" / "LESSONS.md"
    if not lessons.is_file():
        lessons.write_text("# Lessons (append-only)\n\n", encoding="utf-8", newline="\n")

    val_script = ROOT / ".agents" / "skills" / "harness-doctor" / "scripts" / "validate.py"
    vrc = subprocess.run([sys.executable, str(val_script), str(ROOT)]).returncode
    trc = 0
    if run_tests and (ROOT / "scripts" / "test_hooks.py").is_file():
        trc = subprocess.run([sys.executable, str(ROOT / "scripts" / "test_hooks.py")]).returncode
    return 0 if (vrc == 0 and trc == 0) else 1


def cmd_scaffold(dir_str: str, slug: str) -> int:
    if not re.match(r"^[A-Za-z0-9][A-Za-z0-9._-]*$", slug):
        print(f"ERROR: invalid slug '{slug}'", file=sys.stderr)
        return 1
    target = Path(dir_str).resolve()
    target.mkdir(parents=True, exist_ok=True)
    if any(target.iterdir()):
        print(f"ERROR: {target} is not empty", file=sys.stderr)
        return 1
    src = ROOT / "templates" / "project-scaffold"
    shutil.copytree(src, target, dirs_exist_ok=True)
    for fname in ("AGENTS.md", "README.md"):
        p = target / fname
        if p.is_file():
            txt = p.read_text(encoding="utf-8").replace("<slug>", slug).replace("<project-name>", slug)
            p.write_text(txt, encoding="utf-8", newline="\n")
    (ROOT / "harness" / "specs" / "projects" / slug).mkdir(parents=True, exist_ok=True)
    print(f"Scaffolded project '{slug}' at {target}")
    return 0


def cmd_office(out_path: str | None) -> int:
    render_script = SCRIPT_DIR / "render_office_snapshot.py"
    if not render_script.is_file():
        render_script = ROOT / ".agents" / "scripts" / "render_office_snapshot.py"
    dst = Path(out_path).resolve() if out_path else (Path.cwd().resolve() / "harness" / "state" / "office.html")
    return subprocess.run(
        [sys.executable, str(render_script), "--workspace", str(Path.cwd().resolve()), "--out", str(dst)]
    ).returncode


def cmd_toggle_plugin(disabled: bool) -> int:
    pjson = GLOBAL_PLUGIN_DST / "plugin.json"
    if not pjson.is_file():
        print(f"ERROR: global plugin not installed at {GLOBAL_PLUGIN_DST}", file=sys.stderr)
        return 1
    try:
        data = json.loads(pjson.read_text(encoding="utf-8"))
        if disabled:
            data["disabled"] = True
        else:
            data.pop("disabled", None)
        pjson.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")
    except Exception as exc:
        print(f"ERROR: failed updating {pjson}: {exc}", file=sys.stderr)
        return 1
    state_lbl = "PAUSED (disabled=true)" if disabled else "ACTIVE (enabled)"
    print(f"Global Antigravity plugin {state_lbl}: {pjson}")
    return 0


def _resolve_cli_bin_dir(cli_dir: str | None = None) -> Path:
    if cli_dir:
        return Path(cli_dir).expanduser().resolve()
    if os.name == "nt":
        sc_dir = Path(sysconfig.get_path("scripts") or str(Path.home() / "AppData" / "Local" / "Programs" / "it-engine-lab" / "bin"))
        try:
            sc_dir.mkdir(parents=True, exist_ok=True)
            probe = sc_dir / ".it_engine_write_probe"
            probe.write_text("ok", encoding="utf-8", newline="\n")
            probe.unlink(missing_ok=True)
            return sc_dir
        except Exception:
            return Path.home() / "AppData" / "Local" / "Programs" / "it-engine-lab" / "bin"
    xdg_bin = os.environ.get("XDG_BIN_HOME", "").strip()
    if xdg_bin:
        return Path(xdg_bin).expanduser().resolve()
    return Path.home() / ".local" / "bin"


def cmd_install_cli(cli_dir: str | None = None) -> int:
    cli_script = ROOT / "scripts" / "harness_cli.py"
    if not cli_script.is_file():
        cli_script = ROOT / ".agents" / "scripts" / "harness_cli.py"
    if not cli_script.is_file():
        print(f"ERROR: harness_cli.py not found under {ROOT}", file=sys.stderr)
        return 1

    bin_dir = _resolve_cli_bin_dir(cli_dir)
    bin_dir.mkdir(parents=True, exist_ok=True)
    installed: list[str] = []
    posix_script = str(cli_script.resolve()).replace("\\", "/")
    posix_py_hint = str(Path(sys.executable).resolve()).replace("\\", "/") if os.name != "nt" else ""
    hint_block = (
        f'if [ -z "$PY" ] && _py_ok "{posix_py_hint}"; then\n'
        f'  PY="{posix_py_hint}"\n'
        "fi\n"
        if posix_py_hint
        else ""
    )
    sh_body = (
        "#!/bin/sh\n"
        "PY=\"\"\n"
        "_py_ok() {\n"
        "  command -v \"$1\" >/dev/null 2>&1 && \"$1\" -c \"import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)\" >/dev/null 2>&1\n"
        "}\n"
        "if command -v python3 >/dev/null 2>&1 && _py_ok python3; then\n"
        "  PY=python3\n"
        "fi\n"
        f"{hint_block}"
        "if [ -z \"$PY\" ]; then\n"
        "  for cand in python3.14 python3.13 python3.12 python3.11 python; do\n"
        "    if _py_ok \"$cand\"; then\n"
        "      PY=\"$cand\"\n"
        "      break\n"
        "    fi\n"
        "  done\n"
        "fi\n"
        "if [ -z \"$PY\" ]; then\n"
        "  printf '%s\\n' 'ERROR: python3/python (>=3.11) not found on PATH.' >&2\n"
        "  exit 127\n"
        "fi\n"
        f'exec "$PY" "{posix_script}" "$@"\n'
    )
    sh_path = bin_dir / "it-engine"
    sh_path.write_text(sh_body, encoding="utf-8", newline="\n")
    try:
        sh_path.chmod(0o755)
    except OSError:
        pass
    installed.append(str(sh_path))

    if os.name == "nt":
        cmd_body = f'@echo off\r\n"{sys.executable}" "{cli_script.resolve()}" %*\r\n'
        cmd_path = bin_dir / "it-engine.cmd"
        cmd_path.write_text(cmd_body, encoding="utf-8", newline="")
        installed.append(str(cmd_path))

    in_path = any(
        os.path.normcase(str(Path(p).resolve())) == os.path.normcase(str(bin_dir))
        for p in os.environ.get("PATH", "").split(os.pathsep)
        if p.strip()
    )
    print(f"Installed global 'it-engine' CLI into: {bin_dir}")
    for fp in installed:
        print(f"  -> {fp}")
    if not in_path:
        print(f"NOTE: Add {bin_dir} to your PATH to invoke 'it-engine' from any folder.")
    else:
        print("PATH check: READY ('it-engine --help' available from any folder).")
    return 0


def cmd_uninstall_cli(cli_dir: str | None = None) -> int:
    bin_dir = _resolve_cli_bin_dir(cli_dir)
    removed: list[str] = []
    for name in ("it-engine", "it-engine.cmd"):
        fp = bin_dir / name
        if fp.is_file() or fp.is_symlink():
            fp.unlink()
            removed.append(str(fp))
    if removed:
        print(f"Removed global 'it-engine' CLI shim(s) from {bin_dir}:")
        for rp in removed:
            print(f"  -> {rp}")
    else:
        print(f"No 'it-engine' CLI shims found in {bin_dir}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="IT Engine Lab Antigravity installer & repair CLI")
    parser.add_argument("--preflight", action="store_true", help="Check machine prerequisites")
    parser.add_argument("--check", action="store_true", help="Validate workspace and plugin bundle")
    parser.add_argument("--test", action="store_true", help="Run hook contract test suite (standalone or with --repair)")
    parser.add_argument("--install-plugin", action="store_true", help="Install global Antigravity plugin")
    parser.add_argument("--uninstall-plugin", action="store_true", help="Remove global Antigravity plugin")
    parser.add_argument("--install-cli", action="store_true", help="Install global 'it-engine' command shim (Linux/Windows/macOS)")
    parser.add_argument("--uninstall-cli", action="store_true", help="Remove global 'it-engine' command shim")
    parser.add_argument("--cli-dir", metavar="DIR", help="Custom target bin directory for --install-cli / --uninstall-cli")
    parser.add_argument("--pause-plugin", action="store_true", help="Disable global plugin (disabled=true) without removing files")
    parser.add_argument("--resume-plugin", action="store_true", help="Re-enable paused global plugin")
    parser.add_argument("--into", metavar="REPO", help="Embed full harness + Multi-IDE bridges into another repo")
    parser.add_argument("--rules-into", metavar="REPO", help="Install 11 glob rules + CONSTITUTION.md into a repo (plugin mode)")
    parser.add_argument("--ide-into", metavar="REPO", help="Install Multi-IDE & CLI bridges (VS Code, Gemini CLI, Copilot) into a repo")
    parser.add_argument("--profile", default="enterprise", choices=["enterprise", "tech", "business", "lean", "nano", "auto"], help="Agent/skill scope profile for --into / --ide-into")
    parser.add_argument("--no-duplicate", action="store_true", help="Omit local .agents/skills and .agents/agents in --into when global plugin is installed")
    parser.add_argument("--repair", action="store_true", help="Verify inventory, recreate missing state, and run doctor")
    parser.add_argument("--scaffold", nargs=2, metavar=("DIR", "SLUG"), help="Create new project from scaffold")
    parser.add_argument("--office", action="store_true", help="Render standalone HTML Virtual Agent Office snapshot")
    parser.add_argument("--from-git", action="store_true", help="Restore missing tracked files from git (with --repair)")
    parser.add_argument("--out", metavar="PATH", help="Output HTML path (with --office)")
    args = parser.parse_args()

    if args.preflight:
        return cmd_preflight()
    if args.check:
        return cmd_check()
    if args.install_plugin:
        return cmd_install_plugin()
    if args.uninstall_plugin:
        return cmd_uninstall_plugin()
    if args.install_cli:
        return cmd_install_cli(cli_dir=args.cli_dir)
    if args.uninstall_cli:
        return cmd_uninstall_cli(cli_dir=args.cli_dir)
    if args.pause_plugin:
        return cmd_toggle_plugin(disabled=True)
    if args.resume_plugin:
        return cmd_toggle_plugin(disabled=False)
    if args.into:
        return cmd_into(args.into, profile=args.profile, no_duplicate=bool(args.no_duplicate))
    if args.rules_into:
        return cmd_rules_into(args.rules_into)
    if args.ide_into:
        return cmd_ide_into(args.ide_into, profile=args.profile)
    if args.repair:
        return cmd_repair(args.from_git, args.test)
    if args.test:
        return cmd_test()
    if args.scaffold:
        return cmd_scaffold(args.scaffold[0], args.scaffold[1])
    if args.office:
        return cmd_office(args.out)
    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

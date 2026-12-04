#!/usr/bin/env python3
"""IT Engine Lab — cross-platform Antigravity installation & integrity validator."""

from __future__ import annotations

import ast
import json
import os
import py_compile
import re
import subprocess
import sys
from pathlib import Path


ALLOWED_AGENT_TOOLS = {
    "read_file",
    "edit_file",
    "write_file",
    "run_command",
    "manage_task",
    "search_web",
}
ALLOWED_AGENT_MODELS = {"inherit", "flash_lite", "flash", "pro"}
ALLOWED_PLUGIN_KEYS = {
    "name",
    "displayName",
    "version",
    "description",
    "logo",
    "suggestedPrompts",
    "author",
    "homepage",
    "repository",
    "disabled",
}


def detect_root(argv: list[str]) -> tuple[Path, bool]:
    report = "--report" in argv
    explicit = [a for a in argv if a != "--report"]
    if explicit:
        root = Path(explicit[0]).resolve()
    else:
        script_path = Path(__file__).resolve()
        candidate = script_path.parents[4]
        if (candidate / ".agents").is_dir() or (candidate / "plugin.json").is_file():
            root = candidate
        else:
            root = script_path.parents[3]
    return root, report


def parse_frontmatter(text: str) -> tuple[dict[str, object], str] | None:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return None
    fm_lines = lines[1:end_idx]
    data: dict[str, object] = {}
    i = 0
    while i < len(fm_lines):
        line = fm_lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        if ":" not in line:
            i += 1
            continue
        k, v = line.split(":", 1)
        k = k.strip()
        v = v.strip()
        if v in (">-", ">", "|-", "|"):
            block: list[str] = []
            i += 1
            while i < len(fm_lines) and (fm_lines[i].startswith("  ") or not fm_lines[i].strip()):
                block.append(fm_lines[i].strip())
                i += 1
            data[k] = " ".join(b for b in block if b)
            continue
        if v == "":
            items: list[str] = []
            j = i + 1
            while j < len(fm_lines) and fm_lines[j].lstrip().startswith("- "):
                items.append(fm_lines[j].lstrip()[2:].strip().strip('"').strip("'"))
                j += 1
            if items:
                data[k] = items
                i = j
                continue
        if v.startswith("[") and v.endswith("]"):
            inner = [x.strip().strip('"').strip("'") for x in v[1:-1].split(",") if x.strip()]
            data[k] = inner
        elif v in ("true", "True"):
            data[k] = True
        elif v in ("false", "False"):
            data[k] = False
        else:
            if (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
                v = v[1:-1]
            data[k] = v
        i += 1
    body = "\n".join(lines[end_idx + 1 :])
    return data, body


def run_hook(hook_script: Path, event: str, payload: dict[str, object]) -> dict[str, object]:
    env = os.environ.copy()
    env["IT_ENGINE_LAB_AUDIT"] = "0"
    proc = subprocess.run(
        [sys.executable, str(hook_script), event],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        env=env,
        timeout=10,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"hook {event} exited {proc.returncode}: {proc.stderr.strip()}")
    return json.loads(proc.stdout)


def main() -> int:
    root, report = detect_root(sys.argv[1:])
    is_plugin = (root / "plugin.json").is_file()
    mode = "plugin" if is_plugin else "workspace"

    passes = 0
    fails = 0
    warns = 0

    def ok(msg: str) -> None:
        nonlocal passes
        passes += 1
        if not report:
            print(f"PASS {msg}")

    def bad(msg: str) -> None:
        nonlocal fails
        fails += 1
        print(f"FAIL {msg}")

    def warn(msg: str) -> None:
        nonlocal warns
        warns += 1
        print(f"WARN {msg}")

    print(f"== IT Engine Lab Antigravity doctor @ {root} (mode: {mode}) ==")

    base_cfg = root if is_plugin else (root / ".agents")
    router_file = (root / "rules" / "AGENTS.md") if is_plugin else (root / "AGENTS.md")
    hooks_json = (root / "hooks.json") if is_plugin else (base_cfg / "hooks.json")
    hook_script = base_cfg / "scripts" / "agy_hooks.py"

    # 1. Governance router & Constitution
    if router_file.is_file():
        txt = router_file.read_text(encoding="utf-8", errors="replace")
        size_bytes = len(txt.encode("utf-8"))
        lines_n = len(txt.splitlines())
        if txt.lstrip().startswith("---"):
            bad(f"{router_file.name} must not have YAML frontmatter")
        elif size_bytes > 24000:
            bad(f"{router_file.name} is {size_bytes} bytes (>24000 byte limit)")
        else:
            ok(f"{router_file.name} valid ({lines_n} lines, {size_bytes} bytes <= 24000)")
    else:
        bad(f"missing router {router_file}")

    const_file = root / "CONSTITUTION.md"
    if const_file.is_file() and const_file.stat().st_size > 0:
        ok("CONSTITUTION.md present and non-empty")
    else:
        bad("CONSTITUTION.md missing or empty")

    if is_plugin:
        pjson = root / "plugin.json"
        try:
            pdata = json.loads(pjson.read_text(encoding="utf-8"))
            extra_keys = set(pdata.keys()) - ALLOWED_PLUGIN_KEYS
            if extra_keys:
                bad(f"plugin.json contains unsupported top-level keys: {sorted(extra_keys)}")
            elif not re.match(r"^[a-z0-9]+(-[a-z0-9]+)*$", str(pdata.get("name", ""))):
                bad("plugin.json invalid kebab-case name")
            elif len(str(pdata.get("description", ""))) > 200:
                warn("plugin.json description is over 200 chars")
            else:
                ok(f"plugin.json valid ({pdata.get('name')} v{pdata.get('version')}, strict keys)")
            logo_rel = pdata.get("logo")
            if logo_rel and not (root / str(logo_rel)).is_file():
                bad(f"plugin.json logo missing: {logo_rel}")
        except Exception as exc:
            bad(f"plugin.json invalid JSON: {exc}")

        mcp_cfg = root / "mcp_config.json"
        if mcp_cfg.is_file():
            try:
                mdata = json.loads(mcp_cfg.read_text(encoding="utf-8"))
                if "office" in (mdata.get("mcpServers") or {}):
                    ok("mcp_config.json valid (exposes 'office' MCP App server)")
                else:
                    bad("mcp_config.json missing 'office' server entry")
            except Exception as exc:
                bad(f"mcp_config.json parse error: {exc}")
        else:
            bad("missing plugin mcp_config.json")

    # 2. Hooks JSON & Python engine
    if hooks_json.is_file():
        try:
            hdata = json.loads(hooks_json.read_text(encoding="utf-8"))
            if not isinstance(hdata, dict) or not hdata:
                bad("hooks.json must map at least one hook name")
            else:
                expected_events = {"SessionStart", "PreInvocation", "PreToolUse", "PostToolUse", "Stop"}
                found_events = set()
                for group in hdata.values():
                    if isinstance(group, dict):
                        found_events.update(group.keys())
                missing_ev = expected_events - found_events
                if missing_ev:
                    bad(f"hooks.json missing events: {sorted(missing_ev)}")
                else:
                    ok("hooks.json valid and registers all 5 lifecycle events")
        except Exception as exc:
            bad(f"hooks.json parse error: {exc}")
    else:
        bad(f"missing {hooks_json}")

    if hook_script.is_file():
        try:
            py_files = sorted(hook_script.parent.glob("*.py"))
            for pyf in py_files:
                py_compile.compile(str(pyf), doraise=True)
            extra_n = max(0, len(py_files) - 1)
            ok(f"{hook_script.name} compiles cleanly (+{extra_n} sibling modules)")
        except Exception as exc:
            bad(f"{hook_script.name} compile error: {exc}")
    else:
        bad(f"missing hook script {hook_script}")

    # 3. Rules
    rules_dir = base_cfg / "rules"
    rule_files = sorted(p for p in rules_dir.glob("*.md") if p.name not in ("AGENTS.md", "GEMINI.md"))
    if len(rule_files) != 11:
        warn(f"expected 11 glob rules in {rules_dir}, found {len(rule_files)}")
    bad_rules = 0
    for rf in rule_files:
        parsed = parse_frontmatter(rf.read_text(encoding="utf-8", errors="replace"))
        if not parsed:
            bad(f"rule {rf.name} missing YAML frontmatter")
            bad_rules += 1
            continue
        fm, _ = parsed
        if fm.get("trigger") != "glob":
            bad(f"rule {rf.name} trigger must be 'glob'")
            bad_rules += 1
        globs = fm.get("globs")
        if not isinstance(globs, str) or not globs.strip() or "{" in globs or "}" in globs:
            bad(f"rule {rf.name} globs must be a comma-separated string without {{}} braces")
            bad_rules += 1
        if not str(fm.get("description", "")).strip():
            bad(f"rule {rf.name} missing description")
            bad_rules += 1
    if bad_rules == 0 and rule_files:
        ok(f"rules: {len(rule_files)} glob rules valid")

    # 4. Agents
    agents_dir = base_cfg / "agents"
    agent_files = sorted(agents_dir.glob("*.md"))
    if len(agent_files) < 17:
        warn(f"expected >= 17 subagents in {agents_dir}, found {len(agent_files)}")
    bad_agents = 0
    for af in agent_files:
        parsed = parse_frontmatter(af.read_text(encoding="utf-8", errors="replace"))
        if not parsed:
            bad(f"agent {af.name} missing YAML frontmatter")
            bad_agents += 1
            continue
        fm, _ = parsed
        if fm.get("name") != af.stem:
            bad(f"agent {af.name} name '{fm.get('name')}' != '{af.stem}'")
            bad_agents += 1
        if fm.get("model") is not None and fm.get("model") not in ALLOWED_AGENT_MODELS:
            bad(f"agent {af.name} invalid model '{fm.get('model')}'")
            bad_agents += 1
        tools = fm.get("tools")
        if not isinstance(tools, list) or not tools or any(t not in ALLOWED_AGENT_TOOLS for t in tools):
            bad(f"agent {af.name} invalid tools list: {tools}")
            bad_agents += 1
    if bad_agents == 0 and agent_files:
        ok(f"agents: {len(agent_files)} custom subagents valid")

    # 5. Skills
    skills_dir = base_cfg / "skills"
    skill_dirs = sorted(p for p in skills_dir.iterdir() if p.is_dir())
    if len(skill_dirs) < 50:
        warn(f"expected >= 50 skills in {skills_dir}, found {len(skill_dirs)}")
    bad_skills = 0
    for sd in skill_dirs:
        sf = sd / "SKILL.md"
        if not sf.is_file() or sf.stat().st_size == 0:
            bad(f"skill {sd.name} missing or empty SKILL.md")
            bad_skills += 1
            continue
        txt = sf.read_text(encoding="utf-8", errors="replace")
        parsed = parse_frontmatter(txt)
        if not parsed:
            bad(f"skill {sd.name} missing YAML frontmatter")
            bad_skills += 1
            continue
        fm, _ = parsed
        if fm.get("name") != sd.name:
            bad(f"skill {sd.name} frontmatter name '{fm.get('name')}' != '{sd.name}'")
            bad_skills += 1
        desc = str(fm.get("description", ""))
        if not desc or len(desc) > 1024:
            bad(f"skill {sd.name} description missing or > 1024 chars ({len(desc)})")
            bad_skills += 1
        if "CLAUDE_SKILL_DIR" in txt:
            bad(f"skill {sd.name} still contains CLAUDE_SKILL_DIR")
            bad_skills += 1
        if "allowed-tools" in fm or "argument-hint" in fm or fm.get("disable-model-invocation") is True:
            bad(f"skill {sd.name} contains blocked/Claude-only frontmatter keys")
            bad_skills += 1
    if (skills_dir / "credentials").exists():
        bad("skill 'credentials' collides with chemistry plugin; rename to 'harness-credentials'")
        bad_skills += 1
    if bad_skills == 0 and skill_dirs:
        ok(f"skills: {len(skill_dirs)} skills valid and discoverable (incl. virtual-office & parallel-workflows)")

    # 6. Critical actions, routing.yaml, workflows, and Virtual Office components
    crit_file = root / "harness" / "restrictions" / "critical-actions.txt"
    if crit_file.is_file():
        cnt = 0
        bad_rx = 0
        for idx, line in enumerate(crit_file.read_text(encoding="utf-8").splitlines(), 1):
            s = line.strip()
            if not s or s.startswith("#") or " ::: " not in s:
                continue
            cnt += 1
            parts = s.split(" ::: ", 2)
            try:
                re.compile(parts[1], re.IGNORECASE)
            except re.error as exc:
                bad(f"critical-actions.txt line {idx} invalid regex: {exc}")
                bad_rx += 1
        if bad_rx == 0 and cnt >= 97:
            ok(f"critical-actions.txt: {cnt} regex rules compile cleanly")
        elif cnt < 97:
            bad(f"critical-actions.txt expected >= 97 rules, got {cnt}")
    else:
        bad(f"missing {crit_file}")

    routing_file = root / "harness" / "models" / "routing.yaml"
    if routing_file.is_file():
        rtxt = routing_file.read_text(encoding="utf-8")
        needed_tokens = ("Gemini 4 Hydrogen", "Gemini 4 Argon", "Gemini 4 Neon", "Gemini 4 Carbon", "antigravity_slot", "flash_lite", "flash", "pro", "very_high")
        if all(a in rtxt for a in needed_tokens):
            ok("routing.yaml maps Gemini 4 tiers, effort levels (low->very_high) & slots (flash_lite/flash/pro)")
        else:
            bad("routing.yaml missing Gemini 4 tiers, very_high effort, or Antigravity slots")
    else:
        bad(f"missing {routing_file}")

    wf_dir = root / "harness" / "workflows"
    wf_files = sorted(wf_dir.glob("*.py")) if wf_dir.is_dir() else []
    bad_wf = 0
    for wf in wf_files:
        try:
            compile(wf.read_text(encoding="utf-8"), str(wf), "exec", flags=ast.PyCF_ONLY_AST | ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
        except SyntaxError as exc:
            bad(f"workflow {wf.name} syntax error: {exc}")
            bad_wf += 1
    if len(wf_files) >= 3 and bad_wf == 0:
        ok(f"workflows: {len(wf_files)} run_workflow scripts parse cleanly")
    elif len(wf_files) < 3:
        bad(f"expected >= 3 workflows in {wf_dir}, found {len(wf_files)}")

    mcp_srv = base_cfg / "scripts" / "office_mcp_server.py"
    office_dir = base_cfg / "assets" / "office"
    office_index = office_dir / "index.html"
    office_bridge = office_dir / "js" / "mcp-bridge.js"
    legacy_tpl = base_cfg / "assets" / "office_template.html"
    if not is_plugin and (root / "assets" / "office_template.html").is_file():
        bad("obsolete monolithic assets/office_template.html still exists (must be modular assets/office/ components only)")
    if legacy_tpl.is_file():
        bad(f"obsolete monolithic {legacy_tpl} still exists")
    if mcp_srv.is_file() and office_index.is_file() and office_bridge.is_file():
        try:
            py_compile.compile(str(mcp_srv), doraise=True)
            ok("Virtual Office MCP server & modular components present and valid")
        except Exception as exc:
            bad(f"office_mcp_server.py compile error: {exc}")
    else:
        bad(f"missing Virtual Office assets ({mcp_srv} / {office_index} / {office_bridge})")

    # 7. State files (workspace mode)
    if not is_plugin:
        for st in (root / "harness" / "state" / "PROGRESS.md", root / "harness" / "feedback" / "LESSONS.md"):
            if st.is_file() and st.stat().st_size > 0:
                ok(f"{st.relative_to(root)} present")
            else:
                bad(f"missing {st.relative_to(root)}")

    # 8. Live simulated hook checks
    if hook_script.is_file():
        try:
            test_cwd = str(root) if not is_plugin else str(Path.home())
            r1 = run_hook(
                hook_script,
                "guard-command",
                {"cwd": test_cwd, "toolCall": {"name": "run_command", "args": {"CommandLine": "rm -rf /"}}},
            )
            r2 = run_hook(
                hook_script,
                "guard-command",
                {
                    "cwd": test_cwd,
                    "toolCall": {"name": "run_command", "args": {"CommandLine": "Remove-Item -Recurse -Force C:\\"}},
                },
            )
            r3 = run_hook(
                hook_script,
                "guard-command",
                {"cwd": test_cwd, "toolCall": {"name": "run_command", "args": {"CommandLine": "terraform apply tfplan"}}},
            )
            r4 = run_hook(
                hook_script,
                "guard-command",
                {"cwd": test_cwd, "toolCall": {"name": "run_command", "args": {"CommandLine": "pytest -q"}}},
            )
            r5 = run_hook(
                hook_script,
                "guard-command",
                {"cwd": test_cwd, "toolCall": {"name": "run_command", "args": {"CommandLine": "git status"}}},
            )
            r6 = run_hook(
                hook_script,
                "protect-files",
                {"cwd": test_cwd, "toolCall": {"name": "read_file", "args": {"Path": ".env"}}},
            )
            r7 = run_hook(
                hook_script,
                "protect-files",
                {"cwd": test_cwd, "toolCall": {"name": "read_file", "args": {"Path": ".env.example"}}},
            )
            if (
                r1.get("decision") == "deny"
                and r2.get("decision") == "deny"
                and r3.get("decision") == "force_ask"
                and r4.get("decision") == "allow"
                and "exec-test" in str((r4.get("overwrite") or {}).get("CommandLine", ""))
                and r5.get("decision") == "allow"
                and r6.get("decision") == "deny"
                and r7.get("decision") == "allow"
            ):
                ok("simulated hook checks (deny, force_ask, pytest filter overwrite, allow, .env protect)")
            else:
                bad(f"simulated hook check unexpected decisions: {[r1, r2, r3, r4, r5, r6, r7]}")
        except Exception as exc:
            bad(f"simulated hook check error: {exc}")

    print(f"== summary: {passes} pass, {warns} warn, {fails} fail ==")
    if report:
        return 0
    return 1 if fails > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())

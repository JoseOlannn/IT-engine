#!/usr/bin/env python3
"""IT Engine Lab — Session, Prompt Routing, Post-Edit Lint, Telemetry & Stop-Gate Hooks.

Pure Python 3 stdlib. Depends on `hooks_core`, `routing_engine`, `harness_hookify`,
`harness_instincts`, and `harness_gates` (plus optional lazy `runtime_detector` / `harness_eco`).
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

try:
    from hooks_core import (
        READ_TOOLS,
        SKILL_MD_READ_RE,
        SKILL_TO_STAFF,
        WRITE_TOOLS,
        Context,
        detect_prompt_role_or_skill,
        detect_prompt_secrets,
        extract_tool_info,
        format_pretool_decision,
        infer_role_for_path,
        normalize_target_path,
        resolve_model_info,
        update_live_activity,
        utc_now,
        write_active_workspace_pointer,
        write_atomic_json,
    )
    from routing_engine import classify_task_effort, effort_for_tier
except ImportError:
    from .hooks_core import (
        READ_TOOLS,
        SKILL_MD_READ_RE,
        SKILL_TO_STAFF,
        WRITE_TOOLS,
        Context,
        detect_prompt_role_or_skill,
        detect_prompt_secrets,
        extract_tool_info,
        format_pretool_decision,
        infer_role_for_path,
        normalize_target_path,
        resolve_model_info,
        update_live_activity,
        utc_now,
        write_active_workspace_pointer,
        write_atomic_json,
    )
    from .routing_engine import classify_task_effort, effort_for_tier

try:
    from harness_hookify import evaluate_hookify, get_hook_profile, is_hook_enabled  # noqa: E402
except Exception:
    def get_hook_profile(_root: Path | None = None) -> str:
        return "standard"

    def is_hook_enabled(_hid: str, _root: Path | None = None, _min: str = "standard") -> bool:
        return True

    def evaluate_hookify(_root: Path, _ev: str, _txt: str) -> list[dict[str, str]]:
        return []

try:
    from harness_instincts import top_instincts_snippet  # noqa: E402
except Exception:
    def top_instincts_snippet(*_a: Any, **_kw: Any) -> str:
        return ""

try:
    from harness_gates import WORK_MODE_DIRECTIVES, get_work_mode  # noqa: E402
except Exception:
    WORK_MODE_DIRECTIVES = {}

    def get_work_mode(_root: Path) -> str:
        return "auto"


# ---------------------------------------------------------------------------
# Event 1: SessionStart
# ---------------------------------------------------------------------------

def _append_session_file_sections(ctx: Context, lines: list[str]) -> None:
    if ctx.snapshot_file.is_file():
        try:
            snap_lines = [
                sl for sl in ctx.snapshot_file.read_text(encoding="utf-8", errors="replace").splitlines()[:18]
                if not sl.strip().startswith("snapshot:")
            ]
            if snap_lines:
                lines.append("- Latest workspace snapshot:")
                lines.extend(f"  {sl}" for sl in snap_lines)
        except Exception:
            pass

    if ctx.lessons_file.is_file():
        try:
            lessons = [
                l for l in ctx.lessons_file.read_text(encoding="utf-8", errors="replace").splitlines()
                if l.startswith("- ")
            ][-3:]
            if lessons:
                lines.append("- Most recent lessons (harness/feedback/LESSONS.md):")
                lines.extend(f"  {l[:160]}" for l in lessons)
        except Exception:
            pass


def handle_session_start(ctx: Context) -> dict[str, Any]:
    write_active_workspace_pointer(ctx)
    lines: list[str] = [f"## IT Engine Lab session context ({ctx.mode} mode)"]
    fields = ctx.parse_progress()
    project = fields.get("project", "")
    slug = fields.get("slug") or project
    phase = fields.get("phase", "?")
    status = fields.get("phase_status", "unknown")
    nxt = fields.get("next", "")

    if project and project != "none":
        lines.append(f"- Active project: {project} (slug: {slug}) — phase {phase}/7, status {status}")
        if nxt:
            lines.append(f"- Next action: {nxt}")
        tasks_path = ctx.project_root / "harness" / "specs" / "projects" / slug / "tasks.md"
        if tasks_path.is_file():
            try:
                open_tasks = [
                    l for l in tasks_path.read_text(encoding="utf-8", errors="replace").splitlines()
                    if l.startswith("- [ ]")
                ][:3]
                if open_tasks:
                    lines.append("- Open tasks (first 3):")
                    lines.extend(f"  {t}" for t in open_tasks)
            except Exception:
                pass
        lines.append(f"- Details: harness/state/PROGRESS.md · specs: harness/specs/projects/{slug}/")
    else:
        lines.append('- No active project. Start one with `/protocol start <slug> "<brief>"` or work on a quick task.')

    _append_session_file_sections(ctx, lines)

    if ctx.is_unverified():
        lines.append("- Edits from a previous turn are still unverified: run the relevant check before finishing.")
    if is_hook_enabled("instincts-inject", ctx.project_root, "standard"):
        inst_snip = top_instincts_snippet(ctx.project_root)
        if inst_snip:
            lines.append(f"- {inst_snip}")
    if ctx.mode == "plugin":
        rules_dir = ctx.project_root / ".agents" / "rules"
        rule_count = len([p for p in rules_dir.glob("*.md")]) if rules_dir.is_dir() else 0
        if rule_count < 11:
            installer = ctx.harness_root / "scripts" / "install_antigravity.py"
            lines.append(
                f"- Path-scoped rules status: {rule_count}/11 installed in project. "
                f'To install language/IaC glob rules here, run: `python "{installer}" --rules-into "{ctx.project_root}"`'
            )

    lines.append(
        "- Reminder: evidence rule (Art. I), one task at a time (Art. VII), confirm critical actions (Art. III, force_ask), update PROGRESS.md."
    )

    if project and project != "none":
        seed_line = f"[it-engine-lab] project={project} phase={phase}/7 status={status}"
        if nxt:
            seed_line += f' next="{nxt}"'
        if ctx.is_unverified():
            seed_line += " unverified-edits=yes"
        try:
            ctx.ensure_state_dir()
            write_atomic_json(ctx.state_dir / ".session-state-seed.json", {"project": project, "state_line": seed_line, "ts": time.time()})
        except Exception:
            pass

    steps: list[dict[str, Any]] = [{"systemMessage": {"systemMessage": "\n".join(lines)}}]
    if ctx.mode == "plugin":
        harness_const = ctx.harness_root / "CONSTITUTION.md"
        if not (ctx.project_root / "CONSTITUTION.md").is_file() and not (ctx.project_root / "AGENTS.md").is_file() and harness_const.is_file():
            try:
                const_text = harness_const.read_text(encoding="utf-8", errors="replace").strip()
                if const_text:
                    steps.append({"systemMessage": {"systemMessage": const_text}})
            except Exception:
                pass
    return {"injectSteps": steps}


# ---------------------------------------------------------------------------
# Event 2: PreInvocation
# ---------------------------------------------------------------------------

def _auto_handoff_enabled() -> bool:
    """Return False only when IT_ENGINE_LAB_AUTO_HANDOFF is explicitly '0'.

    Default (unset, '1', or any other value) preserves automatic HANDOFF.md refresh
    so existing FinOps budget-alert behavior remains deterministic.
    """
    return os.environ.get("IT_ENGINE_LAB_AUTO_HANDOFF") != "0"


def _check_finops_budget_alert(
    ctx: Context,
    conv_id: str,
    real_tel: dict[str, Any],
    real_ctx_tok: int,
    real_cache_pct: float,
    cache: dict[str, str],
    chunks: list[str],
) -> bool:
    if not ctx.audit_file.is_file():
        return False
    try:
        c_ev = 0
        c_hi = 0
        for _aln in ctx.audit_file.read_text(encoding="utf-8", errors="replace").splitlines()[-300:]:
            try:
                _aev = json.loads(_aln)
            except Exception:
                continue
            if str(_aev.get("session") or "") == conv_id:
                c_ev += 1
                if _aev.get("event") == "route" and _aev.get("tier") in ("T2", "T3"):
                    c_hi += 1
        compact_thr = int(os.environ.get("IT_ENGINE_LAB_COMPACT_TOKENS", "120000") or 120000)
        use_real_ctx = bool(real_tel.get("available") and real_ctx_tok > 0)
        should_warn = (real_ctx_tok >= compact_thr) if use_real_ctx else (c_ev >= 25 or c_hi >= 6)
        warn_key = f"ctx:{real_ctx_tok // max(1, compact_thr)}" if use_real_ctx else str(max(1, c_ev // 40))
        if not should_warn or cache.get("budgetWarnBucket") == warn_key:
            return False
        handoff_note = "ejecuta `python scripts/harness_cli.py handoff` + `/compact` o baja tareas S/M a T0/T1."
        if _auto_handoff_enabled():
            try:
                from harness_eco import generate_handoff_snapshot  # noqa: E402

                generate_handoff_snapshot(ctx.project_root, ctx.harness_root)
                handoff_note = "`harness/state/HANDOFF.md` actualizado automaticamente; listo para `/compact` o baja tareas S/M a T0/T1."
            except Exception:
                pass
        if use_real_ctx:
            chunks.append(f"[it-engine-lab][finops] Contexto alto (~{real_ctx_tok:,} tok >= {compact_thr:,}, cache {real_cache_pct:.1f}%): {handoff_note}")
        else:
            chunks.append(f"[it-engine-lab][finops] Sesión larga ({c_ev} eventos, {c_hi} en T2+): {handoff_note}")
        cache["budgetWarnBucket"] = warn_key
        return True
    except Exception:
        return False


def _handle_prompt_routing(
    ctx: Context,
    conv_id: str,
    last_input: str,
    prompt_hash: str,
    cur_phase_int: int,
    fields: dict[str, str],
    cache: dict[str, str],
    chunks: list[str],
) -> bool:
    dirty = False
    matched_roles = detect_prompt_role_or_skill(last_input)
    primary = matched_roles[0] if matched_roles else "orquestador"
    c_tier, c_slot, c_model, c_eff_en, c_eff_es = classify_task_effort(last_input, primary, cur_phase_int)
    summary_txt = re.sub(r"\s+", " ", last_input.strip())[:90]
    real_tel: dict[str, Any] = {}
    try:
        from runtime_detector import read_antigravity_transcript_telemetry  # noqa: E402

        real_tel = read_antigravity_transcript_telemetry(conv_id)
    except Exception:
        real_tel = {}
    real_model_disp = str(real_tel.get("active_model_display") or "") if real_tel.get("available") else ""
    real_cache_pct = float(real_tel.get("cache_hit_pct") or 0.0) if real_tel.get("available") else 0.0
    real_ctx_tok = int(real_tel.get("latest_context_tokens") or 0) if real_tel.get("available") else 0

    if cache.get("lastRouteHash") != prompt_hash:
        rt_summary = summary_txt or "Solicitud en chat"
        if not ctx.is_duplicate_recent_route(c_tier, rt_summary):
            route_ev: dict[str, Any] = {
                "ts": utc_now(), "event": "route", "session": conv_id, "type": primary,
                "tier": c_tier, "model_slot": c_slot, "model_name": c_model,
                "effort": c_eff_en, "effort_es": c_eff_es, "summary": rt_summary,
            }
            if real_model_disp:
                route_ev["real_model"] = real_model_disp
                route_ev["cache_hit_pct"] = real_cache_pct
            ctx.write_audit(route_ev)
        cache["lastRouteHash"] = prompt_hash
        dirty = True

    if matched_roles and cache.get("lastSkillPromptHash") != prompt_hash:
        for rid in matched_roles[:3]:
            r_tier, r_slot, r_model, r_eff_en, r_eff_es = classify_task_effort(last_input, rid, cur_phase_int)
            ctx.write_audit({
                "ts": utc_now(), "event": "skill", "session": conv_id, "type": rid,
                "caller": "orquestador", "callee": rid, "model_slot": r_slot, "model_name": r_model,
                "tier": r_tier, "effort": r_eff_en, "effort_es": r_eff_es, "summary": summary_txt,
            })
        update_live_activity(
            ctx, status="thinking", active_agent=primary,
            caller="orquestador" if primary != "orquestador" else "",
            callee=primary if primary != "orquestador" else "",
            active_tool="prompt", active_target="", active_summary=summary_txt,
            model_slot=c_slot, model_name=c_model, tier=c_tier, effort=c_eff_en, effort_es=c_eff_es,
            prompt_tier=c_tier, prompt_slot=c_slot, prompt_model=c_model, prompt_effort=c_eff_en, prompt_effort_es=c_eff_es,
            current_focus="", steps=[], real_model=real_model_disp, cache_hit_pct=real_cache_pct,
        )
        cache["lastSkillPromptHash"] = prompt_hash
        dirty = True
    elif cache.get("lastPromptHash") != prompt_hash:
        update_live_activity(
            ctx, status="thinking", active_agent=primary, caller="", callee="",
            active_tool="prompt", active_target="", active_summary=summary_txt or "Analizando solicitud...",
            model_slot=c_slot, model_name=c_model, tier=c_tier, effort=c_eff_en, effort_es=c_eff_es,
            prompt_tier=c_tier, prompt_slot=c_slot, prompt_model=c_model, prompt_effort=c_eff_en, prompt_effort_es=c_eff_es,
            current_focus="", steps=[], real_model=real_model_disp, cache_hit_pct=real_cache_pct,
        )
        cache["lastPromptHash"] = prompt_hash
        dirty = True

    effort_line = f"[it-engine-lab][effort] role={primary} tier={c_tier} effort={c_eff_es} ({c_eff_en}) model={c_model} delegate_slot={c_slot}"
    if os.environ.get("IT_ENGINE_LAB_VERBOSE_HOOKS", "0") == "1" and (matched_roles or c_tier != "T2") and cache.get("lastEffortLine") != effort_line:
        chunks.append(effort_line)
        cache["lastEffortLine"] = effort_line
        dirty = True

    if cache.get("lastProtocolPromptHash") != prompt_hash and re.search(r"/protocol\b", last_input, re.IGNORECASE) and not re.search(r"/protocol\s+(status|close)\b", last_input, re.IGNORECASE):
        cur_status = str(fields.get("phase_status") or "").lower()
        if cur_phase_int >= 7 or cur_status in ("completed", "done") or re.search(r"\b(reiniciar|reset|nuevo|start)\b", last_input, re.IGNORECASE):
            chunks.append(
                "[it-engine-lab][protocol] Run 'python scripts/harness_cli.py start <new-slug> \"<brief>\"' "
                "(or 'python scripts/harness_cli.py reset') so PROGRESS.md resets to phase=1 and gates G1..G7=pending before G1."
            )
            cache["lastProtocolPromptHash"] = prompt_hash
            dirty = True

    if _check_finops_budget_alert(ctx, conv_id, real_tel, real_ctx_tok, real_cache_pct, cache, chunks):
        dirty = True
    return dirty


def _drain_pending_lint(ctx: Context, chunks: list[str]) -> None:
    if not ctx.pending_lint_file.is_file():
        return
    try:
        lint_msg = ctx.pending_lint_file.read_text(encoding="utf-8", errors="replace").strip()
        ctx.pending_lint_file.write_text("", encoding="utf-8", newline="\n")
        ctx.pending_lint_file.unlink(missing_ok=True)
        if lint_msg:
            chunks.append(lint_msg)
    except Exception:
        pass


def _append_dedup_state_line(ctx: Context, fields: dict[str, str], cache: dict[str, str], chunks: list[str]) -> bool:
    project = fields.get("project", "")
    if not project or project == "none":
        return False
    state_line = f"[it-engine-lab] project={project} phase={fields.get('phase', '?')}/7 status={fields.get('phase_status', 'unknown')}"
    if fields.get("next"):
        state_line += f' next="{fields["next"]}"'
    if ctx.is_unverified():
        state_line += " unverified-edits=yes"
    if cache.get("lastStateLine") == state_line:
        return False
    if not cache.get("lastStateLine"):
        seed_f = ctx.state_dir / ".session-state-seed.json"
        if seed_f.is_file():
            try:
                seed_data = json.loads(seed_f.read_text(encoding="utf-8", errors="replace"))
                if seed_data.get("state_line") == state_line and (time.time() - float(seed_data.get("ts") or 0)) < 600.0:
                    cache["lastStateLine"] = state_line
                    return True
            except Exception:
                pass
    chunks.append(state_line)
    cache["lastStateLine"] = state_line
    return True


def handle_pre_invocation(ctx: Context) -> dict[str, Any]:
    write_active_workspace_pointer(ctx)
    conv_id = re.sub(r"[^A-Za-z0-9_-]", "_", str(ctx.payload.get("conversationId") or "default"))
    cache_file = ctx.state_dir / f".preinv-{conv_id}.json"
    cache: dict[str, str] = {}
    if cache_file.is_file():
        try:
            cache = json.loads(cache_file.read_text(encoding="utf-8"))
        except Exception:
            cache = {}

    chunks: list[str] = []
    cache_dirty = False
    last_input = str(ctx.payload.get("lastUserInput") or ctx.payload.get("prompt") or "")
    fields = ctx.parse_progress()
    try:
        cur_phase_int = int(fields.get("phase") or 0)
    except ValueError:
        cur_phase_int = 0

    if last_input:
        prompt_hash = hashlib.sha256(last_input.encode("utf-8", errors="replace")).hexdigest()
        kinds = detect_prompt_secrets(last_input)
        if kinds:
            if cache.get("lastSecretPromptHash") != prompt_hash:
                chunks.append(
                    f"[it-engine-lab][Constitution Art. IV] The user's message contains what looks like a secret ({', '.join(kinds)}). "
                    "In your reply: do NOT repeat it anywhere — not in code, export/env lines, config, commands or examples; "
                    "write placeholders such as <your-secret-key> or reference a profile/secret manager/env var by name; "
                    "tell the user to rotate it because it was shared in chat; never write it to a file."
                )
                cache["lastSecretPromptHash"] = prompt_hash
                cache_dirty = True
        elif _handle_prompt_routing(ctx, conv_id, last_input, prompt_hash, cur_phase_int, fields, cache, chunks):
            cache_dirty = True

    _drain_pending_lint(ctx, chunks)

    work_mode = get_work_mode(ctx.project_root)
    if work_mode in WORK_MODE_DIRECTIVES:
        mode_line = f"[it-engine-lab][mode={work_mode}] {WORK_MODE_DIRECTIVES[work_mode]}"
        if cache.get("lastWorkModeLine") != mode_line:
            chunks.append(mode_line)
            cache["lastWorkModeLine"] = mode_line
            cache_dirty = True

    if last_input and is_hook_enabled("hookify", ctx.project_root, "standard"):
        for hit in evaluate_hookify(ctx.project_root, "prompt", last_input):
            chunks.append(f"[it-engine-lab][hookify:{hit['name']} ({hit['action']})] {hit['message']}")

    if _append_dedup_state_line(ctx, fields, cache, chunks):
        cache_dirty = True

    if cache_dirty:
        ctx.ensure_state_dir()
        write_atomic_json(cache_file, cache)

    return {"injectSteps": [{"systemMessage": {"systemMessage": "\n".join(chunks)}}]} if chunks else {}


# ---------------------------------------------------------------------------
# Event 5: PostToolUse (edit/write) -> post-edit
# ---------------------------------------------------------------------------

CODE_EXTS = {
    ".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".go", ".java", ".kt",
    ".scala", ".rs", ".rb", ".php", ".cs", ".c", ".cpp", ".h", ".hpp", ".swift",
    ".sh", ".bash", ".zsh", ".ps1", ".tf", ".tfvars", ".hcl", ".sql", ".proto",
    ".graphql", ".gradle", ".pom", ".toml",
}


def is_code_file(path: Path) -> bool:
    name = path.name.lower()
    if "dockerfile" in name or "containerfile" in name:
        return True
    return path.suffix.lower() in CODE_EXTS


def _fast_lint_enabled(project_root: Path | None) -> bool:
    raw = os.environ.get("IT_ENGINE_LAB_FAST_LINT")
    if raw is not None:
        return raw == "1"
    return get_hook_profile(project_root) == "strict"


def run_syntax_check(path: Path, project_root: Path | None = None) -> str:
    lower = path.name.lower()
    ext = path.suffix.lower()
    errs: list[str] = []

    def check_cmd(label: str, cmd: list[str]) -> None:
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            if proc.returncode != 0:
                out = (proc.stdout + "\n" + proc.stderr).strip().splitlines()[:25]
                errs.append(f"[{label}] " + "\n".join(out))
        except Exception:
            pass

    if ext == ".py":
        if "workflows" in path.parts or "workflows_src" in path.parts:
            import ast
            try:
                compile(path.read_text(encoding="utf-8"), str(path), "exec", flags=ast.PyCF_ONLY_AST | ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
            except SyntaxError as exc:
                errs.append(f"[workflow-ast] {exc}")
        elif shutil.which("ruff"):
            check_cmd("ruff (syntax/undefined names)", ["ruff", "check", "--quiet", "--no-fix", "--isolated", "--select", "E9,F63,F7,F821,F822,F823", str(path)])
        else:
            check_cmd("py_compile", [sys.executable, "-m", "py_compile", str(path)])
    elif ext == ".json":
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            errs.append(f"[json] {exc}")
    elif ext == ".toml":
        try:
            import tomllib
            with path.open("rb") as fh:
                tomllib.load(fh)
        except Exception as exc:
            errs.append(f"[toml] {exc}")
    elif ext in (".js", ".mjs", ".cjs") and shutil.which("node"):
        check_cmd("node --check", ["node", "--check", str(path)])
    elif ext in (".ts", ".tsx", ".jsx") and _fast_lint_enabled(project_root):
        if shutil.which("biome"):
            check_cmd("biome check", ["biome", "check", "--no-errors-on-unmatched", str(path)])
        elif shutil.which("eslint"):
            check_cmd("eslint", ["eslint", "--quiet", str(path)])
    elif ext in (".yml", ".yaml") and _fast_lint_enabled(project_root) and shutil.which("yamllint"):
        check_cmd("yamllint", ["yamllint", "-f", "parsable", str(path)])
    elif ext in (".tf", ".tfvars") and shutil.which("terraform"):
        check_cmd("terraform fmt", ["terraform", "fmt", "-check", "-diff", str(path)])
    elif ext == ".go" and shutil.which("gofmt"):
        try:
            proc = subprocess.run(["gofmt", "-l", str(path)], capture_output=True, text=True, timeout=5)
            if proc.stdout.strip():
                errs.append(f"[gofmt] needs formatting: {proc.stdout.strip()}")
        except Exception:
            pass
    elif ext in (".sh", ".bash") and shutil.which("bash"):
        check_cmd("bash -n", ["bash", "-n", str(path)])
    elif ("dockerfile" in lower or "containerfile" in lower) and shutil.which("hadolint"):
        check_cmd("hadolint", ["hadolint", str(path)])

    return "\n".join(errs)


def handle_post_edit(ctx: Context) -> dict[str, Any]:
    _, args, _ = extract_tool_info(ctx.payload)
    raw_path = str(args.get("Path") or args.get("TargetFile") or args.get("file_path") or args.get("path") or "")
    if not raw_path:
        return {}

    target = normalize_target_path(ctx, raw_path)
    if not target.is_file():
        return {}

    try:
        rel_posix = target.relative_to(ctx.project_root).as_posix().lower()
    except ValueError:
        rel_posix = target.as_posix().lower()

    in_harness_meta = rel_posix.startswith(".agents/") or (rel_posix.startswith("harness/") and not rel_posix.endswith(".py"))
    if is_code_file(target) and not in_harness_meta:
        try:
            ctx.ensure_state_dir()
            ctx.unverified_file.write_text(utc_now() + "\n", encoding="utf-8", newline="\n")
        except Exception:
            pass

    rid = infer_role_for_path(rel_posix)
    slot, tier, model_name = resolve_model_info("inherit", rid)
    eff_en, eff_es = effort_for_tier(tier)
    ctx.write_audit({
        "ts": utc_now(), "event": "edit", "type": rid,
        "caller": "orquestador" if rid != "orquestador" else "",
        "callee": rid if rid != "orquestador" else "",
        "model_slot": slot, "model_name": model_name, "tier": tier,
        "effort": eff_en, "effort_es": eff_es, "path": rel_posix, "summary": f"Editó {rel_posix}"[:100],
    })
    update_live_activity(
        ctx, status="running", active_agent=rid,
        caller="orquestador" if rid != "orquestador" else "",
        callee=rid if rid != "orquestador" else "",
        active_tool="edit", active_target=rel_posix, active_summary=f"Editó {rel_posix}"[:100],
        model_slot=slot, model_name=model_name, tier=tier, effort=eff_en, effort_es=eff_es,
    )

    if os.environ.get("IT_ENGINE_LAB_LINT_ON_EDIT", os.environ.get("IT_HARNESS_LINT_ON_EDIT", "1")) == "1":
        err_text = run_syntax_check(target, ctx.project_root)
        if err_text:
            try:
                ctx.ensure_state_dir()
                msg = f"IT Engine Lab post-edit check found problems in {raw_path}:\n{err_text}"
                existing = ctx.pending_lint_file.read_text(encoding="utf-8", errors="replace").strip() if ctx.pending_lint_file.is_file() else ""
                ctx.pending_lint_file.write_text((f"{existing}\n{msg}".strip() if existing else msg) + "\n", encoding="utf-8", newline="\n")
            except Exception:
                pass

    ctx.write_snapshot()
    return {}


# ---------------------------------------------------------------------------
# Event 6: Track Activity & Audit-and-Verify
# ---------------------------------------------------------------------------

VERIFY_CMD_RE = re.compile(
    r"(^|[;&|]|\()\s*(?:sudo\s+|time\s+|env\s+)?(?:"
    r"pytest|python(?:3|\.exe)?\s+-m\s+(?:pytest|unittest|py_compile)|"
    r"python(?:3|\.exe)?\s+[^\n]*(?:test_hooks\.py|test_v[56]_features\.py|validate\.py|run_evals_offline\.py|install_antigravity\.py\s+--(?:test|check))|"
    r"[^\n]*agy_hooks\.py[\"']?\s+exec-test|"
    r"npm\s+(?:test|run\s+(?:test|lint|build|typecheck))|"
    r"pnpm\s+(?:test|lint|build)|yarn\s+(?:test|lint|build)|"
    r"npx\s+(?:tsc|eslint|jest|vitest|playwright\s+test)|"
    r"go\s+(?:test|build|vet)|golangci-lint|"
    r"cargo\s+(?:test|build|clippy)|"
    r"mvn\s+(?:test|verify|compile|package)|gradle\s+(?:test|build|check)|\./gradlew|"
    r"make\s+(?:test|lint|check|build)|dotnet\s+(?:test|build)|"
    r"rspec|phpunit|tox|nox|ruff|black|mypy|flake8|pylint|shellcheck|bash\s+-n|"
    r"yamllint|hadolint|tflint|checkov|trivy|tfsec|"
    r"terraform\s+(?:validate|plan|fmt)|kubectl\s+(?:apply\s+--dry-run|diff)|"
    r"helm\s+(?:lint|template)|kustomize\s+build|docker\s+build|docker\s+compose\s+config|"
    r"k6\s+run|bats|ctest|sqlfluff|invoke-pester|pester|"
    r"aws\s+cloudformation\s+validate-template|az\s+deployment\s+group\s+(?:validate|what-if)"
    r")",
    re.IGNORECASE,
)


def _clean_steps_arg(raw_steps: Any) -> tuple[list[dict[str, str]], str]:
    steps_clean: list[dict[str, str]] = []
    active_title = ""
    if isinstance(raw_steps, list):
        for st in raw_steps[:12]:
            if isinstance(st, dict):
                t_str = str(st.get("title") or "").strip()
                s_str = str(st.get("status") or "pending").strip()
                steps_clean.append({"title": t_str, "status": s_str})
                if s_str == "in_progress" and not active_title:
                    active_title = t_str
    return steps_clean, active_title


def _extract_skill_id_from_path(raw_path: str) -> tuple[str, str] | None:
    m_sk = SKILL_MD_READ_RE.search(raw_path)
    if not m_sk:
        return None
    raw_sk = m_sk.group(1).lower()
    if raw_sk.startswith("role-") or raw_sk in SKILL_TO_STAFF:
        return raw_sk, SKILL_TO_STAFF.get(raw_sk, raw_sk)
    return None


def _track_subagent_or_workflow(ctx: Context, tool_name: str, args: dict[str, Any]) -> None:
    if tool_name == "invoke_subagent":
        sub_type = str(args.get("TypeName") or "implementer")
        role_title = str(args.get("Role") or sub_type)
        prompt_txt = re.sub(r"\s+", " ", str(args.get("Prompt") or "").strip())
        slot, tier, model_name = resolve_model_info(str(args.get("Model") or "inherit"), sub_type)
        eff_en, eff_es = effort_for_tier(tier)
        update_live_activity(
            ctx, status="running", active_agent=sub_type,
            caller="orquestador" if sub_type != "orquestador" else "",
            callee=sub_type if sub_type != "orquestador" else "",
            active_tool="invoke_subagent", active_target=role_title,
            active_summary=f"Delegado ({role_title}): {prompt_txt[:75]}" if prompt_txt else f"Delegando a {sub_type}",
            model_slot=slot, model_name=model_name, tier=tier, effort=eff_en, effort_es=eff_es,
        )
    else:
        desc = re.sub(r"\s+", " ", str(args.get("Description") or args.get("ScriptPath") or "Workflow paralelo").strip())
        update_live_activity(
            ctx, status="running", active_agent="orquestador", caller="orquestador", callee="implementer",
            active_tool="run_workflow", active_target=str(args.get("ScriptPath") or ""),
            active_summary=f"Workflow: {desc[:80]}", model_slot="flash", model_name="Gemini 4 Neon", tier="T1",
        )


def handle_track_activity(ctx: Context) -> dict[str, Any]:
    """Lightweight non-blocking PreToolUse observer that feeds live-activity.json in real time."""
    tool_name, args, runtime = extract_tool_info(ctx.payload)
    write_active_workspace_pointer(ctx)

    if tool_name == "update_steps":
        steps_clean, active_title = _clean_steps_arg(args.get("steps"))
        update_live_activity(
            ctx, status="running", active_agent="orquestador", caller="", callee="",
            active_tool="update_steps", active_target="",
            active_summary=f"Paso: {active_title}" if active_title else "Actualizando pasos",
            model_slot="inherit", model_name="Gemini 4 Carbon", tier="T2", steps=steps_clean,
        )
    elif tool_name == "update_focus":
        focus_txt = str(args.get("focus") or "").strip()
        update_live_activity(
            ctx, status="running", active_agent="orquestador", caller="", callee="",
            active_tool="update_focus", active_target="", active_summary=focus_txt or "En progreso",
            model_slot="inherit", model_name="Gemini 4 Carbon", tier="T2", current_focus=focus_txt,
        )
    elif tool_name in ("invoke_subagent", "run_workflow"):
        _track_subagent_or_workflow(ctx, tool_name, args)
    elif tool_name in READ_TOOLS:
        raw_path = str(args.get("Path") or args.get("TargetFile") or args.get("file_path") or args.get("path") or "")
        sk = _extract_skill_id_from_path(raw_path)
        if sk is not None:
            raw_sk, rid = sk
            slot, tier, model_name = resolve_model_info("inherit", rid)
            update_live_activity(
                ctx, status="running", active_agent=rid,
                caller="orquestador" if rid != "orquestador" else "",
                callee=rid if rid != "orquestador" else "",
                active_tool="read_file", active_target=raw_path, active_summary=f"Consultando /{raw_sk}",
                model_slot=slot, model_name=model_name, tier=tier,
            )
    elif tool_name in WRITE_TOOLS:
        raw_path = str(args.get("Path") or args.get("TargetFile") or args.get("file_path") or args.get("path") or "")
        if raw_path:
            target = normalize_target_path(ctx, raw_path)
            try:
                rel_posix = target.relative_to(ctx.project_root).as_posix()
            except ValueError:
                rel_posix = target.as_posix()
            rid = infer_role_for_path(rel_posix.lower())
            slot, tier, model_name = resolve_model_info("inherit", rid)
            update_live_activity(
                ctx, status="running", active_agent=rid,
                caller="orquestador" if rid != "orquestador" else "",
                callee=rid if rid != "orquestador" else "",
                active_tool=tool_name, active_target=rel_posix, active_summary=f"Editando {rel_posix}"[:90],
                model_slot=slot, model_name=model_name, tier=tier,
            )
    elif tool_name in ("run_command", "run_shell_command", "bash"):
        cmd = re.sub(r"\s+", " ", str(args.get("CommandLine") or args.get("command") or "").strip())
        if cmd:
            rid = infer_role_for_path(cmd.lower())
            slot, tier, model_name = resolve_model_info("inherit", rid)
            update_live_activity(
                ctx, status="running", active_agent=rid,
                caller="orquestador" if rid != "orquestador" else "",
                callee=rid if rid != "orquestador" else "",
                active_tool="run_command", active_target="", active_summary=f"Ejecutando: {cmd[:75]}",
                model_slot=slot, model_name=model_name, tier=tier,
            )
    return format_pretool_decision("allow", runtime=runtime)


def _audit_subagent_or_workflow(ctx: Context, conv_id: str, tool_name: str, args: dict[str, Any]) -> None:
    if tool_name == "invoke_subagent":
        sub_type = str(args.get("TypeName") or "implementer")
        raw_model = str(args.get("Model") or "inherit")
        role_title = str(args.get("Role") or sub_type)
        prompt_txt = re.sub(r"\s+", " ", str(args.get("Prompt") or "").strip())
        slot, tier, model_name = resolve_model_info(raw_model, sub_type)
        eff_en, eff_es = effort_for_tier(tier)
        summary_txt = f"Subagente {sub_type} ({role_title}): {prompt_txt[:70]}" if prompt_txt else f"Subagente {sub_type}"
        ctx.write_audit({
            "ts": utc_now(), "event": "agent", "session": conv_id, "type": sub_type,
            "caller": "orquestador", "callee": sub_type, "model": raw_model, "model_slot": slot,
            "model_name": model_name, "tier": tier, "effort": eff_en, "effort_es": eff_es, "summary": summary_txt,
        })
        update_live_activity(
            ctx, status="running", active_agent=sub_type, caller="orquestador", callee=sub_type,
            active_tool="invoke_subagent", active_target=role_title, active_summary=summary_txt,
            model_slot=slot, model_name=model_name, tier=tier, effort=eff_en, effort_es=eff_es,
        )
    else:
        desc = re.sub(r"\s+", " ", str(args.get("Description") or args.get("ScriptPath") or "Workflow paralelo").strip())
        ctx.write_audit({
            "ts": utc_now(), "event": "agent", "session": conv_id, "type": "implementer",
            "caller": "orquestador", "callee": "implementer", "model": "flash", "model_slot": "flash",
            "model_name": "Gemini 4 Neon", "tier": "T1", "effort": "medium", "effort_es": "Medio",
            "summary": f"Workflow: {desc[:80]}",
        })
        update_live_activity(
            ctx, status="running", active_agent="orquestador", caller="orquestador", callee="implementer",
            active_tool="run_workflow", active_summary=f"Workflow: {desc[:80]}",
            model_slot="flash", model_name="Gemini 4 Neon", tier="T1", effort="medium", effort_es="Medio",
        )
    ctx.write_snapshot()


def _audit_command_execution(ctx: Context, conv_id: str, cmd: str) -> None:
    one_line = re.sub(r"[\r\n]+", " ", cmd)
    m_b64 = re.search(r"exec-test\b.*?--cmd-b64\s+([A-Za-z0-9+/=_-]+)", one_line)
    is_exec_test = bool(m_b64)
    if m_b64:
        try:
            padded = m_b64.group(1) + ("=" * (-len(m_b64.group(1)) % 4))
            decoded_cmd = base64.b64decode(padded).decode("utf-8", errors="replace").strip()
            if decoded_cmd:
                one_line = re.sub(r"[\r\n]+", " ", decoded_cmd)
        except Exception:
            pass
    tool_resp = ctx.payload.get("tool_response")
    had_error = bool(ctx.payload.get("error")) or (isinstance(tool_resp, dict) and bool(tool_resp.get("error")))
    inferred_cmd_role = infer_role_for_path(one_line.lower())
    slot, tier, model_name = resolve_model_info("inherit", inferred_cmd_role)
    eff_en, eff_es = effort_for_tier(tier)
    ctx.write_audit({
        "ts": utc_now(), "event": "command", "session": conv_id, "cmd": one_line[:300],
        "type": inferred_cmd_role, "model_slot": slot, "model_name": model_name,
        "tier": tier, "effort": eff_en, "effort_es": eff_es, "error": had_error,
    })
    update_live_activity(
        ctx, status="running", active_agent=inferred_cmd_role,
        caller="orquestador" if inferred_cmd_role != "orquestador" else "",
        callee=inferred_cmd_role if inferred_cmd_role != "orquestador" else "",
        active_tool="run_command", active_target="", active_summary=f"Ejecutó: {one_line[:75]}",
        model_slot=slot, model_name=model_name, tier=tier, effort=eff_en, effort_es=eff_es,
    )
    if not had_error and (is_exec_test or VERIFY_CMD_RE.search(one_line)):
        if not re.search(r"(^|\s)(--version|--help|-h|-V)(\s|$)", one_line):
            ctx.clear_unverified()
    ctx.write_snapshot()


def handle_audit_and_verify(ctx: Context) -> dict[str, Any]:
    tool_name, args, _ = extract_tool_info(ctx.payload)
    conv_id = str(ctx.payload.get("conversationId") or ctx.payload.get("session_id") or "")
    write_active_workspace_pointer(ctx)

    if tool_name == "update_steps":
        steps_clean, active_title = _clean_steps_arg(args.get("steps"))
        update_live_activity(
            ctx, status="running", active_agent="orquestador", active_tool="update_steps",
            active_summary=f"Paso: {active_title}" if active_title else "Actualizando pasos", steps=steps_clean,
        )
        return {}
    if tool_name == "update_focus":
        focus_txt = str(args.get("focus") or "").strip()
        update_live_activity(
            ctx, status="running", active_agent="orquestador", active_tool="update_focus",
            active_summary=focus_txt or "En progreso", current_focus=focus_txt,
        )
        return {}
    if tool_name in ("invoke_subagent", "run_workflow"):
        _audit_subagent_or_workflow(ctx, conv_id, tool_name, args)
        return {}
    if tool_name in READ_TOOLS:
        raw_path = str(args.get("Path") or args.get("TargetFile") or args.get("file_path") or args.get("path") or "")
        sk = _extract_skill_id_from_path(raw_path)
        if sk is not None:
            raw_sk, rid = sk
            slot, tier, model_name = resolve_model_info("inherit", rid)
            eff_en, eff_es = effort_for_tier(tier)
            ctx.write_audit({
                "ts": utc_now(), "event": "skill", "session": conv_id, "type": rid,
                "caller": "orquestador" if rid != "orquestador" else "",
                "callee": rid if rid != "orquestador" else "",
                "model_slot": slot, "model_name": model_name, "tier": tier,
                "effort": eff_en, "effort_es": eff_es, "summary": f"Activó /{raw_sk}",
            })
            update_live_activity(
                ctx, status="running", active_agent=rid,
                caller="orquestador" if rid != "orquestador" else "",
                callee=rid if rid != "orquestador" else "",
                active_tool="read_file", active_target=raw_path, active_summary=f"Activó /{raw_sk}",
                model_slot=slot, model_name=model_name, tier=tier, effort=eff_en, effort_es=eff_es,
            )
        return {}
    if tool_name in WRITE_TOOLS:
        return handle_post_edit(ctx)

    cmd = str(args.get("CommandLine") or args.get("command") or "")
    if cmd.strip():
        _audit_command_execution(ctx, conv_id, cmd)
    return {}


# ---------------------------------------------------------------------------
# Event 7: Stop -> stop-gate
# ---------------------------------------------------------------------------

_DEBUG_STMT_RE = re.compile(r"\b(?:console\.log\s*\(|debugger\s*;|breakpoint\s*\(|pdb\.set_trace\s*\()")
_DEBUG_SKIP_PATH_RE = re.compile(r"(?:^|/)(?:tests?|__tests__|__mocks__|scripts)/|\.(?:test|spec|config)\.", re.IGNORECASE)


def _scan_modified_debug_statements(project_root: Path) -> list[str]:
    """Scan added lines in modified git source files for residual debug statements."""
    if not (project_root / ".git").exists() or not shutil.which("git"):
        return []
    try:
        proc = subprocess.run(
            ["git", "-C", str(project_root), "diff", "-U0", "--", "*.js", "*.jsx", "*.ts", "*.tsx", "*.py"],
            capture_output=True, text=True, timeout=2,
        )
        if proc.returncode != 0 or not proc.stdout:
            return []
    except Exception:
        return []
    hits: list[str] = []
    cur_file = ""
    skip_file = True
    for ln in proc.stdout.splitlines():
        if ln.startswith("+++ b/"):
            cur_file = ln[6:].strip()
            skip_file = bool(_DEBUG_SKIP_PATH_RE.search(cur_file))
        elif not skip_file and ln.startswith("+") and not ln.startswith("+++"):
            if _DEBUG_STMT_RE.search(ln[1:]):
                hits.append(f"{cur_file}: {ln[1:].strip()[:70]}")
                if len(hits) >= 5:
                    break
    return hits


def _record_idle_transition(ctx: Context) -> None:
    prev_live: dict[str, Any] = {}
    if ctx.live_activity_file.is_file():
        try:
            loaded = json.loads(ctx.live_activity_file.read_text(encoding="utf-8", errors="replace"))
            if isinstance(loaded, dict):
                prev_live = loaded
        except Exception:
            prev_live = {}
    raw_prev_summary = str(prev_live.get("active_summary") or prev_live.get("current_focus") or "")
    if str(prev_live.get("status") or "") == "idle" or raw_prev_summary.startswith("Turno completado"):
        prev_agent = str(prev_live.get("last_agent") or prev_live.get("active_agent") or "orquestador")
        prev_summary = str(prev_live.get("last_summary") or "")
        prev_tool = str(prev_live.get("last_tool") or "")
        prev_model = str(prev_live.get("last_model") or prev_live.get("model_name") or "")
        prev_eff = str(prev_live.get("last_effort_es") or prev_live.get("effort_es") or "")
    else:
        prev_agent = str(prev_live.get("active_agent") or "orquestador")
        prev_summary = raw_prev_summary
        prev_tool = str(prev_live.get("active_tool") or "")
        prev_model = str(prev_live.get("model_name") or "")
        prev_eff = str(prev_live.get("effort_es") or "")
    update_live_activity(
        ctx, status="idle", active_agent="orquestador", caller="", callee="", active_tool="", active_target="",
        active_summary="Turno completado — equipo en pausa autónoma", model_slot="inherit",
        model_name="Orquestador (Sesión)", tier="T2", effort="high", effort_es="Alto",
        prompt_tier="", prompt_slot="", prompt_model="", prompt_effort="", prompt_effort_es="",
        last_agent=prev_agent, last_summary=prev_summary, last_tool=prev_tool,
        last_model=prev_model, last_effort_es=prev_eff, completed_at=utc_now(),
    )


def handle_stop_gate(ctx: Context) -> dict[str, Any]:
    ctx.write_snapshot(force_git=True)
    _record_idle_transition(ctx)

    debug_hits: list[str] = []
    if is_hook_enabled("debug-statement-warn", ctx.project_root, "standard"):
        debug_hits = _scan_modified_debug_statements(ctx.project_root)
    debug_note = f" [debug-warn] Limpia sentencias debug antes de commit: {'; '.join(debug_hits)}" if debug_hits else ""

    if os.environ.get("IT_ENGINE_LAB_STOP_GATE", os.environ.get("IT_HARNESS_STOP_GATE", "1")) != "1":
        return {"decision": "allow", "reason": debug_note.strip()} if debug_note else {"decision": "allow"}
    if ctx.payload.get("continuationActive") is True:
        return {"decision": "allow"}
    term_reason = str(ctx.payload.get("terminationReason") or "")
    if term_reason and term_reason not in ("NO_TOOL_CALL", "model_stop"):
        return {"decision": "allow"}
    if ctx.payload.get("fullyIdle") is False:
        return {"decision": "allow"}
    if not ctx.is_unverified():
        return {"decision": "allow", "reason": debug_note.strip()} if debug_note else {"decision": "allow"}

    ctx.clear_unverified()
    return {
        "decision": "continue",
        "reason": (
            "IT Engine Lab verify-before-done gate (Constitution Art. V): code/config files were edited "
            "in this turn without running a verification check (tests, lint, build, plan, dry-run) afterwards. "
            "Run the relevant check now and report its output, or state explicitly why no check can run, "
            "then update harness/state/PROGRESS.md." + debug_note
        ),
    }

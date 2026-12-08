#!/usr/bin/env python3
"""IT Engine Lab — Deterministic Harness Audit Scorecard (/80) (Pure Python 3 stdlib)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any


SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))


def _grade_for_pct(pct: float) -> str:
    if pct >= 92.0:
        return "A+"
    if pct >= 85.0:
        return "A"
    if pct >= 75.0:
        return "B"
    if pct >= 60.0:
        return "C"
    if pct >= 45.0:
        return "D"
    return "F"


def _find_script(root: Path, harness_root: Path, filename: str) -> Path | None:
    for cand in (root / "scripts" / filename, root / ".agents" / "scripts" / filename, harness_root / "scripts" / filename):
        if cand.is_file():
            return cand
    return None


def run_harness_audit(project_root: Path, harness_root: Path | None = None) -> dict[str, Any]:
    """Compute reproducible 8-category (0-10 each, max 80) harness readiness scorecard."""
    root = project_root.resolve()
    hroot = (harness_root or root).resolve()
    categories: list[dict[str, Any]] = []
    failed_checks: list[dict[str, Any]] = []

    def score_cat(cat_id: str, title: str, checks: list[tuple[str, int, bool, str, str]]) -> None:
        earned = 0
        details: list[dict[str, Any]] = []
        for label, pts, ok, rel_path, fix_action in checks:
            if ok:
                earned += pts
            else:
                failed_checks.append(
                    {
                        "category": cat_id,
                        "check": label,
                        "points_lost": pts,
                        "path": rel_path,
                        "action": fix_action,
                    }
                )
            details.append({"check": label, "points": pts if ok else 0, "max_points": pts, "ok": bool(ok), "path": rel_path})
        categories.append({"id": cat_id, "title": title, "score": earned, "max_score": 10, "checks": details})

    # 1. Governance (10)
    agents_md = root / "AGENTS.md"
    agents_bytes = len(agents_md.read_bytes()) if agents_md.is_file() else 0
    const_md = root / "CONSTITUTION.md"
    prog_md = root / "harness" / "state" / "PROGRESS.md"
    specs_ok = any((root / "harness" / "specs" / "projects").glob("*/spec.md")) if (root / "harness" / "specs" / "projects").is_dir() else False
    score_cat(
        "governance",
        "Governance & Specs",
        [
            ("AGENTS.md <= 24KB", 3, agents_md.is_file() and 0 < agents_bytes <= 24000, "AGENTS.md", "Genera AGENTS.md con install_antigravity.py --into ."),
            ("CONSTITUTION.md present", 3, const_md.is_file() and const_md.stat().st_size > 0, "CONSTITUTION.md", "Restaura CONSTITUTION.md en la raiz del workspace"),
            ("PROGRESS.md active", 2, prog_md.is_file() and prog_md.stat().st_size > 0, "harness/state/PROGRESS.md", "Inicializa proyecto con harness_cli.py start <slug>"),
            ("At least one SDD spec.md", 2, specs_ok, "harness/specs/projects/", "Crea spec inicial con harness_cli.py start <slug>"),
        ],
    )

    # 2. Security Guardrails (10)
    crit_f = next((c for c in (root / "harness" / "restrictions" / "critical-actions.txt", hroot / "harness" / "restrictions" / "critical-actions.txt") if c.is_file()), None)
    crit_cnt = 0
    if crit_f:
        crit_cnt = sum(1 for ln in crit_f.read_text(encoding="utf-8", errors="replace").splitlines() if " ::: " in ln and not ln.strip().startswith("#"))
    sec_mod = _find_script(root, hroot, "harness_secrets.py")
    hook_src = _find_script(root, hroot, "agy_hooks_src.py") or _find_script(root, hroot, "agy_hooks.py")
    cfg_prot_ok = bool(hook_src and "PROTECTED_LINTER_CONFIGS" in hook_src.read_text(encoding="utf-8", errors="replace"))
    pre_commit = root / ".git" / "hooks" / "pre-commit"
    pre_ok = pre_commit.is_file() and any(
        tok in pre_commit.read_text(encoding="utf-8", errors="replace")
        for tok in ("it_engine_pre_commit", "IT Engine Lab", "harness")
    )
    score_cat(
        "security",
        "Security Guardrails",
        [
            ("critical-actions.txt >= 120 rules", 3, crit_cnt >= 120, "harness/restrictions/critical-actions.txt", "Reconstruye reglas criticas con build_antigravity_harness.py"),
            ("harness_secrets.py present", 2, sec_mod is not None, ".agents/scripts/harness_secrets.py", "Sincroniza scripts con harness_cli.py drift --fix"),
            ("Linter config-protection active", 2, cfg_prot_ok, ".agents/scripts/agy_hooks.py", "Actualiza agy_hooks_src.py / agy_hooks.py a v6.2+"),
            ("Git pre-commit secret guard installed", 3, pre_ok, ".git/hooks/pre-commit", "Ejecuta: python scripts/harness_cli.py install-git-hooks"),
        ],
    )

    # 3. Context Efficiency (10)
    gemini_md = root / "GEMINI.md"
    gemini_bytes = len(gemini_md.read_bytes()) if gemini_md.is_file() else 999999
    tok_ok = False
    try:
        from harness_eco import audit_token_footprint

        ta = audit_token_footprint(root, hroot)
        tok_ok = int(ta.get("workspace_tokens_per_turn") or 99999) <= 2200
    except Exception:
        tok_ok = False
    score_cat(
        "context_efficiency",
        "Context Efficiency",
        [
            ("AGENTS.md slim <= 4500B", 4, agents_md.is_file() and agents_bytes <= 4500, "AGENTS.md", "Compacta AGENTS.md con build_antigravity_harness.py"),
            ("GEMINI.md slim <= 900B", 3, gemini_md.is_file() and gemini_bytes <= 900, "GEMINI.md", "Genera GEMINI.md compacto con --ide-into"),
            ("Static tokens <= 2200 tok/turn", 3, tok_ok, ".agents/skills/", "Audita con harness_cli.py token-audit y compacta skills"),
        ],
    )

    # 4. Quality Gates & Tests (10)
    gates_ok = False
    try:
        from harness_gates import evaluate_gates

        g_rep = evaluate_gates(root)
        gates_ok = int(g_rep.get("passed") or 0) >= 5
    except Exception:
        gates_ok = False
    ci_ok = (root / ".github" / "workflows" / "ci.yml").is_file()
    tests_ok = (root / "scripts" / "test_hooks.py").is_file() or (root / "tests").is_dir()
    score_cat(
        "quality_gates",
        "Quality Gates & CI",
        [
            ("Gates G1-G7 >= 5 passing", 4, gates_ok, "harness/state/PROGRESS.md", "Revisa y completa compuertas con harness_cli.py gate check"),
            ("CI workflow ci.yml present", 3, ci_ok, ".github/workflows/ci.yml", "Agrega pipeline CI en .github/workflows/ci.yml"),
            ("Automated test suite present", 3, tests_ok, "scripts/test_hooks.py", "Agrega pruebas automatizadas y valida con --test"),
        ],
    )

    # 5. Memory & Instincts (10)
    lessons_ok = (root / "harness" / "feedback" / "LESSONS.md").is_file()
    handoff_ok = (root / "harness" / "state" / "HANDOFF.md").is_file()
    inst_mod = _find_script(root, hroot, "harness_instincts.py")
    score_cat(
        "memory_learning",
        "Memory & Instincts",
        [
            ("PROGRESS.md tracked", 3, prog_md.is_file(), "harness/state/PROGRESS.md", "Inicia seguimiento SDD en PROGRESS.md"),
            ("LESSONS.md feedback log", 3, lessons_ok, "harness/feedback/LESSONS.md", "Registra lecciones en harness/feedback/LESSONS.md"),
            ("HANDOFF.md generated", 2, handoff_ok, "harness/state/HANDOFF.md", "Genera relevo con: python scripts/harness_cli.py handoff"),
            ("Atomic instincts engine present", 2, inst_mod is not None, ".agents/scripts/harness_instincts.py", "Sincroniza harness_instincts.py con drift --fix"),
        ],
    )

    # 6. Evals & Routing (10)
    routing_yaml = next((c for c in (root / "harness" / "models" / "routing.yaml", hroot / "harness" / "models" / "routing.yaml") if c.is_file()), None)
    routing_py = _find_script(root, hroot, "routing_engine.py")
    evals_py = (root / "scripts" / "run_evals_offline.py").is_file()
    score_cat(
        "evals_routing",
        "Evals & Routing",
        [
            ("routing.yaml Gemini 4 configured", 4, routing_yaml is not None, "harness/models/routing.yaml", "Genera harness/models/routing.yaml"),
            ("routing_engine.py single source", 3, routing_py is not None, ".agents/scripts/routing_engine.py", "Sincroniza routing_engine.py con drift --fix"),
            ("Offline behavioural evals present", 3, evals_py, "scripts/run_evals_offline.py", "Agrega scripts/run_evals_offline.py (45 prompts)"),
        ],
    )

    # 7. Multi-IDE & Sync (10)
    vscode_ok = (root / ".vscode" / "tasks.json").is_file() and (root / ".vscode" / "mcp.json").is_file()
    cursor_ok = (root / ".cursor" / "mcp.json").is_file() and (root / ".cursor" / "rules").is_dir()
    gem_cfg_ok = (root / ".gemini" / "settings.json").is_file() and gemini_md.is_file()
    drift_ok = True
    if (root / "scripts" / "build_antigravity_harness.py").is_file():
        try:
            from harness_meta import check_sync_drift

            dr = check_sync_drift(root)
            drift_ok = bool(dr.get("ok"))
        except Exception:
            drift_ok = False
    score_cat(
        "multi_ide_sync",
        "Multi-IDE & Sync",
        [
            ("VS Code MCP + Tasks bridge", 3, vscode_ok, ".vscode/tasks.json", "Genera puentes IDE con install_antigravity.py --ide-into ."),
            ("Cursor MCP + Rules bridge", 3, cursor_ok, ".cursor/mcp.json", "Genera puentes Cursor con --ide-into ."),
            ("Gemini CLI settings + GEMINI.md", 2, gem_cfg_ok, ".gemini/settings.json", "Genera puente Gemini CLI con --ide-into ."),
            ("Zero SHA-256 drift across copies", 2, drift_ok, "scripts/harness_meta.py", "Ejecuta: python scripts/harness_cli.py drift --fix"),
        ],
    )

    # 8. FinOps & Observability (10)
    audit_log = root / "harness" / "state" / "audit.jsonl"
    audit_ok = audit_log.is_file() and audit_log.stat().st_size > 0
    usd_ok = False
    try:
        from harness_eco import estimate_finops_usd

        usd_rep = estimate_finops_usd(root)
        usd_ok = "est_actual_usd" in usd_rep
    except Exception:
        usd_ok = False
    map_ok = (root / "harness" / "state" / "CODEBASE-MAP.md").is_file() or _find_script(root, hroot, "harness_gates.py") is not None
    office_ok = (root / "assets" / "office" / "index.html").is_file() or (root / ".agents" / "assets" / "office" / "index.html").is_file()
    score_cat(
        "finops_observability",
        "FinOps & Observability",
        [
            ("Live audit.jsonl telemetry", 3, audit_ok, "harness/state/audit.jsonl", "Usa herramientas del workspace para activar telemetria"),
            ("FinOps USD estimator available", 3, usd_ok, ".agents/scripts/harness_eco.py", "Actualiza harness_eco.py a v6.1+"),
            ("Codebase map support active", 2, map_ok, "harness/state/CODEBASE-MAP.md", "Ejecuta: python scripts/harness_cli.py map"),
            ("Modular Virtual Office present", 2, office_ok, "assets/office/index.html", "Sincroniza assets/office con drift --fix"),
        ],
    )

    overall = sum(int(c["score"]) for c in categories)
    max_score = sum(int(c["max_score"]) for c in categories) or 80
    pct = round((overall / max_score) * 100.0, 1)
    failed_checks.sort(key=lambda x: (-int(x["points_lost"]), str(x["category"])))
    top_actions = [f"[{fc['category']}] {fc['action']} (+{fc['points_lost']} pts · {fc['path']})" for fc in failed_checks[:3]]

    return {
        "ok": True,
        "workspace": str(root),
        "rubric": "it-engine-lab-v6.2-audit-80",
        "overall_score": overall,
        "max_score": max_score,
        "pct": pct,
        "grade": _grade_for_pct(pct),
        "categories": categories,
        "failed_checks": failed_checks,
        "top_actions": top_actions,
    }


def format_audit_markdown(rep: dict[str, Any]) -> str:
    import harness_ui as ui

    sc = int(rep.get("overall_score") or 0)
    mx = int(rep.get("max_score") or 80)
    pct = float(rep.get("pct") or 0.0)
    grade = str(rep.get("grade") or "-")
    b_kind = "ok" if pct >= 85 else ("warn" if pct >= 60 else "err")
    parts = [
        ui.header(
            "IT Engine Lab — Harness Audit Scorecard",
            f"Workspace: {rep.get('workspace')} · Score: {sc}/{mx} ({pct}%) · Grade {grade}",
            badge_txt=f"{sc}/{mx} · Grade {grade}",
            badge_kind=b_kind,
        )
    ]
    rows: list[list[str]] = []
    for cat in rep.get("categories") or []:
        cs = int(cat["score"])
        cm = int(cat["max_score"])
        st_b = ui.badge("OK", "ok") if cs == cm else ui.badge(f"-{cm - cs}", "warn" if cs >= 6 else "err")
        rows.append([str(cat["title"]), ui.bar(cs, cm, 12), f"{cs}/{cm}", st_b])
    parts.append(ui.table(["Categoria", "Progreso", "Score", "Estado"], rows, right_cols={2}))
    acts = rep.get("top_actions") or []
    parts.append(
        ui.kv_box(
            "Top actions",
            [(f"#{i + 1}", a) for i, a in enumerate(acts)] if acts else [("Estado", ui.green("none (all deterministic checks passed)"))],
            accent="warn" if acts else "ok",
        )
    )
    return "\n".join(parts)

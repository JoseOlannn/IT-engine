#!/usr/bin/env python3
"""IT Engine Lab — Automated Gate Validator, Codebase Map, FinOps Budget, Dedup & Upgrade (v5.1-v5.3)."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


SKIP_DIRS = {
    ".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build",
    "plugin", "it-engine-lab", ".pytest_cache", ".mypy_cache",
}
TEXT_EXTS = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".css", ".html", ".md", ".yaml", ".yml",
    ".json", ".sh", ".ps1", ".toml", ".sql", ".go", ".java", ".kt", ".rs",
}
SECRET_SCAN_RE = re.compile(r"(AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,})")
VERIFY_FIELD_RE = re.compile(r"[`*_]*\bverify[`*_]*\s*:\s*(.+)", re.IGNORECASE)
_ENT_SKILLS = {
    "role-marketing-pm", "role-growth-seo", "role-copywriter-brand", "role-sales-revops",
    "role-customer-success", "role-legal-compliance", "role-finance-bizops",
}
_ENT_AGENTS = {"gtm-strategist", "business-analyst"}
_BIZ_SKILLS = {
    "protocol", "quickstart", "sdd-spec", "sdd-plan", "sdd-tasks", "route",
    "runbook", "retro", "harness-doctor", "virtual-office",
    "role-product-owner", "role-project-manager", "role-data-analyst", "role-ux-ui",
    *_ENT_SKILLS,
}
_BIZ_AGENTS = {"planner", "critic", "researcher", "doc-writer", "retro", *_ENT_AGENTS}
_LEAN_SKILLS = {
    "protocol", "quickstart", "git-workflow", "harness-doctor", "virtual-office",
    "role-developer", "role-ux-ui", "role-backend-api", "role-qa-automation", "role-project-manager",
}
_LEAN_AGENTS = {"planner", "implementer", "tester", "critic", "debugger", "doc-writer"}


def _read_progress_and_tasks(project_root: Path) -> tuple[dict[str, Any], Path | None]:
    prog = project_root / "harness" / "state" / "PROGRESS.md"
    info: dict[str, Any] = {"slug": "none", "phase": 0, "phase_status": "idle", "gates": {}}
    if prog.is_file():
        lines = prog.read_text(encoding="utf-8", errors="replace").splitlines()
        if lines and lines[0].strip() == "---":
            for ln in lines[1:]:
                if ln.strip() == "---":
                    break
                if ":" not in ln:
                    continue
                k, v = (p.strip().strip('"').strip("'") for p in ln.split(":", 1))
                if k == "phase":
                    try:
                        info["phase"] = int(v)
                    except ValueError:
                        info["phase"] = 0
                elif k == "gates" and v.startswith("{") and v.endswith("}"):
                    gm: dict[str, str] = {}
                    for part in v[1:-1].split(","):
                        if ":" in part:
                            gk, gv = part.split(":", 1)
                            gm[gk.strip()] = gv.strip().strip('"').strip("'")
                    info["gates"] = gm
                else:
                    info[k] = v
    slug = str(info.get("slug") or info.get("project") or "none").strip()
    spec_dir = (project_root / "harness" / "specs" / "projects" / slug) if slug and slug != "none" else None
    return info, (spec_dir if spec_dir and spec_dir.is_dir() else None)


def evaluate_gates(project_root: Path, gate_filter: str = "all") -> dict[str, Any]:
    info, spec_dir = _read_progress_and_tasks(project_root)
    slug = str(info.get("slug") or info.get("project") or "none")
    gates_map = info.get("gates") or {}
    state_dir = project_root / "harness" / "state"
    audit_path = state_dir / "audit.jsonl"
    audit_events: list[dict[str, Any]] = []
    if audit_path.is_file():
        for ln in audit_path.read_text(encoding="utf-8", errors="replace").splitlines()[-200:]:
            try:
                audit_events.append(json.loads(ln))
            except Exception:
                pass
    test_log = state_dir / "last-test-output.log"
    test_log_txt = test_log.read_text(encoding="utf-8", errors="replace") if test_log.is_file() else ""
    unverified = (state_dir / ".unverified").is_file()

    def _f(name: str) -> Path | None:
        return (spec_dir / name) if spec_dir and (spec_dir / name).is_file() else None

    results: list[dict[str, str]] = []
    spec_f, plan_f, tasks_f, cred_f, run_f = (_f(n) for n in ("spec.md", "plan.md", "tasks.md", "credentials.md", "runbook.md"))

    g1_txt = spec_f.read_text(encoding="utf-8", errors="replace") if spec_f else ""
    g1_nc = g1_txt.count("[NEEDS CLARIFICATION]")
    g1_ok = bool(spec_f) and g1_nc == 0
    results.append({"gate": "G1", "status": "PASS" if g1_ok else "FAIL", "evidence": f"spec={'ok' if spec_f else 'missing'}, clarifications={g1_nc}"})

    has_critic = any(e.get("type") == "critic" or e.get("callee") == "critic" for e in audit_events)
    g2_ok = str(gates_map.get("G2", "")).lower() == "passed" or has_critic
    results.append({"gate": "G2", "status": "PASS" if g2_ok else "FAIL", "evidence": f"G2={gates_map.get('G2', 'pending')}, critic_audit={has_critic}"})

    tasks_txt = tasks_f.read_text(encoding="utf-8", errors="replace") if tasks_f else ""
    task_lines = [ln for ln in tasks_txt.splitlines() if re.match(r"^- \[[ xX!]\]", ln)]
    verify_cnt = len(VERIFY_FIELD_RE.findall(tasks_txt))
    g3_ok = bool(plan_f) and bool(tasks_f) and (not task_lines or verify_cnt >= len(task_lines))
    results.append({"gate": "G3", "status": "PASS" if g3_ok else "FAIL", "evidence": f"plan={'ok' if plan_f else 'missing'}, tasks={len(task_lines)}, verify={verify_cnt}"})

    cred_txt = cred_f.read_text(encoding="utf-8", errors="replace") if cred_f else ""
    g4_ok = bool(cred_f) and not SECRET_SCAN_RE.search(cred_txt)
    results.append({"gate": "G4", "status": "PASS" if g4_ok else "FAIL", "evidence": f"credentials={'ok' if cred_f else 'missing'}, secrets_leaked={bool(SECRET_SCAN_RE.search(cred_txt))}"})

    log_bad = bool(test_log_txt) and ("failed" in test_log_txt.lower() and "0 failed" not in test_log_txt.lower())
    g5_ok = (not unverified) and (not log_bad) and (str(gates_map.get("G5", "")).lower() == "passed" or bool(test_log_txt))
    results.append({"gate": "G5", "status": "PASS" if g5_ok else "FAIL", "evidence": f"unverified={unverified}, G5={gates_map.get('G5', 'pending')}, test_log={'ok' if test_log_txt else 'none'}"})

    g6_ok = (not unverified) and (not log_bad) and (str(gates_map.get("G6", "")).lower() == "passed")
    results.append({"gate": "G6", "status": "PASS" if g6_ok else "FAIL", "evidence": f"G6={gates_map.get('G6', 'pending')}, unverified={unverified}"})

    lessons_f = project_root / "harness" / "feedback" / "LESSONS.md"
    has_lesson = lessons_f.is_file() and "- LESSON:" in lessons_f.read_text(encoding="utf-8", errors="replace")
    has_doc = bool(run_f) or (project_root / "README.md").is_file()
    g7_ok = has_lesson and has_doc
    results.append({"gate": "G7", "status": "PASS" if g7_ok else "FAIL", "evidence": f"lessons={has_lesson}, doc={'runbook' if run_f else ('README' if has_doc else 'missing')}"})

    if gate_filter and gate_filter.lower() != "all":
        gf = gate_filter.upper()
        results = [r for r in results if r["gate"] == gf]
    passed = sum(1 for r in results if r["status"] == "PASS")
    failed = sum(1 for r in results if r["status"] != "PASS")
    return {
        "project": slug,
        "phase": int(info.get("phase") or 0),
        "phase_status": str(info.get("phase_status") or "idle"),
        "gates": results,
        "passed": passed,
        "failed": failed,
        "ok": failed == 0,
    }


def generate_codebase_map(project_root: Path, out_path: Path | None = None) -> dict[str, Any]:
    root = project_root.resolve()
    out_f = out_path or (root / "harness" / "state" / "CODEBASE-MAP.md")
    out_f.parent.mkdir(parents=True, exist_ok=True)
    dir_counts: dict[str, int] = {}
    files_info: list[tuple[int, str]] = []
    for cur_root, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        rel_dir = Path(cur_root).relative_to(root)
        if any(part == "assets" and rel_dir.parts[:2] == (".agents", "assets") for part in rel_dir.parts):
            continue
        top = rel_dir.parts[0] if rel_dir.parts else "."
        for fn in filenames:
            fp = Path(cur_root) / fn
            if fp.suffix.lower() not in TEXT_EXTS:
                continue
            dir_counts[top] = dir_counts.get(top, 0) + 1
            try:
                lc = len(fp.read_text(encoding="utf-8", errors="ignore").splitlines())
            except Exception:
                lc = 0
            files_info.append((lc, fp.relative_to(root).as_posix()))

    files_info.sort(key=lambda x: (-x[0], x[1]))
    cmds: list[str] = []
    if (root / "scripts" / "harness_cli.py").is_file():
        cmds.append("`python scripts/harness_cli.py health | gate check | map | budget | route \"...\"`")
    if (root / "scripts" / "install_antigravity.py").is_file():
        cmds.append("`python scripts/install_antigravity.py --check | --test`")
    if (root / "package.json").is_file():
        cmds.append("`npm test / npm run build` (ver package.json)")
    if (root / "pyproject.toml").is_file():
        cmds.append("`pytest` (ver pyproject.toml)")

    lines = [
        f"# Codebase Map — {root.name}",
        "",
        "Índice compacto generado por `harness_cli.py map` (léelo antes de explorar directorios enteros).",
        "",
        "## Directorios principales",
    ]
    for dname, cnt in sorted(dir_counts.items(), key=lambda x: (-x[1], x[0]))[:12]:
        lines.append(f"- `{dname}/`: {cnt} archivos fuente")
    lines.extend(["", "## Archivos más relevantes (top 25 por líneas)"])
    for lc, rel in files_info[:25]:
        lines.append(f"- `{rel}` ({lc} L)")
    if cmds:
        lines.extend(["", "## Comandos clave", *[f"- {c}" for c in cmds[:6]]])
    content = "\n".join(lines[:108]) + "\n"
    out_f.write_text(content, encoding="utf-8")
    return {"path": str(out_f), "lines": len(content.splitlines()), "files_indexed": len(files_info)}


def compute_session_budget(project_root: Path, harness_root: Path) -> dict[str, Any]:
    audit_path = project_root / "harness" / "state" / "audit.jsonl"
    counts = {"T0": 0, "T1_fast": 0, "T1": 0, "T2": 0, "T3": 0}
    sessions: dict[str, dict[str, int]] = {}
    last_session = ""
    saved_bytes = 0
    if audit_path.is_file():
        for ln in audit_path.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                ev = json.loads(ln)
            except Exception:
                continue
            sid = str(ev.get("session") or "")
            if sid:
                last_session = sid
                bucket = sessions.setdefault(sid, {"events": 0, "high_routes": 0})
                bucket["events"] += 1
            if ev.get("event") == "route":
                t = str(ev.get("tier") or "")
                if t in counts:
                    counts[t] += 1
                if sid and t in ("T2", "T3"):
                    sessions[sid]["high_routes"] += 1
            saved_bytes += int(ev.get("saved_bytes") or 0)

    total_routes = sum(counts.values())
    high_routes = counts["T2"] + counts["T3"]
    high_pct = round((high_routes / total_routes) * 100.0, 1) if total_routes > 0 else 0.0
    cur_sess = sessions.get(last_session, {"events": 0, "high_routes": 0})
    dup_active = (project_root / ".agents" / "skills").is_dir() and (
        Path.home() / ".gemini" / "config" / "plugins" / "it-engine-lab" / "plugin.json"
    ).is_file()
    recs: list[str] = []
    if dup_active and not (project_root / "scripts" / "build_antigravity_harness.py").is_file():
        recs.append("Ejecuta `python scripts/harness_cli.py dedup --apply` para quitar skills duplicados.")
    if cur_sess["events"] >= 25 or cur_sess["high_routes"] >= 6:
        recs.append("Sesión larga detectada: usa `/compact` para liberar ventana de contexto.")
    if total_routes >= 4 and high_pct > 55.0:
        recs.append(f"{high_pct}% de rutas en T2/T3: usa `/route` o tareas S/M para bajar a Neon/Hydrogen.")
    if not recs:
        recs.append("OK: consumo equilibrado de tiers y contexto.")
    return {
        "route_counts": counts,
        "total_routes": total_routes,
        "high_tier_pct": high_pct,
        "latest_session": last_session or "none",
        "latest_session_events": cur_sess["events"],
        "latest_session_high_routes": cur_sess["high_routes"],
        "est_saved_tokens": saved_bytes // 4,
        "duplicate_plugin_active": dup_active,
        "recommendations": recs,
    }


def dedup_workspace(target_root: Path, apply: bool = False) -> dict[str, Any]:
    target = target_root.resolve()
    if (target / "scripts" / "build_antigravity_harness.py").is_file():
        return {"target": str(target), "skipped_source_repo": True, "removed": [], "ok": True}
    global_ok = (
        Path.home() / ".gemini" / "config" / "plugins" / "it-engine-lab" / "plugin.json"
    ).is_file() or os.environ.get("IT_ENGINE_LAB_ASSUME_PLUGIN") == "1"
    if not global_ok:
        return {"target": str(target), "global_plugin_present": False, "removed": [], "ok": False}
    candidates = [target / ".agents" / "skills", target / ".agents" / "agents"]
    found = [str(p) for p in candidates if p.is_dir()]
    removed: list[str] = []
    if apply:
        for p in candidates:
            if p.is_dir():
                shutil.rmtree(p)
                removed.append(str(p))
        hdir = target / "harness"
        hdir.mkdir(parents=True, exist_ok=True)
        (hdir / ".install-mode").write_text("plugin-dedup\n", encoding="utf-8")
    return {
        "target": str(target),
        "global_plugin_present": True,
        "apply": apply,
        "redundant_dirs": found,
        "removed": removed,
        "ok": True,
    }


def sync_tasks_to_issues(project_root: Path, apply: bool = False) -> dict[str, Any]:
    info, spec_dir = _read_progress_and_tasks(project_root)
    tasks_f = (spec_dir / "tasks.md") if spec_dir else None
    if not tasks_f or not tasks_f.is_file():
        return {"project": info.get("slug", "none"), "dry_run": not apply, "issues": [], "ok": False}

    issues: list[dict[str, Any]] = []
    cur: dict[str, Any] | None = None
    for ln in tasks_f.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"^- \[([ xX!])\]\s+(.+)$", ln)
        if m:
            if cur:
                issues.append(cur)
            mark, raw_title = m.group(1), m.group(2).strip()
            tid_m = re.search(r"\b(T\d+(?:\.\d+)?)\b", raw_title)
            cur = {
                "id": tid_m.group(1) if tid_m else f"T{len(issues) + 1}",
                "title": re.sub(r"[`*]", "", raw_title)[:120],
                "done": mark.lower() == "x",
                "tier": "T1",
                "verify": "",
            }
        elif cur and ln.startswith("  "):
            t_m = re.search(r"\b(T[0-3]|T1_fast)\b", ln)
            if t_m:
                cur["tier"] = t_m.group(1)
            v_m = VERIFY_FIELD_RE.search(ln)
            if v_m:
                cur["verify"] = v_m.group(1).strip().strip("`")
    if cur:
        issues.append(cur)

    planned: list[dict[str, Any]] = []
    gh_bin = shutil.which("gh")
    for it in issues:
        if it["done"]:
            continue
        labels = [f"tier:{it['tier']}", f"phase:{info.get('phase', 1)}"]
        body = f"Proyecto: `{info.get('slug')}`\nTier: `{it['tier']}`\nVerificacion: `{it['verify'] or 'ver tasks.md'}`"
        cmd = ["gh", "issue", "create", "--title", it["title"], "--body", body, "--label", ",".join(labels)]
        entry: dict[str, Any] = {"id": it["id"], "title": it["title"], "labels": labels, "cmd": " ".join(cmd)}
        if apply and gh_bin:
            proc = subprocess.run(cmd, cwd=str(project_root), capture_output=True, text=True, timeout=15)
            entry["returncode"] = proc.returncode
            entry["output"] = (proc.stdout + proc.stderr).strip()
        planned.append(entry)
    return {"project": info.get("slug", "none"), "dry_run": not apply, "gh_available": bool(gh_bin), "issues": planned, "ok": True}


def upgrade_target_repo(source_root: Path, target_root: Path, apply: bool = False) -> dict[str, Any]:
    src = source_root.resolve()
    dst = target_root.resolve()
    if not dst.is_dir() or dst == src:
        return {"target": str(dst), "dry_run": not apply, "updated": [], "preserved": [], "ok": False}

    sync_files = [
        ("AGENTS.md", "AGENTS.md"),
        ("CONSTITUTION.md", "CONSTITUTION.md"),
        ("GEMINI.md", "GEMINI.md"),
        (".gemini/settings.json", ".gemini/settings.json"),
        (".vscode/mcp.json", ".vscode/mcp.json"),
        (".vscode/tasks.json", ".vscode/tasks.json"),
        (".github/copilot-instructions.md", ".github/copilot-instructions.md"),
        (".cursor/mcp.json", ".cursor/mcp.json"),
        (".agents/hooks.json", ".agents/hooks.json"),
        ("harness/restrictions/critical-actions.txt", "harness/restrictions/critical-actions.txt"),
        ("harness/models/routing.yaml", "harness/models/routing.yaml"),
        (".agents/skills/harness-doctor/scripts/validate.py", ".agents/skills/harness-doctor/scripts/validate.py"),
    ]
    for p in sorted((src / ".agents" / "scripts").glob("*.py")):
        rel = f".agents/scripts/{p.name}"
        sync_files.append((rel, rel))

    for d_rel in (".agents/rules", ".agents/assets/office", ".github/instructions", ".cursor/rules"):
        d_src = src / d_rel
        if d_src.is_dir():
            for fp in sorted(d_src.rglob("*")):
                if fp.is_file():
                    rel = fp.relative_to(src).as_posix()
                    sync_files.append((rel, rel))

    mode_f = dst / "harness" / ".install-mode"
    prof_f = dst / "harness" / ".install-profile"
    inst_mode = mode_f.read_text(encoding="utf-8", errors="replace").strip() if mode_f.is_file() else "embedded"
    profile = prof_f.read_text(encoding="utf-8", errors="replace").strip() if prof_f.is_file() else "enterprise"

    if inst_mode != "plugin-dedup":
        if (src / ".agents" / "skills").is_dir():
            for sd in sorted((src / ".agents" / "skills").iterdir()):
                if not sd.is_dir():
                    continue
                if profile == "tech" and sd.name in _ENT_SKILLS:
                    continue
                if profile == "business" and sd.name not in _BIZ_SKILLS:
                    continue
                if profile == "lean" and sd.name not in _LEAN_SKILLS:
                    continue
                for fp in sorted(sd.rglob("*")):
                    if fp.is_file():
                        rel = fp.relative_to(src).as_posix()
                        sync_files.append((rel, rel))
        if (src / ".agents" / "agents").is_dir():
            for af in sorted((src / ".agents" / "agents").glob("*.md")):
                if profile == "tech" and af.stem in _ENT_AGENTS:
                    continue
                if profile == "business" and af.stem not in _BIZ_AGENTS:
                    continue
                if profile == "lean" and af.stem not in _LEAN_AGENTS:
                    continue
                rel = af.relative_to(src).as_posix()
                sync_files.append((rel, rel))

    preserved_rels = [
        "harness/specs",
        "harness/company/BRAND-CONTEXT.md",
        "harness/state/PROGRESS.md",
        "harness/state/DECISIONS.md",
        "harness/feedback/LESSONS.md",
    ]
    preserved = [r for r in preserved_rels if (dst / r).exists()]
    updated: list[str] = []
    seen_dst: set[str] = set()
    for s_rel, d_rel in sync_files:
        if d_rel in seen_dst:
            continue
        seen_dst.add(d_rel)
        sf = src / s_rel
        df = dst / d_rel
        if not sf.is_file():
            continue
        if not df.is_file() or df.read_bytes() != sf.read_bytes():
            updated.append(d_rel)
            if apply:
                df.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(sf, df)
    return {
        "target": str(dst),
        "profile": profile,
        "install_mode": inst_mode,
        "dry_run": not apply,
        "updated": updated,
        "preserved": preserved,
        "ok": True,
    }

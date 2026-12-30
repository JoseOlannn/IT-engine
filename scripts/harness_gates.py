#!/usr/bin/env python3
"""IT Engine Lab — Automated Gate Validator, Codebase Map, FinOps Budget, Dedup & Upgrade (v5.1-v5.3)."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from harness_meta import (  # noqa: E402
    BUSINESS_CORE_AGENTS as _BIZ_AGENTS,
    BUSINESS_CORE_SKILLS as _BIZ_SKILLS,
    ENTERPRISE_AGENT_NAMES as _ENT_AGENTS,
    ENTERPRISE_SKILL_NAMES as _ENT_SKILLS,
    LEAN_CORE_AGENTS as _LEAN_AGENTS,
    LEAN_CORE_SKILLS as _LEAN_SKILLS,
    load_custom_profile,
)
from harness_secrets import has_leaked_secret  # noqa: E402


SKIP_DIRS = {
    ".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build",
    "plugin", "it-engine-lab", ".pytest_cache", ".mypy_cache",
}
TEXT_EXTS = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".css", ".html", ".md", ".yaml", ".yml",
    ".json", ".sh", ".ps1", ".toml", ".sql", ".go", ".java", ".kt", ".rs",
}
VERIFY_FIELD_RE = re.compile(r"[`*_]*\bverify[`*_]*\s*:\s*(.+)", re.IGNORECASE)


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


def _eval_evidence_status(
    project_root: Path,
    ev: dict[str, Any],
    *,
    require_rc_zero: bool = False,
    log_bad: bool = False,
) -> tuple[str, dict[str, Any]]:
    from harness_evidence import evaluate_evidence_state  # noqa: E402

    verdict = str(ev.get("verdict") or "").upper()
    rc = ev.get("exit_code")
    state = evaluate_evidence_state(project_root, ev)
    if verdict == "BLOCKED":
        return "BLOCKED", state
    if verdict != "PASS" or (require_rc_zero and rc is not None and int(rc) != 0) or log_bad:
        return "FAIL", state
    if state["status"] == "stale":
        return "STALE", state
    if state["status"] == "unverifiable":
        return "UNVERIFIABLE", state
    return "PASS", state


def _eval_g1_to_g4(
    project_root: Path,
    spec_dir: Path | None,
    slug: str,
    gates_map: dict[str, str],
) -> list[dict[str, str]]:
    from harness_evidence import latest_gate_evidence  # noqa: E402

    def _f(name: str) -> Path | None:
        return (spec_dir / name) if spec_dir and (spec_dir / name).is_file() else None

    spec_f, plan_f, tasks_f, cred_f = (_f(n) for n in ("spec.md", "plan.md", "tasks.md", "credentials.md"))
    g1_txt = spec_f.read_text(encoding="utf-8", errors="replace") if spec_f else ""
    g1_nc = g1_txt.count("[NEEDS CLARIFICATION]")
    g1_ok = bool(spec_f) and g1_nc == 0

    ev_g2 = latest_gate_evidence(project_root, "G2", slug)
    if ev_g2 is not None:
        g2_status, ev2_state = _eval_evidence_status(project_root, ev_g2)
        fp2 = str(ev_g2.get("worktree_fingerprint") or "")[:10] or "none"
        sha2 = str(ev_g2.get("commit_sha") or "")[:12] or "none"
        g2_ev_txt = f"ev={ev_g2.get('evidence_id')}, verdict={str(ev_g2.get('verdict') or '').upper()}, state={ev2_state['status']}, sha={sha2}, fp={fp2}, reviewer={ev_g2.get('reviewer') or ev_g2.get('source')}"
    else:
        g2_status = "PASS" if str(gates_map.get("G2", "pending")).lower() == "passed" else "FAIL"
        g2_ev_txt = f"G2={gates_map.get('G2', 'pending')}, structured_ev=none"

    tasks_txt = tasks_f.read_text(encoding="utf-8", errors="replace") if tasks_f else ""
    task_lines = [ln for ln in tasks_txt.splitlines() if re.match(r"^- \[[ xX!]\]", ln)]
    verify_cnt = len(VERIFY_FIELD_RE.findall(tasks_txt))
    g3_ok = bool(plan_f) and bool(tasks_f) and (not task_lines or verify_cnt >= len(task_lines))

    cred_txt = cred_f.read_text(encoding="utf-8", errors="replace") if cred_f else ""
    leaked = has_leaked_secret(cred_txt, strict_only=True)
    g4_ok = bool(cred_f) and not leaked
    return [
        {"gate": "G1", "status": "PASS" if g1_ok else "FAIL", "evidence": f"spec={'ok' if spec_f else 'missing'}, clarifications={g1_nc}"},
        {"gate": "G2", "status": g2_status, "evidence": g2_ev_txt},
        {"gate": "G3", "status": "PASS" if g3_ok else "FAIL", "evidence": f"plan={'ok' if plan_f else 'missing'}, tasks={len(task_lines)}, verify={verify_cnt}"},
        {"gate": "G4", "status": "PASS" if g4_ok else "FAIL", "evidence": f"credentials={'ok' if cred_f else 'missing'}, secrets_leaked={leaked}"},
    ]


def _eval_g5_gate(
    project_root: Path,
    slug: str,
    gates_map: dict[str, str],
    ev_g5: dict[str, Any] | None,
    unverified: bool,
    log_bad: bool,
    has_log: bool,
) -> dict[str, str]:
    if unverified:
        return {"gate": "G5", "status": "UNVERIFIED", "evidence": f"unverified=True, G5={gates_map.get('G5', 'pending')}"}
    if ev_g5 is not None:
        g5_status, ev5_state = _eval_evidence_status(project_root, ev_g5, require_rc_zero=True, log_bad=log_bad)
        fp5 = str(ev_g5.get("worktree_fingerprint") or "")[:10] or "none"
        sha5 = str(ev_g5.get("commit_sha") or "")[:12] or "none"
        return {"gate": "G5", "status": g5_status, "evidence": f"ev={ev_g5.get('evidence_id')}, rc={ev_g5.get('exit_code')}, state={ev5_state['status']}, sha={sha5}, fp={fp5}, unverified=False"}
    g5_ok = (not log_bad) and (str(gates_map.get("G5", "")).lower() == "passed" or has_log)
    return {"gate": "G5", "status": "PASS" if g5_ok else "FAIL", "evidence": f"unverified=False, G5={gates_map.get('G5', 'pending')}, test_log={'ok' if has_log else 'none'}"}


def _eval_g6_gate(
    project_root: Path,
    slug: str,
    gates_map: dict[str, str],
    ev_g5: dict[str, Any] | None,
    g5_status: str,
    unverified: bool,
    log_bad: bool,
) -> dict[str, str]:
    from harness_evidence import latest_gate_evidence  # noqa: E402

    if unverified:
        return {"gate": "G6", "status": "UNVERIFIED", "evidence": f"G6={gates_map.get('G6', 'pending')}, unverified=True"}
    if ev_g5 is not None and g5_status in ("FAIL", "STALE", "BLOCKED", "UNVERIFIABLE"):
        return {"gate": "G6", "status": "BLOCKED", "evidence": f"blocked_by_G5={g5_status}"}
    ev_g6 = latest_gate_evidence(project_root, "G6", slug)
    if ev_g6 is not None:
        g6_status, ev6_state = _eval_evidence_status(project_root, ev_g6, require_rc_zero=True, log_bad=log_bad)
        fp6 = str(ev_g6.get("worktree_fingerprint") or "")[:10] or "none"
        sha6 = str(ev_g6.get("commit_sha") or "")[:12] or "none"
        return {"gate": "G6", "status": g6_status, "evidence": f"ev={ev_g6.get('evidence_id')}, verdict={str(ev_g6.get('verdict') or '').upper()}, state={ev6_state['status']}, sha={sha6}, fp={fp6}"}
    g6_ok = (not log_bad) and (str(gates_map.get("G6", "")).lower() == "passed")
    return {"gate": "G6", "status": "PASS" if g6_ok else "FAIL", "evidence": f"G6={gates_map.get('G6', 'pending')}, unverified=False"}


def _eval_g7_gate(project_root: Path, spec_dir: Path | None) -> dict[str, str]:
    run_f = (spec_dir / "runbook.md") if spec_dir and (spec_dir / "runbook.md").is_file() else None
    lessons_f = project_root / "harness" / "feedback" / "LESSONS.md"
    has_lesson = lessons_f.is_file() and "- LESSON:" in lessons_f.read_text(encoding="utf-8", errors="replace")
    has_doc = bool(run_f) or (project_root / "README.md").is_file()
    doc_lbl = "runbook" if run_f else ("README" if has_doc else "missing")
    return {"gate": "G7", "status": "PASS" if (has_lesson and has_doc) else "FAIL", "evidence": f"lessons={has_lesson}, doc={doc_lbl}"}


def evaluate_gates(project_root: Path, gate_filter: str = "all") -> dict[str, Any]:
    from harness_evidence import latest_gate_evidence  # noqa: E402

    info, spec_dir = _read_progress_and_tasks(project_root)
    slug = str(info.get("slug") or info.get("project") or "none")
    gates_map = info.get("gates") or {}
    state_dir = project_root / "harness" / "state"
    test_log = state_dir / "last-test-output.log"
    test_log_txt = test_log.read_text(encoding="utf-8", errors="replace") if test_log.is_file() else ""
    unverified = (state_dir / ".unverified").is_file()
    log_bad = bool(test_log_txt) and ("failed" in test_log_txt.lower() and "0 failed" not in test_log_txt.lower())
    ev_g5 = latest_gate_evidence(project_root, "G5", slug)

    results = _eval_g1_to_g4(project_root, spec_dir, slug, gates_map)
    g5_row = _eval_g5_gate(project_root, slug, gates_map, ev_g5, unverified, log_bad, bool(test_log_txt))
    results.append(g5_row)
    results.append(_eval_g6_gate(project_root, slug, gates_map, ev_g5, g5_row["status"], unverified, log_bad))
    results.append(_eval_g7_gate(project_root, spec_dir))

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
    out_f.write_text(content, encoding="utf-8", newline="\n")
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
        (hdir / ".install-mode").write_text("plugin-dedup\n", encoding="utf-8", newline="\n")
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
    custom_prof = load_custom_profile(dst)
    if custom_prof is not None:
        profile = "custom"

    if inst_mode != "plugin-dedup":
        if (src / ".agents" / "skills").is_dir():
            for sd in sorted((src / ".agents" / "skills").iterdir()):
                if not sd.is_dir():
                    continue
                if custom_prof is not None and custom_prof.get("skills") and sd.name not in custom_prof["skills"]:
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
                if custom_prof is not None and custom_prof.get("agents") and af.stem not in custom_prof["agents"]:
                    continue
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

    gitignore_updated = False
    needed_gi = (
        "harness/state/.preinv-*.json",
        "harness/state/.session-state-seed.json",
        "harness/state/active-mode.json",
        "harness/state/workspace.json",
        "harness/state/checkpoints.jsonl",
        "harness/state/orchestration.jsonl",
        "harness/state/agent-memory/",
        "harness/state/orchestration-artifacts/",
        ".harness-universal.local.json",
    )
    gi_path = dst / ".gitignore"
    existing_gi = gi_path.read_text(encoding="utf-8", errors="replace").splitlines() if gi_path.is_file() else []
    missing_gi = [ln for ln in needed_gi if ln not in existing_gi]
    if missing_gi and apply:
        merged = list(existing_gi)
        if merged and merged[-1] != "":
            merged.append("")
        if "# IT Engine Lab runtime state" not in merged:
            merged.append("# IT Engine Lab runtime state")
        merged.extend(missing_gi)
        gi_path.write_text("\n".join(merged) + "\n", encoding="utf-8", newline="\n")
        gitignore_updated = True

    return {
        "target": str(dst),
        "profile": profile,
        "install_mode": inst_mode,
        "dry_run": not apply,
        "updated": updated,
        "preserved": preserved,
        "gitignore_updated": gitignore_updated,
        "gitignore_missing": missing_gi if not apply else [],
        "ok": True,
    }


VALID_WORK_MODES: tuple[str, ...] = ("auto", "dev", "review", "research")
WORK_MODE_DIRECTIVES: dict[str, str] = {
    "dev": "Prioriza implementacion directa, pruebas tras cada cambio y commits atomicos.",
    "review": "Modo auditoria: lee a fondo, ordena hallazgos CRITICAL->LOW con path:line, sin editar salvo peticion.",
    "research": "Modo investigacion: explora y cita evidencia antes de escribir codigo; aclara dudas primero.",
}


def get_work_mode(project_root: Path) -> str:
    """Return active work mode (`auto|dev|review|research`) from harness/state/active-mode.json."""
    cfg = project_root.resolve() / "harness" / "state" / "active-mode.json"
    if cfg.is_file():
        try:
            data = json.loads(cfg.read_text(encoding="utf-8", errors="replace"))
            mode = str(data.get("mode") or "auto").strip().lower()
            if mode in VALID_WORK_MODES:
                return mode
        except Exception:
            pass
    return "auto"


def set_work_mode(project_root: Path, mode: str) -> dict[str, Any]:
    """Persist active work mode into harness/state/active-mode.json."""
    clean = str(mode or "").strip().lower()
    if clean not in VALID_WORK_MODES:
        return {"ok": False, "error": f"Invalid mode '{clean}'. Expected auto|dev|review|research."}
    st_dir = project_root.resolve() / "harness" / "state"
    st_dir.mkdir(parents=True, exist_ok=True)
    cfg = st_dir / "active-mode.json"
    tmp = st_dir / f".{cfg.name}.tmp.{os.getpid()}.{time.time_ns()}"
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    payload = {"mode": clean, "updated": now_iso}
    try:
        tmp.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n")
        os.replace(tmp, cfg)
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass
    return {"ok": True, "mode": clean, "directive": WORK_MODE_DIRECTIVES.get(clean, ""), "path": str(cfg)}


def _git_out(project_root: Path, args: list[str]) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            ["git", "-C", str(project_root), *args],
            capture_output=True,
            text=True,
            timeout=5,
        )
        return proc.returncode, proc.stdout.strip()
    except Exception:
        return 1, ""


def _last_test_status(project_root: Path) -> str:
    tlog = project_root / "harness" / "state" / "last-test-output.log"
    if not tlog.is_file():
        return "none"
    lines = [ln.strip() for ln in tlog.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
    return lines[-1][:120] if lines else "empty"


def create_checkpoint(project_root: Path, harness_root: Path, name: str) -> dict[str, Any]:
    """Record a verifiable workflow checkpoint (git SHA, dirty files, G1-G7 count, last test tail)."""
    clean = re.sub(r"[^a-zA-Z0-9._-]+", "-", (name or "").strip()).strip("-")
    if not clean:
        return {"ok": False, "error": "Checkpoint name is required."}
    root = project_root.resolve()
    rc_sha, sha = _git_out(root, ["rev-parse", "--short", "HEAD"])
    sha_val = sha if rc_sha == 0 and sha else "nogit"
    rc_st, st_out = _git_out(root, ["status", "--porcelain"])
    dirty_cnt = len([ln for ln in st_out.splitlines() if ln.strip()]) if rc_st == 0 and st_out else 0
    gates_rep = evaluate_gates(root)
    passed_n = int(gates_rep.get("passed") or 0)
    total_n = len(gates_rep.get("gates") or []) or 7
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rec = {
        "name": clean,
        "ts": now_iso,
        "sha": sha_val,
        "dirty_files": dirty_cnt,
        "gates_passed": passed_n,
        "gates_total": total_n,
        "test_tail": _last_test_status(root),
    }
    cp_file = root / "harness" / "state" / "checkpoints.jsonl"
    cp_file.parent.mkdir(parents=True, exist_ok=True)
    with cp_file.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=True) + "\n")
    return {"ok": True, "checkpoint": rec, "path": str(cp_file)}


def list_checkpoints(project_root: Path) -> list[dict[str, Any]]:
    """Return recorded checkpoints from harness/state/checkpoints.jsonl."""
    cp_file = project_root.resolve() / "harness" / "state" / "checkpoints.jsonl"
    if not cp_file.is_file():
        return []
    out: list[dict[str, Any]] = []
    for ln in cp_file.read_text(encoding="utf-8", errors="replace").splitlines():
        if not ln.strip():
            continue
        try:
            obj = json.loads(ln)
            if isinstance(obj, dict):
                out.append(obj)
        except Exception:
            continue
    return out


def verify_checkpoint(project_root: Path, harness_root: Path, name: str) -> dict[str, Any]:
    """Compare current workspace state (git diff, dirty files, gates, tests) against named checkpoint."""
    root = project_root.resolve()
    items = [cp for cp in list_checkpoints(root) if cp.get("name") == name]
    if not items:
        return {"ok": False, "error": f"Checkpoint not found: {name}"}
    cp = items[-1]
    rc_cur, cur_sha = _git_out(root, ["rev-parse", "--short", "HEAD"])
    cur_sha_val = cur_sha if rc_cur == 0 and cur_sha else "nogit"
    files_changed: list[str] = []
    if cp.get("sha") not in ("", "nogit") and cur_sha_val not in ("", "nogit") and cp["sha"] != cur_sha_val:
        rc_d, d_out = _git_out(root, ["diff", "--name-status", f"{cp['sha']}..HEAD"])
        if rc_d == 0 and d_out:
            files_changed = [ln.strip() for ln in d_out.splitlines() if ln.strip()][:50]
    rc_st, st_out = _git_out(root, ["status", "--porcelain"])
    dirty_list = [ln.strip() for ln in st_out.splitlines() if ln.strip()] if rc_st == 0 and st_out else []
    gates_rep = evaluate_gates(root)
    cur_passed = int(gates_rep.get("passed") or 0)
    return {
        "ok": True,
        "checkpoint": cp,
        "current_sha": cur_sha_val,
        "files_changed": files_changed,
        "dirty_files": dirty_list[:50],
        "dirty_count": len(dirty_list),
        "gates_now": cur_passed,
        "gates_delta": cur_passed - int(cp.get("gates_passed") or 0),
        "test_tail_now": _last_test_status(root),
    }

#!/usr/bin/env python3
"""IT Engine Lab — Universal Cross-IDE / Multi-CLI Utility CLI (v8.3.0).

Works standalone in any terminal, VS Code Tasks, Cursor, Gemini CLI, Antigravity CLI (agy),
Claude Code, Codex, or CI pipelines using pure Python 3 stdlib.

Subcommands:
  wizard                          Interactive beginner-friendly Spanish menu
  models                          Show Gemini 4 hierarchy (Hydrogen/Helium/Neon/Carbon) & multi-runtime table
  route [description]             Resolve deterministic model tier & runtime alias from routing.yaml
  guard "<command>"               Evaluate a shell command against 124 policy rules & secrets hygiene
  analyze [repo] [--write]        Project Intel v2: languages, frameworks, hotspots, local imports & risks
  impact <file> [--json]          Change Impact Analyzer: confirmed/inferred/unknown dependents & candidate tests
  eval run|compare                Evaluation Lab L1-L3 (Scenarios A-E) & regression compare
  data profile|quality|schema|... Streaming Data Engineering Lab (MAX_EXACT_DISTINCT=10_000, SHA-256 dups)
  evidence list|record            Evidence Engine v2.1 (full HEAD SHA + SHA-256 worktree fingerprint)
  docs audit                      Cross-check README, CHANGELOG, docs & live inventory consistency
  status                          Show current workspace project phase, gates, metrics & unverified state
  health [--json]                 Verify live hook heartbeat, pointer sync, and Gemini 4 model/effort switches
  start <slug> [--template T]     Zero-token SDD bootstrap (default|saas|gtm-launch|enterprise-app|api|web|data|iac -> harness/specs/projects/<slug>/)
  reset [--idle]                  Reset /protocol gates to pending or return to idle state
  cost-report                     FinOps report: Gemini 4 tier mix & test-log context savings
  install-git-hooks               Install pure-Python pre-commit secret scanner in .git/hooks
  office [--serve] [--open]       Render or live-serve the 3D Isometric Virtual Office
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import webbrowser
from datetime import date
from pathlib import Path
from typing import Any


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

import harness_ui as ui  # noqa: E402
from harness_audit import format_audit_markdown, run_harness_audit  # noqa: E402
from harness_gates import (  # noqa: E402
    compute_session_budget,
    create_checkpoint,
    dedup_workspace,
    evaluate_gates,
    generate_codebase_map,
    get_work_mode,
    list_checkpoints,
    set_work_mode,
    sync_tasks_to_issues,
    upgrade_target_repo,
    verify_checkpoint,
)
from harness_hookify import (  # noqa: E402
    get_hook_profile,
    load_hookify_rules,
    scaffold_hookify_rule,
    set_hook_profile,
)
from harness_instincts import (  # noqa: E402
    add_instinct,
    evolve_instincts,
    export_instincts,
    import_instincts,
    list_instincts,
    promote_instinct,
    reinforce_instinct,
)
from harness_eco import (  # noqa: E402
    audit_token_footprint,
    build_session_replay,
    generate_handoff_snapshot,
)
from harness_meta import (  # noqa: E402
    HARNESS_VERSION,
    check_sync_drift,
    fix_sync_drift,
)
from harness_scaffold import (  # noqa: E402
    create_agent_scaffold,
    create_skill_scaffold,
    generate_project_report,
)
from office_data import STAFF_DEFS, collect_office_state  # noqa: E402
try:
    from office_http_server import serve_office_http  # noqa: E402
except ImportError:
    from .office_http_server import serve_office_http  # noqa: E402
from render_office_snapshot import find_roots, render_office_html  # noqa: E402
from routing_engine import (  # noqa: E402
    CRITICAL_TOUCHES,
    TIER_BY_KEY,
    TIER_TABLE,
    classify_work,
    plugin_data_read_dirs,
    register_active_workspace,
    set_pinned_office_workspace,
)


def resolve_routing_path(project_root: Path, harness_root: Path) -> Path:
    candidates = [
        project_root / "harness" / "models" / "routing.yaml",
        harness_root / "harness" / "models" / "routing.yaml",
    ]
    for p in candidates:
        if p.is_file():
            return p
    return candidates[0]


def cmd_models(args: argparse.Namespace) -> int:
    project_root, _ = find_roots(getattr(args, "workspace", None))
    if getattr(args, "detect", False) or getattr(args, "sync_detected", False):
        from runtime_detector import detect_local_runtimes, sync_detected_models  # noqa: E402

        if getattr(args, "sync_detected", False):
            rep = sync_detected_models(project_root, apply=bool(getattr(args, "apply", False)))
            if getattr(args, "json", False):
                print(json.dumps(rep, indent=2, ensure_ascii=False))
                return 0
            print(ui.header("IT Engine Lab — Sync de Modelos Detectados", rep.get("path", ""), "APPLY" if rep.get("applied") else "DRY-RUN", "ok" if rep.get("applied") else "warn"))
            for ch in rep.get("changes") or ["Sin cambios: no se detectaron overrides nuevos en CLIs locales."]:
                print(f"  - {ch}")
            return 0
        det = detect_local_runtimes()
        if getattr(args, "json", False):
            print(json.dumps(det, indent=2, ensure_ascii=False))
            return 0
        live = det.get("antigravity_live") or {}
        print(ui.header(f"IT Engine Lab v{HARNESS_VERSION} — Runtimes y Modelo Real", "Detección read-only sin leer secretos", "DETECT", "info"))
        rt_rows = [
            [
                r["label"],
                ui.badge("OK", "ok") if r["installed"] else ui.badge("NO", "warn"),
                r.get("display_model") or r.get("configured_model") or "-",
                r.get("source") or "-",
                r.get("path") or "-",
            ]
            for r in det.get("runtimes", [])
        ]
        print(ui.table(["Runtime", "Instalado", "Modelo", "Fuente", "Binario"], rt_rows))
        if live.get("available"):
            print("\n" + ui.kv_box(
                "Antigravity En Vivo (transcript.jsonl)",
                [
                    ("MODELO ACTIVO", f"{live.get('active_model_display')} ({live.get('active_effort_es')}) [{live.get('active_model_raw')}]"),
                    ("CACHE HIT", f"{live.get('cache_hit_pct', 0.0)}%"),
                    ("TOKENS (TAIL)", f"in={live.get('input_tokens', 0):,} · cache={live.get('cache_read_tokens', 0):,} · out={live.get('output_tokens', 0):,}"),
                    ("CONTEXTO ACTUAL", f"~{live.get('latest_context_tokens', 0):,} tok"),
                    ("FAMILIAS AGY", ", ".join(det.get("agy_model_families") or []) or "-"),
                ],
                accent="ok",
            ))
        print(ui.dim(det.get("notes", "")))
        return 0

    from routing_engine import get_effective_tier_table  # noqa: E402

    eff_table = get_effective_tier_table(project_root)
    if getattr(args, "json", False):
        print(json.dumps({"tiers": eff_table, "staff_count": len(STAFF_DEFS)}, indent=2, ensure_ascii=False))
        return 0
    print(ui.header(f"IT Engine Lab v{HARNESS_VERSION} — Niveles y Esfuerzos Gemini 4", "Escala adaptativa Bajo -> Muy Alto · 56 Especialistas", "GEMINI 4", "info"))
    t_rows = [
        [ui.bold(r["tier"] + ("*" if r.get("overridden") else "")), r["gemini4"], f"{r['effort']} ({r['effort_es']})", r["agy_slot"], r["gemini_cli"], r["claude_cli"], r["codex_cli"], r["workload"]]
        for r in eff_table
    ]
    print(ui.table(["Tier", "Modelo UI", "Esfuerzo", "Slot API", "Gemini CLI", "Claude", "Codex", "Uso principal"], t_rows))
    s_rows = [[s["id"], s["name"], s["kind"], s["tier"], s.get("effort", "Medio"), s["model"], s["room"]] for s in STAFF_DEFS]
    print("\n" + ui.table(["ID", "Nombre", "Tipo", "Tier", "Esfuerzo", "Modelo", "Sala"], s_rows, title=f"Especialistas en Oficina Virtual ({len(STAFF_DEFS)})"))
    print(ui.dim("Nota: `antigravity_slot` (`flash_lite`/`flash`/`pro`) es el enum interno API; `*` indica override en `.harness-models.json`."))
    return 0


def cmd_eco(args: argparse.Namespace) -> int:
    from harness_eco import (  # noqa: E402
        benchmark_session_savings,
        capture_eco_snapshot,
        compare_eco_baselines,
        optimize_token_footprint,
        prune_skills_reversible,
        restore_pruned_skills,
    )

    project_root, harness_root = find_roots(args.workspace)
    dry_run = not bool(args.apply)

    if getattr(args, "save_baseline", None):
        snap = capture_eco_snapshot(project_root, harness_root)
        dest = Path(args.save_baseline).resolve()
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(snap, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        if args.json:
            print(json.dumps({"ok": True, "path": str(dest), "snapshot": snap}, indent=2, ensure_ascii=False))
        else:
            print(f"Eco snapshot saved -> {dest}")
        return 0

    if getattr(args, "compare", None):
        curr = capture_eco_snapshot(project_root, harness_root)
        rep = compare_eco_baselines(Path(args.compare).resolve(), curr)
        if args.json:
            print(json.dumps(rep, indent=2, ensure_ascii=False))
            return 0 if rep.get("ok") else 1
        if not rep.get("ok"):
            print(f"ERROR: {rep.get('error')}", file=sys.stderr)
            return 1
        rows = [
            [k, str(v["before"]), str(v["after"]), f"{v['delta']:+d}", f"{v['delta_pct']:+.1f}%"]
            for k, v in (rep.get("categories") or {}).items()
        ]
        print(ui.header(f"IT Engine Lab v{HARNESS_VERSION} — Eco Compare", f"vs v{rep.get('baseline_version')} ({rep.get('baseline_commit')})", "~4 B/tok est", "info"))
        print(ui.table(["Categoria", "Antes", "Despues", "Delta", "%"], rows))
        ch = rep.get("observed_cache_hit_pct") or {}
        print(ui.dim(f"Cache observado: {ch.get('before')}% -> {ch.get('after')}%"))
        return 0

    if getattr(args, "prune", False):
        rep = prune_skills_reversible(project_root, dry_run=dry_run, force_source_repo=bool(getattr(args, "force_source", False)))
        if args.json:
            print(json.dumps(rep, indent=2, ensure_ascii=False))
            return 0 if rep.get("ok") else 1
        if not rep.get("ok"):
            print(f"ERROR: {rep.get('error')}", file=sys.stderr)
            return 1
        mode = "APPLY" if not dry_run else "DRY-RUN"
        print(ui.kv_box(
            f"Skill Pruning Reversible [{mode}]",
            [
                ("SKILLS", f"{rep['before_skills']} -> {rep['after_skills']} (archivadas: {len(rep['archived_skills'])})"),
                ("AGENTS", f"{rep['before_agents']} -> {rep['after_agents']} (archivados: {len(rep['archived_agents'])})"),
                ("AHORRO EST.", f"~{rep['est_saved_tokens_incl_paths']} tok/turno ({rep['est_saved_bytes_incl_paths']} B incl. rutas)"),
                ("REVERTIR", "it-engine eco --restore --apply"),
            ],
            accent="ok" if not dry_run else "info",
        ))
        return 0

    if getattr(args, "restore", False):
        rep = restore_pruned_skills(project_root, dry_run=dry_run)
        if args.json:
            print(json.dumps(rep, indent=2, ensure_ascii=False))
            return 0
        mode = "APPLY" if not dry_run else "DRY-RUN"
        print(f"Skill Restore [{mode}]: skills={len(rep['restored_skills'])}, agents={len(rep['restored_agents'])}")
        return 0

    if getattr(args, "bench", False):
        b = benchmark_session_savings(project_root, harness_root)
        if args.json:
            print(json.dumps(b, indent=2, ensure_ascii=False))
            return 0
        print(ui.header(f"IT Engine Lab v{HARNESS_VERSION} — Eco Benchmark", str(project_root), f"CACHE {b['cache_hit_pct']}%", "ok"))
        print(ui.kv_box(
            "Ahorro Real Medido",
            [
                ("ESTATICO / TURNO", f"~{b['static_tokens_per_turn']} tok (ws ~{b['workspace_tokens_per_turn']} · ahorro disp. ~{b['potential_static_savings_tokens']} tok)"),
                ("COMPACTACION LOGS", f"ahorro {b['log_saved_bytes']:,} B (~{b['log_est_saved_tokens']:,} tok) de {b['log_raw_bytes']:,} B"),
                ("FINOPS USD", f"${b['routing_saved_usd']:.4f} ahorrados ({b['routing_saved_pct']}%)"),
                ("MODELO LIVE", f"{b['live_model']} · cache {b['cache_hit_pct']}% (in={b['input_tokens']:,} / cache={b['cache_read_tokens']:,} / out={b['output_tokens']:,})"),
            ],
            accent="ok",
        ))
        return 0
    rep = optimize_token_footprint(
        project_root,
        harness_root,
        pause_duplicate=bool(args.pause_duplicate),
        write_auto_profile=bool(args.profile_auto),
        dry_run=dry_run,
    )
    if args.json:
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 0
    aud = rep["audit"]
    ap = rep["auto_profile"]
    print(ui.header(f"IT Engine Lab v{HARNESS_VERSION} — Ultra-Eco v2", str(project_root), "APPLY" if not dry_run else "DRY-RUN", "ok" if not dry_run else "info"))
    print(ui.kv_box(
        "Resumen de Tokens / Turno",
        [
            ("WORKSPACE", f"~{aud['workspace_tokens_per_turn']} tok/turno ({aud.get('workspace_agents_count', 0)} agents: ~{aud.get('workspace_agents_tokens_per_turn', 0)} tok)"),
            ("PLUGINS ACTIVOS", f"~{aud['plugins_tokens_per_turn']} tok/turno"),
            ("TOTAL ESTIMADO", f"~{aud['total_tokens_per_turn']} tok/turno (ahorro posible ~{aud['potential_savings_tokens_per_turn']} tok)"),
            ("PERFIL AUTO", f"stacks={', '.join(ap['stacks'])} -> {len(ap['skills'])} skills / {len(ap['agents'])} agents (~{ap['est_total_static_tokens']} tok)"),
        ],
        accent="ok",
    ))
    for act in rep.get("actions") or []:
        print(f"  - {act}")
    if getattr(args, "plan", False) or getattr(args, "detect", False):
        plan_rows = rep.get("plan") or []
        if plan_rows:
            print("\n" + ui.table(["Acción", "Ahorro est.", "Comando"], [[p["action"], f"-{p['est_save_tokens']} tok", p["cmd"]] for p in plan_rows], title="Plan de Ahorro (copy-ready)"))
    if rep.get("applied"):
        print(ui.dim("Aplicado: " + ", ".join(rep["applied"])))
    return 0


def cmd_ship(args: argparse.Namespace) -> int:
    """1-command onboarding: install harness (--profile auto), auto-dedup, optional BRAND-CONTEXT, git hook & Office register."""
    import shutil as _shutil
    from harness_meta import GLOBAL_PLUGIN_DIR, read_plugin_meta  # noqa: E402
    from routing_engine import register_active_workspace  # noqa: E402

    src_ws, harness_root = find_roots(args.workspace)
    target = Path(args.target).resolve()
    target.mkdir(parents=True, exist_ok=True)
    installer = SCRIPT_DIR / "install_antigravity.py"
    if not installer.is_file():
        installer = harness_root / "scripts" / "install_antigravity.py"
    g_meta = read_plugin_meta(GLOBAL_PLUGIN_DIR)
    global_enabled = bool(g_meta.get("exists") and not g_meta.get("disabled"))
    force_emb = bool(getattr(args, "force_embedded", False))
    req_dedup = bool(getattr(args, "no_duplicate", False))
    dedup_applied = bool(not force_emb and (req_dedup or (global_enabled and args.profile != "nano")))
    install_cmd = [sys.executable, str(installer), "--into", str(target), "--profile", args.profile]
    if dedup_applied:
        install_cmd.append("--no-duplicate")
    p_in = subprocess.run(
        install_cmd,
        capture_output=True,
        text=True,
        timeout=60,
    )
    copied_brand = False
    if args.company:
        src_brand = src_ws / "harness" / "company" / "BRAND-CONTEXT.md"
        dst_brand = target / "harness" / "company" / "BRAND-CONTEXT.md"
        if src_brand.is_file():
            dst_brand.parent.mkdir(parents=True, exist_ok=True)
            _shutil.copy2(src_brand, dst_brand)
            copied_brand = True

    hooks_ok = False
    if (target / ".git").exists():
        try:
            hooks_ok = cmd_install_git_hooks(argparse.Namespace(workspace=str(target))) == 0
        except Exception:
            hooks_ok = False

    registered = False
    try:
        register_active_workspace(target, set_active=True)
        registered = True
    except Exception:
        registered = False

    est_saved = 2044 if dedup_applied else 0
    rep = {
        "ok": p_in.returncode == 0,
        "target": str(target),
        "profile": args.profile,
        "dedup_applied": dedup_applied,
        "est_tokens_saved": est_saved,
        "brand_copied": copied_brand,
        "git_hooks_installed": hooks_ok,
        "office_registered": registered,
        "stderr": (p_in.stderr or "")[-300:],
    }
    if args.json:
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 0 if rep["ok"] else 1
    print(ui.kv_box(
        f"IT Engine Lab v{HARNESS_VERSION} — Ship Complete",
        [
            ("TARGET", str(target)),
            ("PROFILE", args.profile),
            ("AUTO-DEDUP", f"si (-{est_saved} tok/turno)" if dedup_applied else "no (embedded)"),
            ("BRAND-CONTEXT", "copiado" if copied_brand else "omitido/no solicitado"),
            ("PRE-COMMIT", "instalado" if hooks_ok else "omitido (sin .git)"),
            ("OFFICE LIVE", "registrado" if registered else "sin cambios"),
        ],
        accent="ok" if rep["ok"] else "err",
    ))
    return 0 if rep["ok"] else 1


def cmd_company(args: argparse.Namespace) -> int:
    from harness_company import read_company_context, write_company_context  # noqa: E402

    project_root, _ = find_roots(args.workspace)
    if args.co_cmd == "init":
        rep = write_company_context(
            project_root,
            name=args.name,
            value_prop=args.value_prop,
            tone=args.tone,
            icp=args.icp,
            pricing=args.pricing,
            jurisdiction=args.jurisdiction,
            stack=args.stack,
        )
        if args.json:
            print(json.dumps(rep, indent=2, ensure_ascii=False))
            return 0 if rep.get("ok") else 1
        if not rep.get("ok"):
            print(f"ERROR: {rep.get('error')}", file=sys.stderr)
            return 1
        print(ui.header(f"IT Engine Lab v{HARNESS_VERSION} — Empresa Configurada", rep["path"], "COMPANY OK", "ok"))
        return 0
    info = read_company_context(project_root)
    if args.json:
        print(json.dumps(info, indent=2, ensure_ascii=False))
        return 0
    print(ui.kv_box(
        "Contexto Empresarial (BRAND-CONTEXT.md)",
        [
            ("CONFIGURADA", "SI" if info["configured"] else "NO (usa: it-engine company init --name ...)"),
            ("EMPRESA", info["name"] or "-"),
            ("PROPUESTA", info["value_prop"] or "-"),
            ("ICP", info["icp"] or "-"),
            ("PRICING", info["pricing"] or "-"),
            ("STACK", info["stack"] or "-"),
            ("LEGAL", info["jurisdiction"] or "-"),
        ],
        accent="ok" if info["configured"] else "warn",
    ))
    return 0


def cmd_squad(args: argparse.Namespace) -> int:
    from harness_company import export_deliverable_html, list_squads, run_squad  # noqa: E402

    project_root, _ = find_roots(args.workspace)
    if args.sq_cmd == "list":
        rows = list_squads()
        if args.json:
            print(json.dumps({"squads": rows}, indent=2, ensure_ascii=False))
            return 0
        print(ui.table(
            ["ID", "Squad", "Roles", "Cadena"],
            [[r["id"], r["title"], str(r["role_count"]), " -> ".join(r["roles"])] for r in rows],
            title=f"IT Company Squads ({len(rows)})",
        ))
        return 0
    if args.sq_cmd == "export":
        rep = export_deliverable_html(project_root, args.squad_id, out_path=getattr(args, "out", None) or None)
        if args.json:
            print(json.dumps(rep, indent=2, ensure_ascii=False))
            return 0 if rep.get("ok") else 1
        if not rep.get("ok"):
            print(f"ERROR: {rep.get('error')}", file=sys.stderr)
            return 1
        print(ui.kv_box(
            f"Export HTML/PDF Ready · {rep['title']}",
            [
                ("EMPRESA", rep["company"]),
                ("FUENTE", rep["source"]),
                ("SALIDA", f"{rep['output']} ({rep['bytes']} B)"),
                ("PDF", "Abre en navegador -> Ctrl+P -> Guardar como PDF"),
            ],
            accent="ok",
        ))
        return 0
    rep = run_squad(project_root, args.squad_id, target=args.target, apply=bool(args.apply))
    if args.json:
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 0 if rep.get("ok") else 1
    if not rep.get("ok"):
        print(f"ERROR: {rep.get('error')}", file=sys.stderr)
        return 1
    print(ui.kv_box(
        f"Squad · {rep['title']} ({rep['slug']})",
        [
            ("ROLES", " -> ".join(rep["roles"])),
            ("ENTREGABLE", rep["deliverable_rel"] + (" [ESCRITO]" if rep["written"] else " [DRY-RUN]")),
            ("PROMPT", rep["prompt"]),
        ],
        accent="ok",
    ))
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    from harness_doctor import run_deep_doctor  # noqa: E402

    project_root, harness_root = find_roots(args.workspace)
    payload = run_deep_doctor(project_root, harness_root, deep=bool(getattr(args, "deep", False)))
    checks = payload["checks"]
    all_ok = bool(payload["ok"])
    if getattr(args, "json", False):
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0 if all_ok else 1

    rows = [
        [ui.badge("PASS" if c["ok"] and not c.get("warn") else ("WARN" if c["ok"] else "FAIL"), "ok" if c["ok"] and not c.get("warn") else ("warn" if c["ok"] else "err")), c["label"], c["detail"]]
        for c in checks
    ]
    print(ui.header(f"IT Engine Lab v{HARNESS_VERSION} — Doctor" + (" (--deep)" if payload["deep"] else ""), str(project_root), "PASS" if all_ok else "FAIL", "ok" if all_ok else "err"))
    print(ui.table(["Estado", "Check", "Detalle"], rows))
    return 0 if all_ok else 1


def cmd_evidence(args: argparse.Namespace) -> int:
    from harness_evidence import evaluate_evidence_state, load_evidence, record_evidence  # noqa: E402

    project_root, _ = find_roots(args.workspace)
    if args.ev_cmd == "record":
        rep = record_evidence(
            project_root,
            gate=args.gate,
            verdict=args.verdict,
            source="cli",
            project_id=args.project or None,
            command=args.command or "",
            exit_code=args.exit_code,
            reviewer=args.reviewer or "",
            run_id=args.run_id or "",
            summary=args.summary or "",
        )
        if args.json:
            print(json.dumps(rep, indent=2, ensure_ascii=False))
        elif rep.get("ok"):
            ev = rep["evidence"]
            fp_short = str(ev.get("worktree_fingerprint") or "")[:10] or "none"
            sha_short = str(ev.get("commit_sha") or "")[:12] or "none"
            print(ui.badge("RECORDED", "ok") + f" {ev['evidence_id']} gate={ev['gate']} project={ev['project_id']} verdict={ev['verdict']} sha={sha_short} fp={fp_short}")
        else:
            print(f"ERROR: {rep.get('error')}", file=sys.stderr)
        return 0 if rep.get("ok") else 1

    rows = load_evidence(project_root, gate=args.gate or None, project_id=args.project or None, limit=args.limit)
    enriched: list[dict[str, Any]] = []
    for r in rows:
        st = evaluate_evidence_state(project_root, r)
        item = dict(r)
        item["validity"] = st["status"]
        item["validity_reason"] = st["reason"]
        enriched.append(item)
    if args.json:
        print(json.dumps({"count": len(enriched), "evidence": enriched}, indent=2, ensure_ascii=False))
        return 0
    if not enriched:
        print("No evidence records found.")
        return 0
    print(ui.table(
        ["ID", "Gate", "Proyecto", "Veredicto", "Estado", "RC", "SHA", "FP", "Fuente"],
        [
            [
                r.get("evidence_id", ""),
                r.get("gate", ""),
                r.get("project_id", ""),
                r.get("verdict", ""),
                r.get("validity", ""),
                str(r.get("exit_code", "-")),
                str(r.get("commit_sha", "-"))[:12],
                str(r.get("worktree_fingerprint") or "-")[:10],
                r.get("source", ""),
            ]
            for r in enriched
        ],
        title=f"Evidence Ledger v2.1 ({len(enriched)})",
    ))
    return 0


def cmd_inventory(args: argparse.Namespace) -> int:
    from harness_doctor import collect_real_inventory  # noqa: E402

    _, harness_root = find_roots(args.workspace)
    inv = collect_real_inventory(harness_root)
    if args.json:
        print(json.dumps(inv, indent=2, ensure_ascii=False))
        return 0
    print(ui.kv_box(
        f"IT Engine Lab v{inv['version']} — Real Inventory",
        [(k.upper(), str(v)) for k, v in inv.items()],
        accent="info",
    ))
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    from harness_runs import (  # noqa: E402
        complete_task,
        create_run,
        decide_approval,
        get_run,
        load_runs,
        next_ready_tasks,
        transition_run,
    )

    project_root, _ = find_roots(args.workspace)
    act = args.run_cmd
    if act == "create":
        rep = create_run(
            project_root,
            project_id=args.project or "",
            objective=args.objective or "",
            mode=args.mode or "hybrid",
            budget_tokens=args.budget,
        )
    elif act == "list":
        rows = list(load_runs(project_root).values())
        if args.json:
            print(json.dumps({"count": len(rows), "runs": rows}, indent=2, ensure_ascii=False))
            return 0
        if not rows:
            print("No runs recorded.")
            return 0
        print(ui.table(
            ["Run ID", "Proyecto", "Modo", "Estado", "Tareas"],
            [[r["run_id"], r["project_id"], r["mode"], r["status"], f"{sum(1 for t in r.get('tasks', []) if t.get('status')=='completed')}/{len(r.get('tasks', []))}"] for r in rows],
            title=f"Run Ledger ({len(rows)})",
        ))
        return 0
    elif act == "show":
        st = get_run(project_root, args.target_id or "")
        rep = {"ok": st is not None, "run": st} if st else {"ok": False, "error": f"Run not found: {args.target_id}"}
    elif act == "next":
        rep = next_ready_tasks(project_root, args.target_id or "")
    elif act in ("pause", "resume", "cancel"):
        rep = transition_run(project_root, args.target_id or "", act)
    elif act == "complete":
        rep = complete_task(project_root, args.target_id or "", args.task_id or "", status="completed", evidence_id=args.evidence_id or "")
    elif act == "approve":
        rep = decide_approval(project_root, args.target_id or "", decision=args.decision or "approved")
    else:
        rep = {"ok": False, "error": f"Unknown run action: {act}"}

    if args.json:
        print(json.dumps(rep, indent=2, ensure_ascii=False))
    elif rep.get("ok"):
        print(ui.badge("OK", "ok") + f" run.{act}: {json.dumps(rep, ensure_ascii=False)[:220]}")
    else:
        print(f"ERROR: {rep.get('error')}", file=sys.stderr)
    return 0 if rep.get("ok") else 1


def cmd_memory(args: argparse.Namespace) -> int:
    from harness_memory import add_memory, prune_memory, query_memory  # noqa: E402

    project_root, _ = find_roots(args.workspace)
    act = args.mem_cmd
    if act == "add":
        rep = add_memory(
            project_root,
            project_id=args.project or "",
            kind=args.kind or "decision",
            title=args.title or "",
            content=args.content or "",
            ttl_days=args.ttl_days,
        )
        print(json.dumps(rep, indent=2, ensure_ascii=False) if args.json else (ui.badge("SAVED", "ok") + f" {rep['memory']['memory_id']}" if rep.get("ok") else f"ERROR: {rep.get('error')}"))
        return 0 if rep.get("ok") else 1
    if act == "prune":
        rep = prune_memory(project_root)
        print(json.dumps(rep, indent=2, ensure_ascii=False) if args.json else f"Pruned: removed={rep['removed']} kept={rep['kept']}")
        return 0
    rows = query_memory(project_root, project_id=args.project or "", query=args.query or "", kind=args.kind or "", limit=args.limit)
    if args.json:
        print(json.dumps({"count": len(rows), "memories": rows}, indent=2, ensure_ascii=False))
        return 0
    if not rows:
        print("No matching memories.")
        return 0
    print(ui.table(
        ["ID", "Tipo", "Titulo", "Expira"],
        [[r["memory_id"], r["kind"], r["title"][:48], r["expires_at"][:10]] for r in rows],
        title=f"Project Memory ({args.project})",
    ))
    return 0


def cmd_analyze(args: argparse.Namespace) -> int:
    from harness_intel import analyze_repository  # noqa: E402

    target = Path(args.repo).resolve() if getattr(args, "repo", None) else find_roots(args.workspace)[0]
    out_p = Path(args.out).resolve() if getattr(args, "out", None) else None
    rep = analyze_repository(target, write_report=bool(getattr(args, "write", False)), out_path=out_p)
    if args.json:
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 0 if rep.get("ok") else 1
    if not rep.get("ok"):
        print(f"ERROR: {rep.get('error')}", file=sys.stderr)
        return 1
    s = rep["summary"]
    langs = ", ".join(f"{r['language']} ({r['lines']:,}L)" for r in (rep.get("languages") or [])[:4]) or "-"
    fws = ", ".join(fw["name"] for fw in (rep.get("frameworks") or [])) or "ninguno detectado"
    print(ui.header(f"IT Engine Lab v{HARNESS_VERSION} — Project Intelligence v2", rep["repo"], "0 TOKENS", "ok"))
    print(ui.kv_box(
        rep["repo_name"],
        [
            ("RESUMEN", f"{s['total_files']} archivos · {s['total_loc']:,} LOC · {s['test_files']} tests · CI={'si' if s['has_ci'] else 'no'}"),
            ("LENGUAJES", langs),
            ("FRAMEWORKS", fws),
            ("HOTSPOTS >600L", str(s["hotspots_count"])),
            ("RIESGOS", "; ".join(rep.get("risks") or []) or "ninguno"),
            ("REPORTE", rep.get("report_path") or "(solo stdout; usa --write)"),
        ],
        accent="ok" if not rep.get("risks") else "warn",
    ))
    return 0


def cmd_impact(args: argparse.Namespace) -> int:
    from harness_intel import analyze_impact, build_context_pack  # noqa: E402

    project_root, _ = find_roots(args.workspace)
    if getattr(args, "context_pack", False):
        pack = build_context_pack(project_root, args.target, max_lines=int(getattr(args, "max_lines", 250)))
        if args.json:
            print(json.dumps(pack, indent=2, ensure_ascii=False))
            return 0 if pack.get("ok") else 1
        if not pack.get("ok"):
            print(f"ERROR: {pack.get('error')}", file=sys.stderr)
            return 1
        print(ui.header(f"IT Engine Lab v{HARNESS_VERSION} — Impact Context Pack", pack["target"], f"-{pack['saved_pct']}% est", "ok"))
        print(ui.dim(f"Lines: {pack['lines_used']}/{pack['max_lines']} · Pack ~{pack['estimated_pack_tokens']} tok vs naive ~{pack['naive_full_tokens']} tok (is_exhaustive=False)"))
        for ent in pack["entries"]:
            print(f"\n[{ent['role']}] {ent['path']} ({ent['lines_included']}/{ent['total_lines']}L)")
            for ln in ent["excerpt"][:20]:
                print(f"  {ln}")
        return 0

    rep = analyze_impact(project_root, args.target)
    if args.json:
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 0 if rep.get("ok") else 1
    if not rep.get("ok"):
        print(f"ERROR: {rep.get('error')}", file=sys.stderr)
        return 1

    conf = rep.get("confirmed_dependents") or []
    inf = rep.get("inferred_dependents") or []
    unk = rep.get("unknown_dependencies") or []
    tests = rep.get("candidate_tests") or []
    print(ui.header(f"IT Engine Lab v{HARNESS_VERSION} — Change Impact Analyzer", rep["target"], "NO EXHAUSTIVO", "warn"))
    print(ui.kv_box(
        "Resumen de Impacto",
        [
            ("TARGET", rep["target"]),
            ("CONFIRMADOS", f"{len(conf)} (import estático exacto / alias tsconfig/jsconfig)"),
            ("INFERIDOS", f"{len(inf)} (2-hop transitivo / alias framework / referencia)"),
            ("DESCONOCIDOS", f"{rep.get('unknown_total_count', len(unk))} (imports dinámicos / alias sin resolver)"),
            ("TESTS CANDIDATOS", f"{len(tests)}"),
            ("EXHAUSTIVO", "NO (is_exhaustive=False)"),
        ],
        accent="warn",
    ))
    if conf:
        print(ui.table(["Archivo", "Tipo"], [[r["path"], r["kind"]] for r in conf[:20]], title="Dependientes Confirmados"))
    if inf:
        print(ui.table(["Archivo", "Tipo"], [[r["path"], r["kind"]] for r in inf[:20]], title="Dependientes Inferidos"))
    if unk:
        print(ui.table(["Archivo", "Tipo", "Detalle"], [[r["path"], r["kind"], r["detail"][:48]] for r in unk[:12]], title="Dependencias Desconocidas / Dinámicas"))
    if tests:
        print(ui.table(["Test Candidato", "Confianza"], [[r["path"], r["confidence"]] for r in tests[:20]], title="Pruebas Sugeridas"))
    for cav in (rep.get("caveats") or []):
        print(f"  ! {cav}")
    return 0


def cmd_slice(args: argparse.Namespace) -> int:
    from harness_intel import outline_file, slice_symbol  # noqa: E402

    project_root, _ = find_roots(args.workspace)
    if getattr(args, "symbol", "") or getattr(args, "line_range", ""):
        rep = slice_symbol(project_root, args.target, args.symbol or "", line_range=args.line_range or "")
        if args.json:
            print(json.dumps(rep, indent=2, ensure_ascii=False))
            return 0 if rep.get("ok") else 1
        if not rep.get("ok"):
            print(f"ERROR: {rep.get('error')}", file=sys.stderr)
            if rep.get("suggestions"):
                print("Suggestions: " + ", ".join(rep["suggestions"]), file=sys.stderr)
            return 1
        print(f"# {rep['path']} :: {rep['symbol']} (L{rep['start_line']}-L{rep['end_line']}, ~{rep['est_tokens']} tok vs ~{rep['full_file_est_tokens']} tok, -{rep['saved_pct']}%)")
        print(rep["content"])
        return 0

    rep = outline_file(project_root, args.target)
    if args.json:
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 0 if rep.get("ok") else 1
    if not rep.get("ok"):
        print(f"ERROR: {rep.get('error')}", file=sys.stderr)
        return 1
    print(ui.header(f"Outline — {rep['path']}", f"{rep['symbols_count']} symbols · {rep['total_lines']}L", f"-{rep['saved_pct']}% est", "ok"))
    print(ui.table(
        ["Tipo", "Simbolo", "Rango", "Lineas", "Firma"],
        [[s["kind"], s["qualified_name"], f"L{s['start_line']}-L{s['end_line']}", str(s["lines"]), s["signature"][:56]] for s in rep["symbols"][:80]],
    ))
    return 0


def cmd_eval(args: argparse.Namespace) -> int:
    from harness_eval_lab import compare_eval_reports, run_eval_lab  # noqa: E402

    _, harness_root = find_roots(args.workspace)
    if args.eval_cmd == "compare":
        rep = compare_eval_reports(Path(args.base), Path(args.curr))
        if args.json:
            print(json.dumps(rep, indent=2, ensure_ascii=False))
            return 0 if rep.get("ok") else 1
        print(ui.kv_box(
            "Evaluation Lab Compare",
            [
                ("VERSIONES", f"{rep.get('base_version')} -> {rep.get('curr_version')}"),
                ("DELTA", str(rep.get("delta_passed"))),
                ("REGRESIONES", ", ".join(rep.get("regressions") or []) or "ninguna"),
                ("MEJORAS", ", ".join(rep.get("improvements") or []) or "ninguna"),
            ],
            accent="ok" if rep.get("ok") else "err",
        ))
        return 0 if rep.get("ok") else 1

    out_p = Path(args.out).resolve() if getattr(args, "out", None) else None
    rep = run_eval_lab(harness_root, out_path=out_p)
    if args.json:
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 0 if rep.get("ok") else 1
    rows = [
        [ui.badge("PASS" if s["ok"] else "FAIL", "ok" if s["ok"] else "err"), s["level"], s["id"], s["detail"]]
        for s in rep["scenarios"]
    ]
    print(ui.header(f"IT Engine Lab v{HARNESS_VERSION} — Evaluation Lab (L1-L3)", f"{rep['passed']}/{rep['passed'] + rep['failed']} PASS", "PASS" if rep["ok"] else "FAIL", "ok" if rep["ok"] else "err"))
    print(ui.table(["Estado", "Nivel", "Escenario", "Detalle"], rows))
    return 0 if rep.get("ok") else 1


def cmd_data(args: argparse.Namespace) -> int:
    from harness_data_lab import lint_sql, profile_dataset, run_data_quality, suggest_schema  # noqa: E402

    act = args.data_cmd
    target = Path(args.target)
    try:
        if act == "profile":
            rep = profile_dataset(target)
        elif act == "quality":
            rep = run_data_quality(target, max_null_pct=float(args.max_null_pct))
        elif act == "schema":
            rep = suggest_schema(target, table_name=args.table or "")
        else:
            rep = lint_sql(target if target.is_file() else args.target)
    except Exception as exc:
        rep = {"ok": False, "error": str(exc)}
    if args.json:
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 0 if rep.get("ok") else 1
    if not rep.get("ok") and rep.get("error"):
        print(f"ERROR: {rep['error']}", file=sys.stderr)
        return 1
    if act == "schema":
        print(rep["ddl"])
        return 0
    print(json.dumps(rep, indent=2, ensure_ascii=False))
    return 0 if rep.get("ok") else 1


def cmd_docs(args: argparse.Namespace) -> int:
    from harness_doctor import audit_docs_consistency  # noqa: E402

    _, harness_root = find_roots(args.workspace)
    rep = audit_docs_consistency(harness_root)
    if args.json:
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 0 if rep["ok"] else 1
    if rep["ok"]:
        print(ui.header(f"Docs Audit — SYNC OK (v{HARNESS_VERSION})", str(harness_root), "PASS", "ok"))
        return 0
    print(ui.header(f"Docs Audit — {len(rep['issues'])} desfase(s)", str(harness_root), "FAIL", "err"))
    print(ui.table(
        ["Archivo", "Linea", "Detalle"],
        [[i["file"], str(i["line"]), i["issue"]] for i in rep["issues"]],
    ))
    return 1


def cmd_route(args: argparse.Namespace) -> int:
    from routing_engine import explain_route  # noqa: E402

    desc = " ".join(args.description or []).strip()
    if getattr(args, "explain", False) or getattr(args, "json", False):
        exp = explain_route(desc, phase=args.phase)
        if getattr(args, "json", False):
            print(json.dumps(exp, indent=2, ensure_ascii=False))
            return 0
        print(ui.kv_box(
            f"Router 2.0 · {exp['tier']} ({exp['effort_es']})",
            [
                ("MODELO", f"{exp['model']} [slot={exp['slot']}]"),
                ("RIESGO", f"{exp['risk_level']} | approval_required={exp['requires_approval']}"),
                ("INTENTS", ", ".join(exp["intents"])),
                ("NEGACIÓN", f"sí ({exp['negation_match']})" if exp["negated_risks"] else "no"),
                ("RAZONES", " | ".join(exp["reasons"])),
            ],
            accent="err" if exp["tier"] == "T3" else ("gold" if exp["tier"] == "T2" else "ok"),
        ))
        return 0
    tier, rule_id, reason = classify_work(desc, args.type, args.size, args.phase, args.criticality)
    row = TIER_BY_KEY[tier]
    rt_map = {
        "gemini4": row["gemini4"],
        "antigravity": f"{row['gemini4']} (subagent slot: {row['agy_slot']})",
        "gemini-cli": row["gemini_cli"],
        "vscode": row["vscode"],
        "claude": row["claude_cli"],
        "codex": row["codex_cli"],
    }
    target = rt_map.get(args.runtime, row["gemini4"])
    tier_kind = "err" if tier == "T3" else ("gold" if tier == "T2" else ("ok" if tier == "T1" else ("info" if tier == "T1_fast" else "warn")))
    print(
        ui.kv_box(
            f"Adaptive Route · {tier}",
            [
                ("TASK/WORK", f"{desc or '(generic)'} | {reason}"),
                ("RULE", f"{rule_id} -> {tier} ({row['gemini4']})"),
                ("EFFORT", f"effort={row['effort']} ({row['effort_es']})" + (" — recomienda /boost en tareas críticas" if row["effort"] == "very_high" else "")),
                (f"RUNTIME ({args.runtime})", target),
                ("SLOT", f"ANTIGRAVITY SUBAGENT SLOT: {row['agy_slot']}"),
            ],
            accent=tier_kind,
        )
    )
    return 0


def cmd_guard(args: argparse.Namespace) -> int:
    project_root, harness_root = find_roots(args.workspace)
    candidates = [
        project_root / ".agents" / "scripts" / "agy_hooks.py",
        harness_root / "scripts" / "agy_hooks.py",
        SCRIPT_DIR / "agy_hooks_src.py",
    ]
    hook_path = next((p for p in candidates if p.is_file()), None)
    if hook_path is None:
        print("ERROR: agy_hooks.py not found", file=sys.stderr)
        return 1

    import importlib.util

    spec = importlib.util.spec_from_file_location("agy_hooks_cli_mod", str(hook_path))
    if spec is None or spec.loader is None:
        print("ERROR: failed loading agy_hooks module", file=sys.stderr)
        return 1
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    os.environ["IT_ENGINE_LAB_AUDIT"] = "0"
    cmd_str = " ".join(args.command).strip()
    ctx = mod.Context(
        "guard-command",
        {"cwd": str(project_root), "toolCall": {"name": "run_command", "args": {"CommandLine": cmd_str}}},
    )
    res = mod.handle_guard_command(ctx)
    dec = str(res.get("decision") or "allow").upper()
    reason = str(res.get("reason") or ("Safe command allowed" if dec == "ALLOW" else ""))
    if "overwrite" in res:
        dec = "ALLOW+FILTER"
    kind = "err" if dec == "DENY" else ("warn" if dec in ("FORCE_ASK", "ASK") else "ok")
    print(
        ui.kv_box(
            f"Guardrail Policy Check",
            [
                ("COMMAND", cmd_str),
                ("DECISION", ui.badge(dec, kind)),
                ("REASON", reason or "-"),
            ],
            accent=kind,
        )
    )
    if dec == "DENY":
        return 2
    if dec in ("FORCE_ASK", "ASK"):
        return 3
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    project_root, harness_root = find_roots(args.workspace)
    st = collect_office_state(project_root, harness_root)
    p = st["project"]
    m = st["metrics"]
    ctrl = st.get("control") or {}
    routing_path = resolve_routing_path(project_root, harness_root)
    print(ui.header(f"IT Engine Lab Status ({st['mode']} mode)", st["workspace"], f"v{HARNESS_VERSION}", "ok"))
    print(
        ui.kv_box(
            "Workspace Telemetry",
            [
                ("Project", f"{p['name']} (slug={p['slug']})"),
                ("Phase", f"{p['phase']}/7 ({p['phase_status']})  {ui.bar(int(p['phase'] or 0), 7, 14)}"),
                ("Next", p.get("next") or "-"),
                ("Mode / Hooks", f"mode={ctrl.get('work_mode', 'auto')} · profile={ctrl.get('hook_profile', 'standard')} · instincts={ctrl.get('instincts_count', 0)}"),
                ("Unverified edits", ui.badge("YES", "warn") if m.get("unverified") else ui.badge("no", "ok")),
                ("Guardrails", f"{m.get('policy_total', 0)} rules ({m.get('policy_deny', 0)} deny, {m.get('policy_ask', 0)} ask)"),
                ("Routing table", str(routing_path)),
            ],
            accent="info",
        )
    )
    return 0


PENDING_GATES = "{G1: pending, G2: pending, G3: pending, G4: pending, G5: pending, G6: pending, G7: pending}"


def _reset_live_activity_file(project_root: Path, summary: str = "Protocolo reiniciado en Fase 1 (G1..G7 pendientes)") -> None:
    live_path = project_root / "harness" / "state" / "live-activity.json"
    if not live_path.parent.is_dir():
        return
    now = date.today().isoformat() + "T00:00:00Z"
    try:
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except Exception:
        pass
    payload = {
        "status": "idle",
        "active_agent": "orquestador",
        "caller": "",
        "callee": "",
        "active_tool": "",
        "active_target": "",
        "active_summary": summary,
        "model_slot": "inherit",
        "model_name": "Gemini 4 Carbon",
        "tier": "T2",
        "effort": "high",
        "effort_es": "Alto",
        "current_focus": "",
        "steps": [],
        "started_at": now,
        "updated_at": now,
    }
    try:
        tmp = live_path.parent / f".{live_path.name}.tmp.{os.getpid()}"
        tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8", newline="\n")
        os.replace(tmp, live_path)
    except Exception:
        pass


def _update_progress_frontmatter(
    progress_path: Path,
    slug: str,
    brief: str,
    *,
    reset_gates: bool = True,
    idle: bool = False,
) -> None:
    today = date.today().isoformat()
    progress_path.parent.mkdir(parents=True, exist_ok=True)
    init_phase = "0" if idle else "1"
    init_status = "idle" if idle else "in_progress"
    init_proj = "none" if idle else slug
    init_next = '"Sin proyecto activo"' if idle else '"Completar spec.md y validar con critic (G1 -> G2)"'
    if progress_path.is_file():
        text = progress_path.read_text(encoding="utf-8", errors="replace")
    else:
        text = (
            "---\n"
            f"project: {init_proj}\n"
            f"slug: {init_proj}\n"
            f"phase: {init_phase}\n"
            f"phase_status: {init_status}\n"
            f"gates: {PENDING_GATES}\n"
            f"next: {init_next}\n"
            f"updated: {today}\n"
            "---\n\n"
            "# IT Engine Lab — Project Progress Log\n\n"
        )
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) == 3:
            fm_lines = parts[1].strip().splitlines()
            kv: dict[str, str] = {}
            order: list[str] = []
            for ln in fm_lines:
                if ":" in ln:
                    k, v = ln.split(":", 1)
                    k = k.strip()
                    kv[k] = v.strip()
                    order.append(k)
            updates: dict[str, str] = {
                "project": init_proj,
                "slug": init_proj,
                "updated": today,
            }
            if reset_gates or "phase" not in kv:
                updates["phase"] = init_phase
                updates["phase_status"] = init_status
                updates["next"] = init_next
            if reset_gates or "gates" not in kv:
                updates["gates"] = PENDING_GATES
            for k, v in updates.items():
                if k not in kv:
                    order.append(k)
                kv[k] = v
            new_fm = "\n".join(f"{k}: {kv[k]}" for k in order)
            text = f"---\n{new_fm}\n---{parts[2]}"
    entry = (
        f"- {today}: Estado de protocolo reiniciado a inactivo (`G1..G7` pendientes).\n"
        if idle
        else (
            f"- {today}: Proyecto `{slug}` reanudado via `harness_cli.py start --resume`.\n"
            if not reset_gates
            else f"- {today}: Proyecto `{slug}` inicializado via `harness_cli.py` (Fase 1, `G1..G7` pendientes) — {brief[:120]}\n"
        )
    )
    if not text.endswith("\n"):
        text += "\n"
    text += entry
    progress_path.write_text(text, encoding="utf-8", newline="\n")


START_TEMPLATES: dict[str, dict[str, str]] = {
    "default": {
        "reqs": "- [ ] `[NEEDS CLARIFICATION]` Definir flujo principal y salidas esperadas\n",
        "accept": "- [ ] Verificable mediante comando reproducible y sin secretos expuestos\n",
        "extra_tasks": "",
    },
    "api": {
        "reqs": (
            "- [ ] Contratos REST/OpenAPI, códigos HTTP explícitos y validación estricta de entrada\n"
            "- [ ] Autenticación/autorización verificada (JWT/OAuth2) y tests negativos (BOLA/IDOR)\n"
        ),
        "accept": "- [ ] Endpoints responden con schema tipado, tests unitarios/contrato en verde y 0 secretos\n",
        "extra_tasks": (
            "\n- [ ] **T2** `M` — Implementar endpoints, validación y pruebas de contrato API\n"
            "  - `role`: `role-backend-api` | `tier`: `T1 (Gemini 4 Neon)`\n"
            "  - `files`: `src/`, `tests/`\n"
            "  - `done`: Endpoints y tests negativos verdes\n"
            "  - `accept`: Códigos HTTP y schemas validados\n"
            "  - `verify`: `pytest -q`\n"
        ),
    },
    "web": {
        "reqs": (
            "- [ ] Arquitectura de componentes responsive, estados loading/empty/error y WCAG 2.2 AA\n"
            "- [ ] Navegación por teclado, contraste adecuado y cero regresiones visuales\n"
        ),
        "accept": "- [ ] UI validada con build tipado, pruebas E2E/accesibilidad y 0 errores de consola\n",
        "extra_tasks": (
            "\n- [ ] **T2** `M` — Construir vistas/componentes accesibles y pruebas E2E\n"
            "  - `role`: `role-ux-ui` | `tier`: `T1 (Gemini 4 Neon)`\n"
            "  - `files`: `src/`, `tests/`\n"
            "  - `done`: Flujos UI y accesibilidad validados\n"
            "  - `accept`: Build limpio y checklist WCAG AA\n"
            "  - `verify`: `npm run build`\n"
        ),
    },
    "data": {
        "reqs": (
            "- [ ] Pipeline ETL/ELT idempotente con particionado, backfills seguros y chequeos de calidad\n"
            "- [ ] Esquemas SQL versionados mediante migraciones expand -> contract\n"
        ),
        "accept": "- [ ] Ejecución idempotente verificada sin duplicados ni fugas de datos\n",
        "extra_tasks": (
            "\n- [ ] **T2** `M` — Implementar pipeline ETL/ELT y pruebas de calidad de datos\n"
            "  - `role`: `role-data-engineer` | `tier`: `T1 (Gemini 4 Neon)`\n"
            "  - `files`: `pipelines/`, `sql/`, `tests/`\n"
            "  - `done`: Transformaciones idempotentes y tests verdes\n"
            "  - `accept`: Validación de esquema y conteos\n"
            "  - `verify`: `pytest -q`\n"
        ),
    },
    "iac": {
        "reqs": (
            "- [ ] Infraestructura declarativa modular (Terraform/OpenTofu/K8s) con estado remoto bloqueado\n"
            "- [ ] Reglas IAM least-privilege y compuerta humana (`plan`/diff) antes de aplicar cambios\n"
        ),
        "accept": "- [ ] `terraform validate` / `plan` limpio sin secretos hardcodeados ni alertas críticas\n",
        "extra_tasks": (
            "\n- [ ] **T2** `M` — Escribir módulos IaC y validar plan en dry-run\n"
            "  - `role`: `role-devops` | `tier`: `T1 (Gemini 4 Neon)`\n"
            "  - `files`: `infra/`\n"
            "  - `done`: Módulos validados y escaneados\n"
            "  - `accept`: Plan limpio sin exposiciones públicas inseguras\n"
            "  - `verify`: `terraform validate`\n"
        ),
    },
    "saas": {
        "reqs": (
            "- [ ] **Business Case (G1):** definir ICP, planes de precio, unit economics (`BRAND-CONTEXT.md`) y KPIs de lanzamiento\n"
            "- [ ] **Producto Full-Stack:** API autenticada + UI accesible (WCAG AA) + eventos de conversión y SEO técnico\n"
            "- [ ] **Privacidad y Lanzamiento (G7):** ToS/GDPR/LFPDPPP (`[requiere revisión legal humana]`), onboarding FAQ y plan de campaña\n"
        ),
        "accept": "- [ ] Producto verificado end-to-end, SEO/UTMs validados, compliance revisado y GTM Readiness en `PASS`\n",
        "extra_tasks": (
            "\n- [ ] **T2** `M` — Definir calendario GTM, tracking UTM, SEO técnico y plan de campaña\n"
            "  - `role`: `role-marketing-pm` | `tier`: `T1 (Gemini 4 Neon)`\n"
            "  - `files`: `docs/`, `web/`\n"
            "  - `done`: Brief de campaña, UTMs y metas SEO verificadas\n"
            "  - `accept`: Checklist GTM completo con métricas instrumentadas\n"
            "  - `verify`: `python scripts/harness_cli.py health`\n"
            "\n- [ ] **T3** `M` — Revisar privacidad, términos y cumplimiento de licencias OSS (revisión legal humana)\n"
            "  - `role`: `role-legal-compliance` | `tier`: `T2 (Gemini 4 Carbon)`\n"
            "  - `files`: `docs/legal/`, `harness/company/BRAND-CONTEXT.md`\n"
            "  - `done`: Inventario PII, licencias OSS y matriz de controles documentados\n"
            "  - `accept`: Cero secretos, políticas enlazadas y nota de revisión legal humana\n"
            "  - `verify`: `python .agents/skills/harness-doctor/scripts/validate.py`\n"
        ),
    },
    "gtm-launch": {
        "reqs": (
            "- [ ] Plan de lanzamiento Go-To-Market con ICP, canales, UTMs y mensajes alineados a `BRAND-CONTEXT.md`\n"
            "- [ ] SEO técnico (`meta`, OpenGraph, JSON-LD, `sitemap.xml`), copy de landing, emails de onboarding y FAQs de soporte\n"
        ),
        "accept": "- [ ] Auditoría `gtm-strategist` en `PASS` con analítica, SEO y materiales de campaña verificados\n",
        "extra_tasks": (
            "\n- [ ] **T2** `M` — Diseñar plan de campaña GTM, embudo AARRR y checklist de lanzamiento\n"
            "  - `role`: `role-marketing-pm` | `tier`: `T1 (Gemini 4 Neon)`\n"
            "  - `files`: `docs/gtm/`, `harness/company/BRAND-CONTEXT.md`\n"
            "  - `done`: Calendario GTM, copy, UTMs y SEO checklist aprobados\n"
            "  - `accept`: Veredicto `PASS` de `gtm-strategist`\n"
            "  - `verify`: `python scripts/harness_cli.py status`\n"
        ),
    },
    "enterprise-app": {
        "reqs": (
            "- [ ] Arquitectura corporativa con SSO/OIDC, RBAC estricto y auditoría OWASP/SOC2\n"
            "- [ ] Presupuesto FinOps / unit economics por usuario activo y runbooks operativos en evidencia\n"
        ),
        "accept": "- [ ] Seguridad, compliance, presupuestos FinOps y pruebas en verde con cero secretos expuestos\n",
        "extra_tasks": (
            "\n- [ ] **T2** `M` — Auditar cumplimiento SOC2/privacidad, RBAC y licencias OSS\n"
            "  - `role`: `role-legal-compliance` | `tier`: `T2 (Gemini 4 Carbon)`\n"
            "  - `files`: `docs/`, `src/`\n"
            "  - `done`: Controles de privacidad, RBAC y licencias documentados\n"
            "  - `accept`: `validate.py` sin fallos y sin riesgos abiertos\n"
            "  - `verify`: `python .agents/skills/harness-doctor/scripts/validate.py`\n"
            "\n- [ ] **T3** `S` — Modelar unit economics y presupuesto cloud/IA por usuario activo\n"
            "  - `role`: `role-finance-bizops` | `tier`: `T1_fast (Gemini Helium)`\n"
            "  - `files`: `docs/finops/`\n"
            "  - `done`: Tabla de costos, margen bruto y alertas FinOps lista\n"
            "  - `accept`: Supuestos explícitos y métricas consistentes\n"
            "  - `verify`: `python scripts/harness_cli.py cost-report --json`\n"
        ),
    },
}


def cmd_start(args: argparse.Namespace) -> int:
    project_root, _ = find_roots(args.workspace)
    slug = re.sub(r"[^a-z0-9-]+", "-", args.slug.lower()).strip("-") or "proyecto"
    brief = " ".join(args.brief or []).strip() or f"Proyecto {slug}"
    tpl_key = str(getattr(args, "template", "default") or "default").lower()
    tpl = START_TEMPLATES.get(tpl_key, START_TEMPLATES["default"])
    today = date.today().isoformat()

    proj_dir = project_root / "harness" / "specs" / "projects" / slug
    proj_dir.mkdir(parents=True, exist_ok=True)

    templates: dict[str, str] = {
        "spec.md": (
            f"# Spec — {slug}\n\n"
            f"- **Fecha**: {today}\n"
            f"- **Plantilla**: `{tpl_key}`\n"
            "- **Estado**: Draft (Fase 1 Framing)\n"
            "- **Criticidad**: `[NEEDS CLARIFICATION: low | medium | high | critical]`\n\n"
            "## Objetivo y Alcance\n"
            f"{brief}\n\n"
            "## Requerimientos Funcionales\n"
            f"{tpl['reqs']}\n"
            "## Criterios de Aceptación\n"
            f"{tpl['accept']}"
        ),
        "plan.md": (
            f"# Plan Técnico — {slug}\n\n"
            "## Arquitectura y Stack\n"
            f"- Plantilla base `{tpl_key}` (`[NEEDS CLARIFICATION]` detalles en Fase 3 con `/sdd-plan` tras G2).\n\n"
            "## Enrutamiento Gemini 4 (`harness/models/routing.yaml`)\n"
            "- Orquestación / Spec / Seguridad: `Gemini 4 Carbon` (`T2`)\n"
            "- Implementación S/M y Tests: `Gemini 4 Neon` (`T1`)\n"
            "- Inspección rápida / SQL / Research: `Gemini Helium` (`T1_fast`)\n"
            "- Docs / Runbooks / `/retro`: `Gemini 4 Hydrogen` (`T0`)\n"
        ),
        "tasks.md": (
            f"# Tasks — {slug}\n\n"
            "- [ ] **T1** `S` — Definir alcance y arquitectura base\n"
            "  - `role`: `role-software-engineer` | `tier`: `T2 (Gemini 4 Carbon)`\n"
            f"  - `files`: `harness/specs/projects/{slug}/spec.md`, `harness/specs/projects/{slug}/plan.md`\n"
            "  - `done`: Requisitos sin ambigüedades críticas\n"
            "  - `accept`: Critic PASS en Fase 2\n"
            "  - `verify`: `python scripts/harness_cli.py status`\n"
            f"{tpl['extra_tasks']}"
        ),
        "credentials.md": (
            f"# Credentials Inventory — {slug}\n\n"
            "> Nunca escribir valores secretos aquí. Registrar únicamente nombres de variables/rutas y estado.\n\n"
            "| Sistema | Variable / Ruta | Verificación read-only | Estado |\n"
            "|---|---|---|---|\n"
            "| Ejemplo | `$EXAMPLE_TOKEN` | N/A | pending |\n"
        ),
    }

    written: list[str] = []
    skipped: list[str] = []
    for fname, content in templates.items():
        fpath = proj_dir / fname
        if fpath.exists() and not args.force:
            skipped.append(fname)
        else:
            fpath.write_text(content, encoding="utf-8", newline="\n")
            written.append(fname)

    progress_path = project_root / "harness" / "state" / "PROGRESS.md"
    keep_gates = False
    if getattr(args, "resume", False) and progress_path.is_file():
        cur_txt = progress_path.read_text(encoding="utf-8", errors="replace")
        fm_match = re.search(r"^slug:\s*(.+)$", cur_txt, re.MULTILINE)
        if fm_match and fm_match.group(1).strip().strip('"').strip("'") == slug:
            keep_gates = True
    _update_progress_frontmatter(progress_path, slug, brief, reset_gates=not keep_gates)
    if not keep_gates:
        _reset_live_activity_file(project_root)

    print(f"Bootstrapped SDD project `{slug}` @ {proj_dir} (0 LLM tokens used)")
    if written:
        print(f"  Created: {', '.join(written)}")
    if skipped:
        print(f"  Preserved existing: {', '.join(skipped)}")
    status_note = "resumed existing phase & gates" if keep_gates else "phase=1, gates=G1..G7 pending"
    print(f"  Updated: {progress_path} ({status_note})")
    return 0


def cmd_reset(args: argparse.Namespace) -> int:
    project_root, harness_root = find_roots(args.workspace)
    progress_path = project_root / "harness" / "state" / "PROGRESS.md"
    st = collect_office_state(project_root, harness_root)
    cur_slug = st["project"].get("slug") or "mi-proyecto"
    target_slug = (args.slug or ("" if cur_slug == "none" else cur_slug) or "mi-proyecto").strip()
    target_slug = re.sub(r"[^a-z0-9-]+", "-", target_slug.lower()).strip("-") or "mi-proyecto"

    if args.idle:
        _update_progress_frontmatter(progress_path, "none", "idle", reset_gates=True, idle=True)
        _reset_live_activity_file(project_root, "Sin proyecto activo — protocolo en espera")
        print(f"Reset IT Engine Lab protocol to idle @ {progress_path} (phase=0, gates=G1..G7 pending)")
        return 0

    _update_progress_frontmatter(progress_path, target_slug, "Reinicio manual de compuertas G1..G7", reset_gates=True, idle=False)
    _reset_live_activity_file(project_root, f"Proyecto {target_slug} reiniciado en Fase 1 (G1..G7 pendientes)")
    print(f"Reset IT Engine Lab protocol for `{target_slug}` @ {progress_path} (phase=1, gates=G1..G7 pending)")
    return 0


def cmd_cost_report(args: argparse.Namespace) -> int:
    project_root, harness_root = find_roots(args.workspace)
    st = collect_office_state(project_root, harness_root)
    fin = st.get("finops", {})
    if args.json:
        print(json.dumps({"workspace": st["workspace"], "project": st["project"], "finops": fin}, indent=2, ensure_ascii=False))
        return 0

    roster_mix = fin.get("roster_mix", {})
    real_runs = fin.get("real_model_runs", {})
    usd = fin.get("usd_summary") or {}
    pname = st["project"].get("display_name", st["project"].get("name", "none"))
    print(ui.header(f"IT Engine Lab FinOps Report", f"{st['workspace']} · Project: {pname} (Phase {st['project'].get('phase', 1)}/7)", f"-{usd.get('routing_saved_pct', 0)}% vs Carbon", "ok"))
    buckets = [
        ("Gemini 4 Hydrogen [flash_lite]", roster_mix.get("Gemini 4 Hydrogen", 0)),
        ("Gemini Helium [flash]", roster_mix.get("Gemini Helium", 0) + roster_mix.get("Gemini 4 Argon", 0)),
        ("Gemini 4 Neon [flash]", roster_mix.get("Gemini 4 Neon", 0)),
        ("Gemini 4 Carbon [pro]", roster_mix.get("Gemini 4 Carbon", 0)),
        ("Orquestador [inherit]", "-"),
    ]
    tot_runs = max(1, sum(int(real_runs.get(lbl, 0)) for lbl, _ in buckets))
    c_rows = []
    for label, roster_cnt in buckets:
        cnt = int(real_runs.get(label, 0))
        c_rows.append([label, str(roster_cnt), ui.bar(cnt, tot_runs, 14, "info"), str(cnt)])
    print(ui.table(["Modelo Gemini 4", "Roles", "Distribucion", "Despachos"], c_rows, right_cols={1, 3}))
    print(
        ui.kv_box(
            "Token & USD Savings",
            [
                ("Test-log filter", f"raw={fin.get('test_log_bytes', 0)} B · saved={fin.get('saved_test_bytes', 0)} B (~{fin.get('est_saved_tokens', 0)} tok)"),
                ("FinOps USD Est.", f"${usd.get('est_actual_usd', 0.0):.4f} vs all-Carbon ${usd.get('est_all_carbon_usd', 0.0):.4f} (ahorro ~${usd.get('est_saved_usd', 0.0):.4f})"),
            ],
            accent="ok",
        )
    )
    return 0


def cmd_health(args: argparse.Namespace) -> int:
    project_root, harness_root = find_roots(args.workspace)
    st = collect_office_state(project_root, harness_root)
    health = st.get("health", {})
    fin = st.get("finops", {})
    live = st.get("live", {})
    proj = st.get("project", {})

    pointers: list[dict[str, Any]] = []
    for pdir in plugin_data_read_dirs():
        pf = pdir / "active-workspace.json"
        if pf.is_file():
            try:
                pdata = json.loads(pf.read_text(encoding="utf-8", errors="replace"))
                ws = str(pdata.get("workspace") or "")
                pointers.append(
                    {
                        "path": str(pf),
                        "workspace": ws,
                        "updated_at": str(pdata.get("updated_at") or ""),
                        "matches_current": Path(ws).resolve() == project_root.resolve() if ws else False,
                    }
                )
            except Exception:
                pointers.append({"path": str(pf), "workspace": "", "updated_at": "", "matches_current": False})
        else:
            pointers.append({"path": str(pf), "workspace": "", "updated_at": "", "matches_current": False})

    global_plugin_skills = Path.home() / ".gemini" / "config" / "plugins" / "it-engine-lab" / "skills"
    ws_skills = project_root / ".agents" / "skills"
    duplicate_plugin_active = (
        ws_skills.is_dir()
        and global_plugin_skills.is_dir()
        and ws_skills.resolve() != global_plugin_skills.resolve()
    )

    drift_info = check_sync_drift(project_root)
    payload = {
        "version": HARNESS_VERSION,
        "workspace": st["workspace"],
        "project": proj.get("display_name", proj.get("name", "none")),
        "phase": proj.get("phase", 0),
        "hooks_alive": bool(health.get("hooks_alive")),
        "stale_seconds": health.get("stale_seconds", 999),
        "last_event_ts": health.get("last_event_ts", ""),
        "live": {
            "status": live.get("status", "idle"),
            "active_agent": live.get("active_agent", "orquestador"),
            "tier": live.get("tier", "T2"),
            "effort_es": live.get("effort_es", "Alto"),
            "model_name": live.get("model_name", "Gemini 4 Carbon"),
        },
        "route_counts": health.get("route_counts", {}),
        "recent_routes": health.get("recent_routes", []),
        "real_model_runs": fin.get("real_model_runs", {}),
        "real_subagent_runs": health.get("real_subagent_runs", 0),
        "guardrails": {
            "blocks": st.get("metrics", {}).get("guard_blocks", 0),
            "asks": st.get("metrics", {}).get("guard_asks", 0),
        },
        "pointers": pointers,
        "duplicate_plugin_active": duplicate_plugin_active,
        "drift_count": drift_info["drift_count"],
        "global_plugin_version": drift_info["global_plugin_version"],
    }
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    status_lbl = "ACTIVO" if payload["hooks_alive"] else "EN ESPERA"
    print(ui.header(f"IT Engine Lab v{HARNESS_VERSION} — Salud Viva y Modelos", payload["workspace"], status_lbl, "ok" if payload["hooks_alive"] else "warn"))
    rc = payload["route_counts"]
    runs = payload["real_model_runs"]
    print(
        ui.kv_box(
            "Estado del Turno",
            [
                ("Proyecto", f"{payload['project']} (Fase {payload['phase']}/7)"),
                ("Pulso Hooks", f"{ui.badge(status_lbl, 'ok' if payload['hooks_alive'] else 'warn')} último={payload['last_event_ts'] or 'N/A'} ({payload['stale_seconds']}s)"),
                ("Modelo activo", f"{payload['live']['active_agent']} · {payload['live']['model_name']} · {payload['live']['effort_es']} ({payload['live']['tier']})"),
                ("Clasificaciones", f"T0={rc.get('T0',0)} · T1f={rc.get('T1_fast',0)} · T1={rc.get('T1',0)} · T2={rc.get('T2',0)} · T3={rc.get('T3',0)}"),
                ("Guardrails", f"{payload['guardrails']['blocks']} deny / {payload['guardrails']['asks']} force_ask"),
                ("Drift / Sync", ui.badge("0 drift", "ok") if drift_info["drift_count"] == 0 else ui.badge(f"{drift_info['drift_count']} drift", "err")),
            ],
            accent="ok" if drift_info["drift_count"] == 0 else "warn",
        )
    )
    p_rows = [[ui.badge("OK", "ok") if ptr["matches_current"] else ui.badge("DESFASADO", "warn"), ptr["path"], ptr["workspace"] or "(vacío)"] for ptr in pointers]
    if p_rows:
        print(ui.table(["Estado", "Puntero Live MCP", "Workspace"], p_rows))
    if payload["recent_routes"]:
        r_rows = [[ui.badge(rt["tier"], "info"), rt["effort"], rt["model"], rt["summary"]] for rt in payload["recent_routes"][:5]]
        print(ui.table(["Tier", "Esfuerzo", "Modelo", "Último Prompt"], r_rows, title="Cambios Recientes de Esfuerzo"))
    s_keys = ("Gemini 4 Hydrogen [flash_lite]", "Gemini Helium [flash]", "Gemini 4 Neon [flash]", "Gemini 4 Carbon [pro]", "Orquestador [inherit]")
    tot_s = max(1, sum(int(runs.get(k, 0)) for k in s_keys))
    print(ui.table(["Slot Gemini 4", "Uso", "Eventos"], [[k, ui.bar(int(runs.get(k, 0)), tot_s, 14, "info"), str(runs.get(k, 0))] for k in s_keys], right_cols={2}))
    if drift_info["drift_count"] > 0:
        print(ui.amber(f"[AVISO Drift] {drift_info['drift_count']} archivo(s) desincronizados (global={drift_info['global_plugin_version'] or 'n/a'} vs v{HARNESS_VERSION}): ejecuta `python scripts/harness_cli.py drift --fix`."))
    if duplicate_plugin_active:
        print(ui.dim("[AVISO Tokens] Plugin global + .agents/ activos a la vez; puedes usar `--pause-plugin` o `/compact`."))
    return 0


PRE_COMMIT_PY = r'''#!/usr/bin/env python3
"""IT Engine Lab — Pure-Python pre-commit secret scanner (Article 4)."""
import re
import subprocess
import sys

PATTERNS = [
    ("AWS Access Key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("Private Key Block", re.compile(r"-----BEGIN (?:RSA|EC|OPENSSH|DSA|PGP|PRIVATE) KEY-----")),
    ("GitHub Token", re.compile(r"(?:(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})")),
    ("GitLab Token", re.compile(r"glpat-[A-Za-z0-9_-]{20,}")),
    ("Stripe Live/Webhook Key", re.compile(r"\b(?:sk_live|rk_live|whsec)_[0-9a-zA-Z]{16,}\b")),
    ("HuggingFace Token", re.compile(r"\bhf_[A-Za-z0-9]{24,}\b")),
    ("npm Token", re.compile(r"\bnpm_[A-Za-z0-9]{24,}\b")),
    ("PyPI Token", re.compile(r"\bpypi-[A-Za-z0-9_-]{32,}\b")),
    ("SendGrid Key", re.compile(r"\bSG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{20,}\b")),
    ("API Key (sk-...)", re.compile(r"sk-(?:ant-|proj-)?[A-Za-z0-9_-]{20,}")),
    ("Google API Key", re.compile(r"AIza[0-9A-Za-z_-]{35}")),
    ("Slack Token", re.compile(r"xox[baprs]-[0-9A-Za-z-]{10,}")),
]


def main() -> int:
    res = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        return 0
    files = [ln.strip() for ln in res.stdout.splitlines() if ln.strip()]
    violations = []
    for path in files:
        norm = path.replace("\\", "/")
        base = norm.rsplit("/", 1)[-1]
        if base == ".env" or (base.startswith(".env.") and base not in (".env.example", ".env.template", ".env.sample")):
            violations.append((path, "Blocked .env file (use .env.example)"))
            continue
        blob = subprocess.run(["git", "show", f":{path}"], capture_output=True)
        if blob.returncode != 0:
            continue
        text = blob.stdout.decode("utf-8", errors="ignore")
        for label, rx in PATTERNS:
            if rx.search(text):
                violations.append((path, label))
    if violations:
        print("BLOCKED by IT Engine Lab pre-commit secret guard (Article 4):", file=sys.stderr)
        for path, label in violations:
            print(f"  - {path}: {label}", file=sys.stderr)
        print("Remove secrets or move keys to env/vault and restage before committing.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''


def cmd_install_git_hooks(args: argparse.Namespace) -> int:
    project_root, _ = find_roots(args.workspace)
    proc = subprocess.run(
        ["git", "-C", str(project_root), "rev-parse", "--git-dir"],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        print(f"ERROR: Not a git repository: {project_root}", file=sys.stderr)
        return 1
    git_dir_raw = Path(proc.stdout.strip())
    git_dir = git_dir_raw if git_dir_raw.is_absolute() else (project_root / git_dir_raw)
    hooks_dir = git_dir / "hooks"
    hooks_dir.mkdir(parents=True, exist_ok=True)

    scanner_path = hooks_dir / "it_engine_pre_commit.py"
    scanner_path.write_text(PRE_COMMIT_PY, encoding="utf-8", newline="\n")

    hook_path = hooks_dir / "pre-commit"
    hook_path.write_text(
        '#!/bin/sh\nPY=""\nif command -v python3 >/dev/null 2>&1 && python3 -c "import sys" >/dev/null 2>&1; then\n  PY=python3\nelif command -v python >/dev/null 2>&1; then\n  PY=python\nfi\nexec "$PY" "$(dirname "$0")/it_engine_pre_commit.py" "$@"\n',
        encoding="utf-8",
        newline="\n",
    )
    for p in (scanner_path, hook_path):
        try:
            p.chmod(0o755)
        except OSError:
            pass
    print(f"Installed IT Engine Lab pre-commit secret guard -> {hook_path}")
    return 0


def cmd_office(args: argparse.Namespace) -> int:
    if getattr(args, "serve", False):
        launch_cwd = Path.cwd().resolve()
        is_plugin_dir = (launch_cwd / "plugin.json").is_file()
        if (
            args.workspace is None
            and not is_plugin_dir
            and ((launch_cwd / ".agents").is_dir() or (launch_cwd / "harness").is_dir() or (launch_cwd / ".git").exists())
        ):
            register_active_workspace(launch_cwd, set_active=True)
    project_root, harness_root = find_roots(args.workspace, follow_active=(args.workspace is None))
    if getattr(args, "serve", False):
        port = int(getattr(args, "port", 8765) or 8765)
        compact = bool(args.compact)
        return serve_office_http(
            args.workspace,
            port=port,
            compact=compact,
            open_browser=bool(args.open),
        )

    html, state = render_office_html(str(project_root), compact=args.compact)
    out_path = Path(args.out).resolve() if args.out else (project_root / "office_rendered.html")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8", newline="\n")
    print(f"Rendered Virtual Office ({len(html.encode('utf-8'))} bytes) -> {out_path} [project={state['project']['slug']}]")
    if args.open:
        if sys.platform.lower().startswith("linux") and not (
            os.environ.get("DISPLAY", "").strip() or os.environ.get("WAYLAND_DISPLAY", "").strip()
        ):
            print(f"Headless environment detected — open manually: {out_path.as_uri()}")
        else:
            opened = webbrowser.open(out_path.as_uri())
            print(f"Browser open requested: {opened} ({out_path.as_uri()})")
    return 0


def cmd_platform(args: argparse.Namespace) -> int:
    from runtime_detector import detect_platform_profile  # noqa: E402

    prof = detect_platform_profile()
    if getattr(args, "json", False):
        print(json.dumps(prof, indent=2, ensure_ascii=False))
        return 0
    rows = [
        ("OS Family", prof["os_family"]),
        ("Arch", prof["arch"]),
        ("Distro", f"{prof['distro_name']} ({prof['linux_family']})" if prof["os_family"] == "linux" else prof["sys_platform"]),
        ("libc / init", f"{prof['libc']} / {prof['init_system']}"),
        ("Desktop", f"{prof['desktop_env']} (headless={prof['is_headless']})"),
        ("Clipboard", prof["clipboard_backend"]),
        ("Browser Open", str(prof["can_open_browser"])),
        ("Python", f"{prof['python_version']} (ok={prof['python_ok']})"),
    ]
    print(ui.kv_box(f"IT Engine Lab v{HARNESS_VERSION} — Platform Profile", rows, accent="info"))
    return 0


def cmd_adapters(args: argparse.Namespace) -> int:
    from harness_adapters import inspect_ecosystem, resolve_provider_model  # noqa: E402

    project_root, _ = find_roots(getattr(args, "workspace", None))
    if getattr(args, "probe_local", False):
        from harness_provider_client import probe_local_providers  # noqa: E402

        rep = probe_local_providers(timeout_s=float(getattr(args, "timeout", 1.5) or 1.5))
        if getattr(args, "json", False):
            print(json.dumps(rep, indent=2, ensure_ascii=False))
        else:
            for pid, info in rep.get("probes", {}).items():
                print(f"  {pid:12s}: reachable={info['reachable']} models={info['models_count']} {info['error']}".strip())
        return 0
    if getattr(args, "invoke", ""):
        from harness_provider_client import invoke_with_fallback  # noqa: E402

        prov_csv = str(getattr(args, "providers", "") or getattr(args, "provider", "") or "ollama,lm_studio,google")
        chain = [p.strip() for p in prov_csv.split(",") if p.strip()]
        rep = invoke_with_fallback(
            chain,
            args.invoke,
            tier=getattr(args, "tier", "T1") or "T1",
            max_tokens=int(getattr(args, "max_tokens", 512) or 512),
            timeout_s=float(getattr(args, "timeout", 15.0) or 15.0),
            project_root=project_root,
        )
        if getattr(args, "json", False):
            print(json.dumps(rep, indent=2, ensure_ascii=False))
        elif rep.get("ok"):
            print(rep.get("text", ""))
        else:
            print(f"ERROR [{rep.get('error_code')}]: {rep.get('error')}", file=sys.stderr)
        return 0 if rep.get("ok") else 1
    if getattr(args, "provider", ""):
        res = resolve_provider_model(args.provider, getattr(args, "tier", "T1") or "T1", project_root=project_root)
        if getattr(args, "json", False):
            print(json.dumps(res, indent=2, ensure_ascii=False))
        elif res.get("ok"):
            print(f"{res['provider']} [{res['tier']}] -> {res['model']} ({res['protocol']})")
        else:
            print(f"ERROR: {res.get('error')}", file=sys.stderr)
        return 0 if res.get("ok") else 1

    eco = inspect_ecosystem(project_root)
    layer = str(getattr(args, "layer", "all") or "all").lower()
    if getattr(args, "json", False):
        out = eco if layer == "all" else {"ok": True, "layer": layer, "data": eco.get(layer), "secrets_exposed": False}
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0
    cnt = eco["counts"]
    print(
        ui.header(
            f"IT Engine Lab v{HARNESS_VERSION} — Universal AI Ecosystem",
            f"Providers={cnt['providers']} ({cnt['providers_configured']} cfg) · Agents={cnt['agents']} · IDEs={cnt['ides']} · Protocols={cnt['protocols']}",
            "5 LAYERS",
            "info",
        )
    )
    if layer in ("all", "providers"):
        rows = [[p["id"], p["kind"], p["protocol"], "OK" if p["configured"] else "-", p["verification"]] for p in eco["providers"]]
        print(ui.table(["Provider", "Kind", "Protocol", "Configured", "Verification"], rows))
    if layer in ("all", "ides"):
        rows = [[i["id"], ", ".join(i.get("capabilities") or []), "OK" if i.get("bridge_present") else "-"] for i in eco["ides"]]
        print(ui.table(["IDE", "Capabilities", "Bridge"], rows))
    return 0


def cmd_wizard(args: argparse.Namespace) -> int:
    project_root, harness_root = find_roots(args.workspace)
    print(ui.header(f"IT Engine Lab v{HARNESS_VERSION} — Asistente Rápido en Español", str(project_root), "WIZARD", "gold"))
    print(
        ui.kv_box(
            "Menú Principal",
            [
                (ui.gold("[1]"), "Iniciar proyecto nuevo (0 tokens -> harness/specs/projects/)"),
                (ui.gold("[2]"), "Abrir Oficina Virtual 3D en vivo (--serve --open)"),
                (ui.gold("[3]"), "Instalar puentes (Antigravity/VS Code/Cursor) en otro repo"),
                (ui.gold("[4]"), "Ver salud del harness y reporte FinOps Gemini 4"),
                (ui.gold("[5]"), "Ver frases listas para copiar y pegar en el chat"),
                (ui.gold("[6]"), "Diagnóstico completo (gate check + budget FinOps + mapa de código)"),
                (ui.gold("[7]"), "Configurar Empresa TI (BRAND-CONTEXT.md -> company init)"),
                (ui.gold("[8]"), "Lanzar Squad multi-departamento (proposal|launch|incident|audit-client)"),
                (ui.gold("[9]"), "Detectar modelos reales (agy models) y plan de ahorro Ultra-Eco"),
                (ui.dim("[0]"), "Salir"),
            ],
            accent="gold",
        )
    )
    if getattr(args, "show_menu", False):
        return 0

    try:
        choice = input("Elige una opción (0-9): ").strip()
    except EOFError:
        return 0

    if choice == "1":
        slug = input("Nombre corto del proyecto (ej. tienda-api): ").strip() or "mi-proyecto"
        brief = input("¿Qué quieres construir? (1 frase): ").strip() or "Proyecto nuevo"
        return cmd_start(argparse.Namespace(slug=slug, brief=[brief], workspace=str(project_root), force=False))
    if choice == "2":
        return cmd_office(argparse.Namespace(workspace=str(project_root), out=None, compact=False, open=True, serve=True, port=8765))
    if choice == "3":
        target = input("Ruta completa del otro repositorio: ").strip().strip('"')
        if not target:
            print("Ruta vacía; cancelado.")
            return 1
        installer = SCRIPT_DIR / "install_antigravity.py"
        if not installer.is_file():
            installer = harness_root / "scripts" / "install_antigravity.py"
        return subprocess.run([sys.executable, str(installer), "--ide-into", target]).returncode
    if choice == "4":
        installer = SCRIPT_DIR / "install_antigravity.py"
        if installer.is_file():
            subprocess.run([sys.executable, str(installer), "--check"])
        return cmd_cost_report(argparse.Namespace(workspace=str(project_root), json=False))
    if choice == "5":
        print(
            "\nFrases listas para pegar en el chat de Antigravity:\n"
            '  - Proyecto guiado:  /protocol start mi-app "Quiero una app de ..."\n'
            "  - Guía rápida:      /quickstart\n"
            "  - Diseño / UI-UX:   Usa /role-ux-ui para mejorar las pantallas\n"
            "  - Backend / API:    Usa /role-backend-api para crear los endpoints\n"
            "  - Frontend React:   Usa /role-frontend para construir los componentes\n"
            "  - QA E2E:           Usa /role-qa-automation para pruebas Playwright\n"
            "  - Debugging:        Usa el subagente debugger para encontrar la raíz del error\n"
            "  - Oficina 3D:       /virtual-office\n"
        )
        return 0
    if choice == "6":
        cmd_gate(argparse.Namespace(workspace=str(project_root), gate="all", strict=False, json=False))
        cmd_budget(argparse.Namespace(workspace=str(project_root), json=False))
        return cmd_map(argparse.Namespace(workspace=str(project_root), out=None))
    if choice == "7":
        cname = input("Nombre de tu empresa TI: ").strip() or "Mi Empresa TI"
        cstack = input("Stack aprobado (ej. Python,React,Postgres): ").strip()
        return cmd_company(argparse.Namespace(co_cmd="init", name=cname, value_prop="", tone="", icp="", pricing="", jurisdiction="", stack=cstack, workspace=str(project_root), json=False))
    if choice == "8":
        sq = input("Squad (proposal|launch|incident|audit-client): ").strip() or "proposal"
        tgt = input("Cliente/proyecto/incidente: ").strip() or "demo"
        return cmd_squad(argparse.Namespace(sq_cmd="run", squad_id=sq, target=tgt, apply=True, workspace=str(project_root), json=False))
    if choice == "9":
        cmd_models(argparse.Namespace(detect=True, sync_detected=False, apply=False, workspace=str(project_root), json=False))
        return cmd_eco(argparse.Namespace(detect=True, plan=True, profile_auto=False, pause_duplicate=False, apply=False, workspace=str(project_root), json=False))
    return 0


def cmd_gate(args: argparse.Namespace) -> int:
    project_root, _ = find_roots(args.workspace)
    res = evaluate_gates(project_root, gate_filter=args.gate)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(ui.header(f"Gate Check — {res['project']}", f"Phase {res['phase']}/7 · Strict G1-G7 Evidence", f"{res['passed']}/{res['passed'] + res['failed']} PASS", "ok" if res["ok"] else "err"))
        g_rows = [[ui.bold(g["gate"]), ui.badge(g["status"], "ok" if g["status"] == "PASS" else "err"), g["evidence"]] for g in res["gates"]]
        print(ui.table(["Gate", "Estado", "Evidencia"], g_rows))
        print(f"Summary: {ui.bar(res['passed'], max(1, len(res['gates'])), 14)} {res['passed']} passed, {res['failed']} failed")
    return 1 if (args.strict and not res["ok"]) else 0


def cmd_map(args: argparse.Namespace) -> int:
    project_root, _ = find_roots(args.workspace)
    out_p = Path(args.out).resolve() if args.out else None
    res = generate_codebase_map(project_root, out_p)
    print(f"Codebase map written -> {res['path']} ({res['lines']} lines, {res['files_indexed']} files indexed)")
    return 0


def cmd_budget(args: argparse.Namespace) -> int:
    project_root, harness_root = find_roots(args.workspace)
    res = compute_session_budget(project_root, harness_root)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(ui.header("Session FinOps Budget", f"routes={res['total_routes']} · high_tier={res['high_tier_pct']}% · events={res['latest_session_events']}", "FINOPS", "warn" if res["duplicate_plugin_active"] else "ok"))
        rc = res.get("route_counts") or {}
        tot_r = max(1, sum(rc.values()))
        b_rows = [[t, ui.bar(int(rc.get(t, 0)), tot_r, 14, "info"), str(rc.get(t, 0))] for t in ("T0", "T1_fast", "T1", "T2", "T3")]
        print(ui.table(["Tier", "Mezcla", "Rutas"], b_rows, right_cols={2}))
        print(ui.kv_box("Recomendaciones", [(f"#{i + 1}", rec) for i, rec in enumerate(res["recommendations"])], accent="info"))
    return 0


def cmd_dedup(args: argparse.Namespace) -> int:
    target = Path(args.target).resolve() if args.target else find_roots(None)[0]
    res = dedup_workspace(target, apply=bool(args.apply))
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif res.get("skipped_source_repo"):
        print(f"Skipped harness source repo ({target}); run --apply against consumer repos.")
    elif not res.get("global_plugin_present"):
        print("Global plugin not installed; install it before deduplicating local .agents/.")
        return 1
    else:
        act = "Removed" if args.apply else "Dry-run would remove"
        print(f"{act}: {res.get('removed') or res.get('redundant_dirs') or 'none'}")
    return 0 if res.get("ok") else 1


def cmd_sync_issues(args: argparse.Namespace) -> int:
    project_root, _ = find_roots(args.workspace)
    res = sync_tasks_to_issues(project_root, apply=bool(args.apply))
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        mode = "APPLY" if args.apply else "DRY-RUN"
        print(f"== Sync Issues [{mode}] project={res['project']} ({len(res['issues'])} pending tasks) ==")
        for it in res["issues"]:
            print(f"  {it['id']}: {it['cmd']}")
    return 0 if res.get("ok") else 1


def cmd_upgrade(args: argparse.Namespace) -> int:
    _, harness_root = find_roots(None)
    res = upgrade_target_repo(harness_root, Path(args.target), apply=bool(args.apply))
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        mode = "APPLY" if args.apply else "DRY-RUN"
        print(f"== Upgrade [{mode}] -> {res['target']} ({len(res['updated'])} files) ==")
        for f in res["updated"]:
            print(f"  update: {f}")
        for p in res["preserved"]:
            print(f"  keep:   {p}")
    return 0 if res.get("ok") else 1


def cmd_new_skill(args: argparse.Namespace) -> int:
    project_root, _ = find_roots(args.workspace)
    res = create_skill_scaffold(project_root, args.name, args.description or "", force=bool(args.force))
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif res.get("ok"):
        print(f"Skill created -> {res['path']} (validated={res['validated']})")
    else:
        print(f"ERROR: {res.get('error')}", file=sys.stderr)
    return 0 if res.get("ok") else 1


def cmd_new_agent(args: argparse.Namespace) -> int:
    project_root, _ = find_roots(args.workspace)
    tools = [t.strip() for t in (args.tools or "").split(",") if t.strip()] or None
    res = create_agent_scaffold(
        project_root,
        args.name,
        args.description or "",
        tier=args.tier,
        tools=tools,
        readonly=bool(args.readonly),
        force=bool(args.force),
    )
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif res.get("ok"):
        print(f"Agent created -> {res['path']} (tier={res['tier']}, model={res['model']}, validated={res['validated']})")
    else:
        print(f"ERROR: {res.get('error')}", file=sys.stderr)
    return 0 if res.get("ok") else 1


def cmd_report(args: argparse.Namespace) -> int:
    project_root, harness_root = find_roots(args.workspace)
    out_p = Path(args.out).resolve() if args.out else None
    res = generate_project_report(project_root, harness_root, out_p)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"Report written -> {res['path']} ({res['lines']} lines, gates {res['gates_passed']} PASS / {res['gates_failed']} FAIL)")
    return 0


def cmd_token_audit(args: argparse.Namespace) -> int:
    project_root, harness_root = find_roots(args.workspace)
    pdir = Path(args.plugins_dir).resolve() if getattr(args, "plugins_dir", None) else None
    res = audit_token_footprint(project_root, harness_root, plugins_dir=pdir)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(ui.header(f"IT Engine Lab v{HARNESS_VERSION} — Token Audit", res["workspace"], f"~{res['total_tokens_per_turn']} tok/turno", "warn" if res["potential_savings_tokens_per_turn"] > 0 else "ok"))
        t_rows = []
        for s in res["sources"]:
            if s["bytes"] == 0 and s["skills"] == 0:
                continue
            st_b = ui.badge("ON", "ok") if s["enabled"] else ui.badge("OFF", "dim")
            t_rows.append([st_b, s["name"], f"{s['bytes']} B", f"~{s['tokens']} tok", ui.bar(s["tokens"], max(1, res["total_tokens_per_turn"]), 10, "info")])
        print(ui.table(["Estado", "Fuente", "Tamano", "Tokens/Turno", "Peso"], t_rows, right_cols={2, 3}))
        bd = res.get("breakdown") or {}
        sp = bd.get("skill_abs_paths") or {}
        ms = bd.get("mcp_surface") or {}
        extra_kv = [
            ("Workspace / Plugins", f"~{res['workspace_tokens_per_turn']} / ~{res['plugins_tokens_per_turn']} tok"),
            ("Ahorro inmediato", f"~{res['potential_savings_tokens_per_turn']} tok/turno"),
        ]
        if sp:
            extra_kv.append(("Rutas abs. SKILL.md", f"{sp.get('workspace_bytes', 0)} B (~{sp.get('workspace_est_tokens', 0)} tok) + dup {sp.get('plugin_dup_bytes', 0)} B"))
        if ms:
            extra_kv.append((f"MCP ({ms.get('mode')})", f"{ms.get('tools_count', 0)} tools ({ms.get('handlers_internal', 0)} handlers) · {ms.get('schema_bytes', 0)} B (~{ms.get('schema_est_tokens', 0)} tok)"))
        if bd.get("estimated_true_total_tokens"):
            extra_kv.append(("Total real est. (~4B/t)", f"{bd.get('estimated_true_total_bytes', 0)} B (~{bd.get('estimated_true_total_tokens', 0)} tok)"))
        extra_kv.extend([(f"Rec #{i+1}", rec) for i, rec in enumerate(res["recommendations"])])
        print(ui.kv_box("Resumen & Recomendaciones", extra_kv, accent="gold"))
    return 0


def cmd_handoff(args: argparse.Namespace) -> int:
    project_root, harness_root = find_roots(args.workspace)
    out_p = Path(args.out).resolve() if args.out else None
    res = generate_handoff_snapshot(project_root, harness_root, out_p)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"Handoff written -> {res['path']} ({res['lines']} lines, ~{res['est_tokens']} tok)")
    return 0


def cmd_drift(args: argparse.Namespace) -> int:
    project_root, _ = find_roots(args.workspace)
    gdir = Path(args.global_plugin_dir).resolve() if getattr(args, "global_plugin_dir", None) else None
    res = fix_sync_drift(project_root, global_plugin_dir=gdir) if args.fix else check_sync_drift(project_root, global_plugin_dir=gdir)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        status = "SYNC OK (0 drift)" if res["ok"] else f"DRIFT DETECTED ({res['drift_count']})"
        print(ui.header(f"IT Engine Lab v{HARNESS_VERSION} — Drift Check", f"{res['workspace']} -> {status}", status, "ok" if res["ok"] else "err"))
        rows = [("Checked files", str(res["checked_files"])), ("local_plugin", str(res["local_plugin_version"] or "n/a")), ("global_plugin", str(res["global_plugin_version"] or "n/a"))]
        if res.get("synced"):
            rows.append(("Synced targets", ", ".join(res["synced"])))
        print(ui.kv_box("Integridad SHA-256", rows, accent="ok" if res["ok"] else "err"))
        if res["drifted"]:
            d_rows = [[d["scope"], d["path"], d["reason"]] for d in res["drifted"][:25]]
            print(ui.table(["Scope", "Path", "Motivo"], d_rows))
    return 0 if res["ok"] else 1


def cmd_projects(args: argparse.Namespace) -> int:
    project_root, _ = find_roots(args.workspace)
    proj_dir = project_root / "harness" / "specs" / "projects"
    prog_path = project_root / "harness" / "state" / "PROGRESS.md"
    from office_data import parse_progress  # noqa: E402

    prog, _ = parse_progress(prog_path)
    active_slug = str(prog.get("slug") or prog.get("project") or "none").strip()

    if args.switch:
        target_slug = args.switch.strip()
        if not (proj_dir / target_slug).is_dir():
            err = {"ok": False, "error": f"Project slug not found: {target_slug}"}
            print(json.dumps(err) if args.json else f"ERROR: {err['error']}", file=sys.stderr)
            return 1
        _update_progress_frontmatter(prog_path, target_slug, f"Switched active project to {target_slug}", reset_gates=False)
        active_slug = target_slug

    items: list[dict[str, Any]] = []
    if proj_dir.is_dir():
        for pd in sorted(p for p in proj_dir.iterdir() if p.is_dir()):
            items.append(
                {
                    "slug": pd.name,
                    "active": pd.name == active_slug,
                    "spec": (pd / "spec.md").is_file(),
                    "plan": (pd / "plan.md").is_file(),
                    "tasks": (pd / "tasks.md").is_file(),
                    "credentials": (pd / "credentials.md").is_file(),
                }
            )
    payload = {"ok": True, "workspace": str(project_root), "active": active_slug, "count": len(items), "projects": items}
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(ui.header(f"IT Engine Lab v{HARNESS_VERSION} — SDD Projects ({len(items)})", f"{project_root} · active={active_slug}", active_slug, "info"))
        p_rows = [[ui.badge("ACTIVE", "ok") if it["active"] else "", it["slug"], " ".join(k for k in ("spec", "plan", "tasks", "credentials") if it[k]) or "empty"] for it in items]
        if p_rows:
            print(ui.table(["Estado", "Slug", "Artefactos"], p_rows))
    return 0


def cmd_replay(args: argparse.Namespace) -> int:
    project_root, _ = find_roots(args.workspace)
    rep = build_session_replay(project_root, limit=max(1, int(args.limit or 25)))
    if args.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        usd = rep["finops_usd"]
        print(ui.header(f"IT Engine Lab v{HARNESS_VERSION} — Session Replay ({rep['count']} eventos)", rep["workspace"], f"-{usd['routing_saved_pct']}% USD", "ok"))
        print(ui.kv_box("FinOps USD", [("Estimado actual", f"${usd['est_actual_usd']:.4f} vs all-Carbon ${usd['est_all_carbon_usd']:.4f}"), ("Ahorro estimado", f"~${usd['est_saved_usd']:.4f} ({usd['routing_saved_pct']}%) · exec-test ~{usd['exec_test_saved_tokens']} tok")], accent="ok"))
        r_rows = []
        for ev in rep["events"]:
            extra = f"[{ev['decision']}]" if ev["decision"] else (f"[saved ~{ev['saved_tokens']} tok]" if ev["saved_tokens"] else "")
            r_rows.append([ev["ts"][11:19] or "--:--:--", ev["event"], ev["tier"], ev["agent"], f"{ev['summary']} {extra}".strip()])
        if r_rows:
            print(ui.table(["Hora", "Evento", "Tier", "Agente", "Resumen"], r_rows))
    return 0


def cmd_audit(args: argparse.Namespace) -> int:
    project_root, harness_root = find_roots(args.root or args.workspace)
    rep = run_harness_audit(project_root, harness_root)
    if args.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        print(format_audit_markdown(rep))
    return 0


def cmd_mode(args: argparse.Namespace) -> int:
    project_root, _ = find_roots(args.workspace)
    if args.value:
        res = set_work_mode(project_root, args.value)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        elif res.get("ok"):
            print(f"Work mode set -> {res['mode']}" + (f" ({res['directive']})" if res.get("directive") else ""))
        else:
            print(f"ERROR: {res.get('error')}", file=sys.stderr)
        return 0 if res.get("ok") else 1
    cur = get_work_mode(project_root)
    payload = {"ok": True, "mode": cur, "workspace": str(project_root)}
    print(json.dumps(payload, ensure_ascii=False, indent=2) if args.json else f"Active work mode: {cur}")
    return 0


def cmd_hook_profile(args: argparse.Namespace) -> int:
    project_root, _ = find_roots(args.workspace)
    if args.value:
        res = set_hook_profile(project_root, args.value)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        elif res.get("ok"):
            print(f"Hook profile set -> {res['profile']} ({res['path']})")
        else:
            print(f"ERROR: {res.get('error')}", file=sys.stderr)
        return 0 if res.get("ok") else 1
    cur = get_hook_profile(project_root)
    payload = {"ok": True, "profile": cur, "workspace": str(project_root)}
    print(json.dumps(payload, ensure_ascii=False, indent=2) if args.json else f"Active hook profile: {cur}")
    return 0


def cmd_hookify(args: argparse.Namespace) -> int:
    project_root, _ = find_roots(args.workspace)
    if args.action_cmd == "add":
        res = scaffold_hookify_rule(project_root, args.name, args.event, args.rule_action, args.pattern, args.msg or "")
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        elif res.get("ok"):
            print(f"Hookify rule written -> {res['path']} ({res['event']}/{res['action']})")
        else:
            print(f"ERROR: {res.get('error')}", file=sys.stderr)
        return 0 if res.get("ok") else 1
    rules = [{k: v for k, v in r.items() if k != "regex"} for r in load_hookify_rules(project_root)]
    if args.json:
        print(json.dumps({"ok": True, "count": len(rules), "rules": rules}, ensure_ascii=False, indent=2))
    else:
        print(f"# IT Engine Lab Hookify Rules ({len(rules)}) @ {project_root}")
        for r in rules:
            print(f"  - [{r['event']}/{r['action']}] {r['name']}: pattern={r['pattern']}")
    return 0


def cmd_instinct(args: argparse.Namespace) -> int:
    project_root, _ = find_roots(args.workspace)
    gdir = Path(args.global_dir).resolve() if getattr(args, "global_dir", None) else None
    act = args.inst_cmd
    res: dict[str, Any]
    if act == "status":
        items = list_instincts(project_root, global_dir=gdir)
        res = {"ok": True, "count": len(items), "instincts": items}
    elif act == "add":
        res = add_instinct(
            project_root, args.id, args.trigger or "", args.action_txt or "",
            domain=args.domain or "general", confidence=float(args.confidence), scope=args.scope, global_dir=gdir,
        )
    elif act == "reinforce":
        res = reinforce_instinct(project_root, args.id, delta=float(args.delta), note=args.note or "", global_dir=gdir)
    elif act == "promote":
        res = promote_instinct(project_root, args.id, force=bool(args.force), global_dir=gdir)
    elif act == "export":
        out_p = Path(args.out).resolve() if args.out else None
        res = export_instincts(project_root, out_path=out_p, global_dir=gdir)
    elif act == "import":
        res = import_instincts(project_root, Path(args.src), scope=args.scope, global_dir=gdir)
    else:
        res = evolve_instincts(project_root, min_cluster=int(args.min_cluster), write_drafts=bool(args.apply), global_dir=gdir)

    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif not res.get("ok"):
        print(f"ERROR: {res.get('error')}", file=sys.stderr)
    elif act == "status":
        print(ui.header(f"IT Engine Lab Instincts ({res['count']})", str(project_root), f"{res['count']} reglas", "info"))
        i_rows = [[ui.badge(it["scope"], "ok" if it["scope"] == "global" else "info"), f"{it['confidence']:.2f}", ui.bar(it["confidence"], 0.9, 8), it["domain"], it["id"], it["action"][:55]] for it in res["instincts"]]
        if i_rows:
            print(ui.table(["Scope", "Conf", "Nivel", "Dominio", "ID", "Accion"], i_rows))
    elif act == "evolve":
        print(ui.header("Instinct Evolve", f"{res['eligible_instincts']} high-conf instincts -> {len(res['proposals'])} cluster(s)", f"{len(res['proposals'])} clusters", "ok"))
        for pr in res["proposals"]:
            print(f"  - domain={pr['domain']} ({pr['count']}): {', '.join(pr['instinct_ids'])}")
    else:
        print(json.dumps(res, ensure_ascii=False))
    return 0 if res.get("ok") else 1


def cmd_checkpoint(args: argparse.Namespace) -> int:
    project_root, harness_root = find_roots(args.workspace)
    act = args.cp_cmd
    if act == "create":
        res = create_checkpoint(project_root, harness_root, args.name)
    elif act == "verify":
        res = verify_checkpoint(project_root, harness_root, args.name)
    else:
        cps = list_checkpoints(project_root)
        res = {"ok": True, "count": len(cps), "checkpoints": cps}
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif not res.get("ok"):
        print(f"ERROR: {res.get('error')}", file=sys.stderr)
    elif act == "list":
        print(ui.header(f"Checkpoints ({res['count']})", str(project_root), f"{res['count']}", "info"))
        c_rows = [[cp["name"], cp["sha"], f"{cp['gates_passed']}/{cp['gates_total']}", cp["ts"]] for cp in res["checkpoints"]]
        if c_rows:
            print(ui.table(["Nombre", "SHA", "Gates", "Fecha"], c_rows))
    elif act == "verify":
        cp = res["checkpoint"]
        print(f"Checkpoint '{cp['name']}' ({cp['sha']} -> {res['current_sha']}): files_changed={len(res['files_changed'])} dirty={res['dirty_count']} gates_delta={res['gates_delta']:+d}")
    else:
        cp = res["checkpoint"]
        print(f"Checkpoint created -> {cp['name']} (sha={cp['sha']}, gates={cp['gates_passed']}/{cp['gates_total']})")
    return 0 if res.get("ok") else 1


def cmd_orchestrate(args: argparse.Namespace) -> int:
    from harness_orchestrator import (  # noqa: E402
        build_default_plan,
        get_session,
        inspect_session,
        list_sessions,
        run_orchestration,
    )

    project_root, _ = find_roots(args.workspace)
    act = args.orch_cmd
    prov_list = [p.strip() for p in str(getattr(args, "providers", "") or "").split(",") if p.strip()] or None
    agent_map: dict[str, str] | None = None
    raw_amap = str(getattr(args, "agent_map", "") or "").strip()
    if raw_amap:
        agent_map = {}
        for pair in raw_amap.split(","):
            if "=" in pair:
                k, v = pair.split("=", 1)
                if k.strip() and v.strip():
                    agent_map[k.strip()] = v.strip()

    if act == "plan":
        obj = " ".join(args.objective or []).strip()
        rep = build_default_plan(
            obj,
            project_id=args.project or "",
            provider_overrides=prov_list,
            include_security=not bool(getattr(args, "no_security", False)),
        )
        if args.json:
            print(json.dumps(rep, ensure_ascii=False, indent=2))
            return 0 if rep.get("ok") else 1
        if not rep.get("ok"):
            print(f"ERROR: {rep.get('error') or rep.get('validation')}", file=sys.stderr)
            return 1
        print(ui.header(f"IT Engine Lab v{HARNESS_VERSION} — Orchestration DAG Plan", rep["objective"][:80], f"{len(rep['tasks'])} tasks", "info"))
        rows = [[t["id"], t["agent"], t["tier"], ",".join(t["depends_on"]) or "-", ",".join(t["providers"][:3])] for t in rep["tasks"]]
        print(ui.table(["Task", "Agent", "Tier", "Depends On", "Providers"], rows))
        return 0

    if act == "run":
        obj = " ".join(args.objective or []).strip()
        rep = run_orchestration(
            project_root,
            obj,
            project_id=args.project or "",
            dry_run=bool(getattr(args, "dry_run", False)),
            allow_writes=bool(getattr(args, "allow_writes", False)),
            persist_memory=bool(getattr(args, "persist_memory", False)),
            provider_overrides=prov_list,
            include_security=not bool(getattr(args, "no_security", False)),
            max_workers=int(getattr(args, "max_workers", 3)),
            max_tokens=int(getattr(args, "max_tokens", 512)),
            timeout_s=float(getattr(args, "timeout", 15.0)),
            backend=str(getattr(args, "backend", "http") or "http"),
            agent_backend_map=agent_map,
            task_retries=int(getattr(args, "task_retries", 0)),
            resume_session_id=str(getattr(args, "resume", "") or ""),
        )
        if args.json:
            print(json.dumps(rep, ensure_ascii=False, indent=2))
            return 0 if rep.get("ok") else 1
        badge_k = "ok" if rep.get("ok") else ("warn" if rep.get("status") in ("partial", "awaiting_approval") else "err")
        print(ui.header(f"IT Engine Lab v{HARNESS_VERSION} — Orchestration {rep.get('session_id', '-')}", rep.get("status", "failed").upper(), f"{rep.get('waves', 0)} waves", badge_k))
        t_rows = [[t["id"], t["agent"], t["status"], t.get("provider") or "-", "yes" if t.get("fallback_used") else "no"] for t in (rep.get("tasks") or [])]
        if t_rows:
            print(ui.table(["Task", "Agent", "Status", "Provider", "Fallback"], t_rows))
        print(ui.dim(f"messages={len(rep.get('messages') or [])} tool_calls={len(rep.get('tool_calls') or [])} mem_reads={rep.get('memory_reads', 0)} mem_writes={rep.get('memory_writes', 0)} secrets_exposed={rep.get('secrets_exposed')}"))
        return 0 if rep.get("ok") else 1

    if act == "list":
        rows = list_sessions(project_root, limit=int(getattr(args, "limit", 25)))
        if args.json:
            print(json.dumps({"ok": True, "count": len(rows), "sessions": rows}, ensure_ascii=False, indent=2))
            return 0
        if not rows:
            print("No orchestration sessions recorded.")
            return 0
        print(ui.table(
            ["Session ID", "Project", "Status", "Tasks", "Waves", "Providers"],
            [[r["session_id"], r["project_id"], r["status"], f"{r['completed_count']}/{r['task_count']}", str(r["waves"]), ",".join(r["providers_used"]) or "-"] for r in rows],
            title=f"Orchestration Sessions ({len(rows)})",
        ))
        return 0

    if act == "show":
        sid = " ".join(args.objective or []).strip()
        sess = get_session(project_root, sid)
        if sess is None:
            err = {"ok": False, "error": f"Session not found: {sid}"}
            print(json.dumps(err) if args.json else f"ERROR: {err['error']}", file=sys.stderr)
            return 1
        if args.json:
            print(json.dumps({"ok": True, "session": sess}, ensure_ascii=False, indent=2))
            return 0
        print(ui.kv_box(
            sess["session_id"],
            [
                ("PROJECT", str(sess.get("project_id", ""))),
                ("STATUS", str(sess.get("status", ""))),
                ("OBJECTIVE", str(sess.get("objective", ""))[:120]),
                ("EVENTS", str(sess.get("event_count", 0))),
                ("PROVIDERS", ", ".join(sess.get("providers_used") or []) or "-"),
            ],
            accent="ok" if sess.get("status") == "completed" else "warn",
        ))
        return 0

    if act == "inspect":
        sid = " ".join(args.objective or []).strip()
        diag = inspect_session(project_root, sid)
        if diag is None:
            err = {"ok": False, "error": f"Session not found: {sid}"}
            print(json.dumps(err) if args.json else f"ERROR: {err['error']}", file=sys.stderr)
            return 1
        if args.json:
            print(json.dumps({"ok": True, "diagnostics": diag}, ensure_ascii=False, indent=2))
            return 0
        print(ui.kv_box(
            f"Inspect · {diag['session_id']}",
            [
                ("STATUS", str(diag["status"])),
                ("TASKS", str(len(diag["tasks"]))),
                ("FILES CHANGED", ", ".join(diag["files_changed"][:8]) or "-"),
                ("CONFLICTS", str(len(diag["conflicts"]))),
                ("INJECTION WARNS", str(len(diag["injection_warnings"]))),
                ("ERRORS", str(len(diag["errors"]))),
                ("COST USD", str(diag["total_cost_usd"]) if diag["total_cost_usd"] is not None else "n/a"),
            ],
            accent="ok" if not diag["errors"] and not diag["conflicts"] else "warn",
        ))
        return 0

    if act == "workflow":
        obj = " ".join(args.objective or []).strip()
        from harness_orchestrator import run_adaptive_workflow  # noqa: E402

        wf_ovr: dict[str, Any] = {}
        if getattr(args, "mode", ""):
            wf_ovr["mode"] = args.mode
        if getattr(args, "strategy", ""):
            wf_ovr["routing_strategy"] = args.strategy
        if getattr(args, "primary_provider", ""):
            wf_ovr["primary_provider"] = args.primary_provider
        rep = run_adaptive_workflow(
            project_root,
            obj,
            project_id=args.project or "",
            workflow_overrides=wf_ovr or None,
            dry_run=bool(getattr(args, "dry_run", False)),
            allow_writes=bool(getattr(args, "allow_writes", False)),
            persist_memory=bool(getattr(args, "persist_memory", False)),
            timeout_s=float(getattr(args, "timeout", 15.0)),
            task_retries=int(getattr(args, "task_retries", 0)),
            resume_session_id=str(getattr(args, "resume", "") or ""),
        )
        if args.json:
            print(json.dumps(rep, ensure_ascii=False, indent=2))
            return 0 if rep.get("ok") else 1
        print(ui.kv_box(
            f"Adaptive Workflow · {rep.get('mode', '-')}/{rep.get('strategy', '-')}",
            [
                ("STATUS", str(rep.get("status", "failed"))),
                ("SESSION", str(rep.get("session_id", "-"))),
                ("STAGES", " -> ".join(rep.get("stages") or [])),
                ("PROVIDERS", ", ".join(rep.get("providers_used") or []) or "-"),
                ("ERROR", str(rep.get("error") or "-")),
            ],
            accent="ok" if rep.get("ok") else "warn",
        ))
        return 0 if rep.get("ok") else 1

    print(f"ERROR: unknown orchestrate action '{act}'", file=sys.stderr)
    return 1


def cmd_config(args: argparse.Namespace) -> int:
    from harness_universal_config import (  # noqa: E402
        diagnose_ecosystem,
        load_universal_config,
        route_adaptive,
        update_universal_config,
    )

    project_root, _ = find_roots(args.workspace)
    act = args.cfg_cmd
    if act == "show":
        rep = load_universal_config(project_root)
        if args.json:
            print(json.dumps(rep, ensure_ascii=False, indent=2))
            return 0
        cfg = rep["config"]
        print(ui.kv_box(
            f"Universal Config (v{HARNESS_VERSION})",
            [
                ("MODE", str(cfg["mode"])),
                ("STRATEGY", str(cfg["routing_strategy"])),
                ("PRIMARY PROVIDER", str(cfg["primary_provider"] or "-")),
                ("PRIMARY AGENT", str(cfg["primary_agent"] or "-")),
                ("LOCAL ONLY", str((cfg.get("privacy") or {}).get("local_only", False))),
                ("SOURCES", json.dumps(rep["sources"])),
            ],
            accent="info",
        ))
        return 0
    if act == "set":
        key = str(args.key or "").strip()
        raw_val = str(args.value or "").strip()
        if not key:
            print("ERROR: key is required", file=sys.stderr)
            return 1
        try:
            parsed_val: Any = json.loads(raw_val)
        except Exception:
            parsed_val = raw_val
        parts = key.split(".")
        upd: dict[str, Any] = {}
        cur = upd
        for p in parts[:-1]:
            cur[p] = {}
            cur = cur[p]
        cur[parts[-1]] = parsed_val
        rep = update_universal_config(project_root, upd, scope=args.scope or "project")
        print(json.dumps(rep, ensure_ascii=False, indent=2) if args.json else (f"Updated {key} -> {rep.get('path')}" if rep.get("ok") else f"ERROR: {rep.get('error')}"))
        return 0 if rep.get("ok") else 1
    if act == "diagnose":
        rep = diagnose_ecosystem(project_root, probe_local=bool(getattr(args, "probe_local", False)))
        if args.json:
            print(json.dumps(rep, ensure_ascii=False, indent=2))
            return 0
        print(ui.kv_box(
            f"Ecosystem Diagnostics (v{HARNESS_VERSION})",
            [
                ("RECOMMENDED MODE", str(rep["recommended_mode"])),
                ("AVAILABLE PROVIDERS", ", ".join(rep["available_providers"]) or "none"),
                ("AVAILABLE AGENTS", ", ".join(rep["available_agents"]) or "none"),
                ("STATE COUNTS", json.dumps(rep["state_counts"])),
                ("NEXT", "; ".join(rep["next_steps"])),
            ],
            accent="ok" if rep["recommended_mode"] != "unconfigured" else "warn",
        ))
        return 0
    if act == "route":
        loaded = load_universal_config(project_root)
        cfg = loaded["config"]
        if getattr(args, "strategy", ""):
            cfg["routing_strategy"] = args.strategy
        diag = diagnose_ecosystem(project_root, config=cfg)
        caps = [c.strip() for c in str(getattr(args, "caps", "") or "").split(",") if c.strip()] or ["text"]
        rep = route_adaptive({"agent": args.role or "coding", "required_capabilities": caps}, config=cfg, catalog_or_diag=diag)
        if args.json:
            print(json.dumps(rep, ensure_ascii=False, indent=2))
            return 0 if rep.get("ok") else 1
        print(rep["explanation"])
        return 0 if rep.get("ok") else 1
    return 1


def cmd_benchmark(args: argparse.Namespace) -> int:
    from harness_benchmarks import run_equivalence_benchmark  # noqa: E402

    project_root, _ = find_roots(args.workspace)
    obj = " ".join(args.objective or []).strip()
    targets = [t.strip() for t in str(args.targets or "").split(",") if t.strip()]
    rep = run_equivalence_benchmark(project_root, obj, targets, dry_run=bool(getattr(args, "dry_run", False)))
    if args.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
        return 0 if rep.get("ok") else 1
    if not rep.get("ok"):
        print(f"ERROR: {rep.get('error')}", file=sys.stderr)
        return 1
    print(ui.header(f"IT Engine Lab v{HARNESS_VERSION} — Equivalence Benchmark", f"kind={rep['execution_kind']} · eq={rep['structural_equivalence']}", "BENCH", "info"))
    rows = [[r["target"], r["status"], f"{r['measured']['stages_completed']}/{r['measured']['stages_total']}", f"{r['measured']['duration_ms']}ms", r["measured"]["output_fingerprint"]] for r in rep["results"]]
    print(ui.table(["Target", "Status", "Stages", "Latency", "Output FP"], rows))
    print(ui.dim(f"winner_declaration={rep['winner_declaration']}"))
    return 0


def cmd_v9(args: argparse.Namespace) -> int:
    from v9_core import EngineeringControlCenter  # noqa: E402
    from v9_verifier import run_static_checks  # noqa: E402

    project_root, _ = find_roots(args.workspace)
    sd = Path(args.state_dir).resolve() if getattr(args, "state_dir", "") else None
    cc = EngineeringControlCenter(project_root, state_dir=sd)
    act = args.v9_cmd
    target = " ".join(args.target or []).strip()

    if act == "status":
        rep: dict[str, Any] = cc.status()
    elif act == "plan":
        rep = cc.plan_objective(target or "Verify repository health")
    elif act == "context":
        rep = cc.intel.retrieve_relevant_context(target or "office security", max_chars=int(args.max_chars))
    elif act == "impact":
        rep = cc.intel.impact_analysis(target or "scripts/harness_meta.py")
    elif act == "cycles":
        rep = cc.intel.detect_ast_cycles()
    elif act == "route":
        rep = cc.router.select(
            task_kind=target or "analysis",
            complexity=int(args.complexity),
            deterministic_capable=bool(args.deterministic),
            local_only=bool(args.local_only),
        ).to_dict()
    elif act == "memory":
        rep = cc.memory.export_json()
    elif act == "verify":
        files = [target] if target else [str(p.relative_to(project_root).as_posix()) for p in sorted((project_root / "scripts").glob("v9_*.py"))]
        rep = run_static_checks(project_root, files)
    elif act == "audit":
        rep = {"ok": True, "entries": cc.policy.read_audit_tail(limit=50)}
    elif act == "costs":
        rep = cc.cost_summary()
    else:
        return 1

    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return 0 if rep.get("ok", True) else 1


def cmd_agents(args: argparse.Namespace) -> int:
    from harness_agent_runtime import (  # noqa: E402
        detect_all_external_agents,
        run_external_agent,
        select_execution_route,
    )

    project_root, _ = find_roots(args.workspace)
    act = args.ag_cmd
    if act == "detect":
        rep = detect_all_external_agents(project_root=project_root, probe_version=not bool(getattr(args, "no_probe", False)))
        if args.json:
            print(json.dumps(rep, ensure_ascii=False, indent=2))
            return 0
        print(ui.header(f"IT Engine Lab v{HARNESS_VERSION} — External Agents", f"{rep['installed_count']}/{rep['count']} installed · {rep['headless_ready_count']} headless-ready", "AGENTS", "info"))
        rows = [[a["agent_id"], "YES" if a["installed"] else "no", a["version"] or "-", a["execution_mode"], a["auth_status"], "ready" if a["headless_ready"] else "no"] for a in rep["agents"]]
        print(ui.table(["Agent", "Installed", "Version", "Mode", "Auth", "Headless"], rows))
        return 0
    if act == "route":
        pref_a = [x.strip() for x in str(getattr(args, "prefer_agents", "") or "").split(",") if x.strip()] or None
        pref_p = [x.strip() for x in str(getattr(args, "prefer_providers", "") or "").split(",") if x.strip()] or None
        caps = [x.strip() for x in str(getattr(args, "caps", "") or "").split(",") if x.strip()] or None
        rep = select_execution_route(
            args.role or "coding",
            capabilities=caps,
            prefer_backend=args.prefer_backend or "auto",
            preferred_agents=pref_a,
            preferred_providers=pref_p,
            max_tier=args.max_tier or "T3",
            allow_writes=bool(getattr(args, "allow_writes", False)),
            project_root=project_root,
        )
        if args.json:
            print(json.dumps(rep, ensure_ascii=False, indent=2))
            return 0 if rep.get("ok") else 1
        sel = rep.get("selected") or {}
        print(ui.kv_box(
            f"Hybrid Route · {rep['role']}",
            [
                ("SELECTED", f"{sel.get('backend', 'none')}:{sel.get('id', '-')}" if sel else "none"),
                ("CLI READY", str(rep["cli_agents_ready"])),
                ("HTTP READY", str(rep["http_providers_ready"])),
                ("REASON", "; ".join(rep.get("reasons") or [])),
            ],
            accent="ok" if rep.get("ok") else "warn",
        ))
        return 0 if rep.get("ok") else 1
    if act == "run":
        prompt_txt = " ".join(args.prompt or []).strip()
        rep = run_external_agent(
            args.agent_id or "",
            prompt_txt,
            project_root,
            allow_writes=bool(getattr(args, "allow_writes", False)),
            timeout_s=float(getattr(args, "timeout", 60.0)),
            max_retries=int(getattr(args, "max_retries", 0)),
        )
        if args.json:
            print(json.dumps(rep, ensure_ascii=False, indent=2))
            return 0 if rep.get("ok") else 1
        if rep.get("ok"):
            print(rep.get("text") or "")
            return 0
        print(f"ERROR ({rep.get('error_code')}): {rep.get('error')}", file=sys.stderr)
        return 1
    print(f"ERROR: unknown agents action '{act}'", file=sys.stderr)
    return 1


def main(argv: list[str] | None = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    filtered_argv: list[str] = []
    for tok in raw_argv:
        if tok == "--no-color":
            ui.set_color_override(False)
        elif tok == "--color":
            ui.set_color_override(True)
        else:
            filtered_argv.append(tok)
    parser = argparse.ArgumentParser(description=f"IT Engine Lab Universal Multi-IDE & CLI Tool (v{HARNESS_VERSION}) [--color|--no-color]")
    sub = parser.add_subparsers(dest="subcmd", required=True)

    p_wizard = sub.add_parser("wizard", help="Interactive beginner-friendly Spanish menu")
    p_wizard.add_argument("--workspace", help="Workspace directory")
    p_wizard.add_argument("--show-menu", action="store_true", help="Print menu and exit without prompting")
    p_wizard.set_defaults(func=cmd_wizard)

    p_models = sub.add_parser("models", help="List Gemini 4 model tiers and multi-runtime mappings")
    p_models.add_argument("--detect", action="store_true", help="Detect local AI runtimes and live Antigravity model/token telemetry")
    p_models.add_argument("--sync-detected", action="store_true", help="Preview (or write with --apply) .harness-models.json from detected CLIs")
    p_models.add_argument("--apply", action="store_true", help="Write .harness-models.json when using --sync-detected")
    p_models.add_argument("--workspace", help="Workspace directory")
    p_models.add_argument("--json", action="store_true", help="Emit JSON output")
    p_models.set_defaults(func=cmd_models)

    p_eco = sub.add_parser("eco", help="Ultra-Eco v4 token audit, reversible pruning, auto-profile & baseline compare")
    p_eco.add_argument("--detect", action="store_true", help="Audit footprint and detect optimal stack profile")
    p_eco.add_argument("--plan", action="store_true", help="Show copy-ready token savings plan (nano, auto, agy plugin disable)")
    p_eco.add_argument("--bench", action="store_true", help="Show measured session savings benchmark (tokens, logs, FinOps USD & cache hit pct)")
    p_eco.add_argument("--profile-auto", action="store_true", help="Propose (or write with --apply) minimal .harness-profile.json")
    p_eco.add_argument("--prune", action="store_true", help="Reversibly archive non-profile skills/agents into .agents/*.archived/")
    p_eco.add_argument("--restore", action="store_true", help="Restore archived skills/agents from .agents/*.archived/")
    p_eco.add_argument("--force-source", action="store_true", help="Allow pruning inside source repo (for testing only)")
    p_eco.add_argument("--save-baseline", default="", help="Save reproducible Eco snapshot JSON to path")
    p_eco.add_argument("--compare", default="", help="Compare current Eco snapshot against immutable baseline JSON")
    p_eco.add_argument("--pause-duplicate", action="store_true", help="With --apply, pause duplicate global it-engine-lab plugin")
    p_eco.add_argument("--apply", action="store_true", help="Apply requested safe optimizations")
    p_eco.add_argument("--workspace", help="Workspace directory")
    p_eco.add_argument("--json", action="store_true", help="Emit JSON output")
    p_eco.set_defaults(func=cmd_eco)

    p_route = sub.add_parser("route", help="Route a task description to Gemini 4 Hydrogen/Helium/Neon/Carbon")
    p_route.add_argument("description", nargs="*", help="Task or prompt description")
    p_route.add_argument("--type", default="", help="Task type (docs, research, implementation, architecture, security-review...)")
    p_route.add_argument("--size", default="M", choices=["S", "M", "L", "s", "m", "l"], help="Task size")
    p_route.add_argument("--phase", type=int, default=5, help="Protocol phase 0..7")
    p_route.add_argument("--criticality", default="medium", choices=["low", "medium", "high", "critical"])
    p_route.add_argument(
        "--runtime",
        default="antigravity",
        choices=["gemini4", "antigravity", "gemini-cli", "vscode", "claude", "codex"],
    )
    p_route.add_argument("--explain", action="store_true", help="Router 2.0 structured explanation (intents, negations & risk)")
    p_route.add_argument("--json", action="store_true", help="Emit JSON output")
    p_route.set_defaults(func=cmd_route)

    p_guard = sub.add_parser("guard", help="Check a command against the 108 guardrail rules")
    p_guard.add_argument("--workspace", help="Workspace directory")
    p_guard.add_argument("command", nargs="+", help="Shell command string to evaluate")
    p_guard.set_defaults(func=cmd_guard)

    p_status = sub.add_parser("status", help="Show active project phase, metrics, and guardrail counts")
    p_status.add_argument("--workspace", help="Workspace directory")
    p_status.set_defaults(func=cmd_status)

    p_health = sub.add_parser("health", help="Show live hook heartbeat, pointer sync, and Gemini 4 model/effort changes")
    p_health.add_argument("--workspace", help="Workspace directory")
    p_health.add_argument("--json", action="store_true", help="Emit JSON output")
    p_health.set_defaults(func=cmd_health)

    p_start = sub.add_parser("start", help="Zero-token SDD project bootstrap in harness/specs/projects/<slug>/")
    p_start.add_argument("slug", help="Project slug (e.g. billing-api)")
    p_start.add_argument("brief", nargs="*", help="Short project description")
    p_start.add_argument("--template", default="default", choices=["default", "api", "web", "data", "iac", "saas", "gtm-launch", "enterprise-app"], help="Domain or enterprise starter template")
    p_start.add_argument("--workspace", help="Workspace directory")
    p_start.add_argument("--force", action="store_true", help="Overwrite existing template files")
    p_start.add_argument("--resume", action="store_true", help="Keep existing G1..G7 gate statuses when resuming the same slug")
    p_start.set_defaults(func=cmd_start)

    p_reset = sub.add_parser("reset", help="Reset /protocol PROGRESS.md to Phase 1 (G1..G7 pending) or idle")
    p_reset.add_argument("--slug", help="Optional project slug to reset to Phase 1")
    p_reset.add_argument("--idle", action="store_true", help="Set protocol state back to idle (no active project)")
    p_reset.add_argument("--workspace", help="Workspace directory")
    p_reset.set_defaults(func=cmd_reset)

    p_cost = sub.add_parser("cost-report", help="Show Gemini 4 FinOps mix and test-log context savings")
    p_cost.add_argument("--workspace", help="Workspace directory")
    p_cost.add_argument("--json", action="store_true", help="Emit JSON output")
    p_cost.set_defaults(func=cmd_cost_report)

    p_hooks = sub.add_parser("install-git-hooks", help="Install pure-Python pre-commit secret guard in .git/hooks")
    p_hooks.add_argument("--workspace", help="Git repository directory")
    p_hooks.set_defaults(func=cmd_install_git_hooks)

    p_office = sub.add_parser("office", help="Render or live-serve 3D Virtual Office HTML")
    p_office.add_argument("--workspace", help="Workspace directory")
    p_office.add_argument("--out", help="Output HTML path (default: <workspace>/office_rendered.html)")
    p_office.add_argument("--compact", action="store_true", help="Compact output")
    p_office.add_argument("--open", action="store_true", help="Open rendered HTML or live URL in browser")
    p_office.add_argument("--serve", action="store_true", help="Serve live HTTP + /api/state server")
    p_office.add_argument("--port", type=int, default=8765, help="HTTP port for --serve (default: 8765)")
    p_office.set_defaults(func=cmd_office)

    p_gate = sub.add_parser("gate", help="Automated evidence check across G1..G7")
    p_gate.add_argument("action", choices=["check"], help="Gate action")
    p_gate.add_argument("--gate", default="all", help="Specific gate (G1..G7) or all")
    p_gate.add_argument("--strict", action="store_true", help="Exit 1 if any checked gate fails")
    p_gate.add_argument("--workspace", help="Workspace directory")
    p_gate.add_argument("--json", action="store_true", help="Emit JSON output")
    p_gate.set_defaults(func=cmd_gate)

    p_map = sub.add_parser("map", help="Generate compact CODEBASE-MAP.md index (<=110 lines)")
    p_map.add_argument("--workspace", help="Workspace directory")
    p_map.add_argument("--out", help="Output Markdown path")
    p_map.set_defaults(func=cmd_map)

    p_budget = sub.add_parser("budget", help="Analyze session FinOps routing mix & /compact budget")
    p_budget.add_argument("--workspace", help="Workspace directory")
    p_budget.add_argument("--json", action="store_true", help="Emit JSON output")
    p_budget.set_defaults(func=cmd_budget)

    p_dedup = sub.add_parser("dedup", help="Remove duplicate local .agents/skills & agents when global plugin is active")
    p_dedup.add_argument("--target", help="Target repository directory")
    p_dedup.add_argument("--apply", action="store_true", help="Apply removal (default dry-run)")
    p_dedup.add_argument("--json", action="store_true", help="Emit JSON output")
    p_dedup.set_defaults(func=cmd_dedup)

    p_sync = sub.add_parser("sync-issues", help="Plan or sync tasks.md pending tasks to GitHub Issues via gh")
    p_sync.add_argument("--workspace", help="Workspace directory")
    p_sync.add_argument("--apply", action="store_true", help="Execute gh issue create (default dry-run)")
    p_sync.add_argument("--json", action="store_true", help="Emit JSON output")
    p_sync.set_defaults(func=cmd_sync_issues)

    p_upg = sub.add_parser("upgrade", help="Upgrade harness scripts/rules in a target repo preserving user specs & state")
    p_upg.add_argument("target", help="Target repository directory")
    p_upg.add_argument("--apply", action="store_true", help="Copy updated files (default dry-run)")
    p_upg.add_argument("--json", action="store_true", help="Emit JSON output")
    p_upg.set_defaults(func=cmd_upgrade)

    p_ns = sub.add_parser("new-skill", help="Scaffold a validate.py-compliant skill in .agents/skills/<name>/SKILL.md")
    p_ns.add_argument("name", help="Skill name in kebab-case (e.g. role-rust-expert)")
    p_ns.add_argument("--description", default="", help="Skill description (<= 1024 chars)")
    p_ns.add_argument("--workspace", help="Workspace directory")
    p_ns.add_argument("--force", action="store_true", help="Overwrite existing SKILL.md")
    p_ns.add_argument("--json", action="store_true", help="Emit JSON output")
    p_ns.set_defaults(func=cmd_new_skill)

    p_na = sub.add_parser("new-agent", help="Scaffold a validate.py-compliant subagent in .agents/agents/<name>.md")
    p_na.add_argument("name", help="Agent name in kebab-case (e.g. data-auditor)")
    p_na.add_argument("--description", default="", help="Subagent description")
    p_na.add_argument("--tier", default="T1", choices=["T0", "T1_fast", "T1", "T2", "T3"], help="Gemini 4 routing tier")
    p_na.add_argument("--tools", default="", help="Comma-separated tools (read_file,edit_file,write_file,run_command,manage_task,search_web)")
    p_na.add_argument("--readonly", action="store_true", help="Use read-only tools (read_file, search_web)")
    p_na.add_argument("--workspace", help="Workspace directory")
    p_na.add_argument("--force", action="store_true", help="Overwrite existing agent file")
    p_na.add_argument("--json", action="store_true", help="Emit JSON output")
    p_na.set_defaults(func=cmd_new_agent)

    p_rep = sub.add_parser("report", help="Generate executive 1-page PROJECT-REPORT.md from gates, FinOps, PROGRESS & tests")
    p_rep.add_argument("--workspace", help="Workspace directory")
    p_rep.add_argument("--out", help="Output Markdown path (default: <workspace>/PROJECT-REPORT.md)")
    p_rep.add_argument("--json", action="store_true", help="Emit JSON output")
    p_rep.set_defaults(func=cmd_report)

    p_ta = sub.add_parser("token-audit", help="Audit exact per-turn token footprint across workspace & global plugins")
    p_ta.add_argument("--workspace", help="Workspace directory")
    p_ta.add_argument("--plugins-dir", help="Override plugins directory for inspection/testing")
    p_ta.add_argument("--json", action="store_true", help="Emit JSON output")
    p_ta.set_defaults(func=cmd_token_audit)

    p_ho = sub.add_parser("handoff", help="Generate <=35-line HANDOFF.md (~250 tok) for /compact or fresh chats")
    p_ho.add_argument("--workspace", help="Workspace directory")
    p_ho.add_argument("--out", help="Output Markdown path (default: harness/state/HANDOFF.md)")
    p_ho.add_argument("--json", action="store_true", help="Emit JSON output")
    p_ho.set_defaults(func=cmd_handoff)

    p_dr = sub.add_parser("drift", help="Verify or repair SHA-256 & version drift across workspace, .agents/ and plugins")
    p_dr.add_argument("--workspace", help="Workspace directory")
    p_dr.add_argument("--global-plugin-dir", help="Override global plugin directory for inspection/testing")
    p_dr.add_argument("--fix", action="store_true", help="Synchronize drifted copies automatically")
    p_dr.add_argument("--json", action="store_true", help="Emit JSON output")
    p_dr.set_defaults(func=cmd_drift)

    p_pr = sub.add_parser("projects", help="List SDD projects in harness/specs/projects/ or switch active slug")
    p_pr.add_argument("--workspace", help="Workspace directory")
    p_pr.add_argument("--switch", help="Switch active project slug in harness/state/PROGRESS.md")
    p_pr.add_argument("--json", action="store_true", help="Emit JSON output")
    p_pr.set_defaults(func=cmd_projects)

    p_rp = sub.add_parser("replay", help="Inspect recent session events, tier shifts, guardrails & USD FinOps savings")
    p_rp.add_argument("--workspace", help="Workspace directory")
    p_rp.add_argument("--limit", type=int, default=25, help="Max events to show (default: 25)")
    p_rp.add_argument("--json", action="store_true", help="Emit JSON output")
    p_rp.set_defaults(func=cmd_replay)

    p_aud = sub.add_parser("audit", help="Run deterministic 8-category (/80) harness readiness scorecard")
    p_aud.add_argument("--workspace", help="Workspace directory")
    p_aud.add_argument("--root", help="Optional target repository directory to audit")
    p_aud.add_argument("--json", action="store_true", help="Emit JSON output")
    p_aud.set_defaults(func=cmd_audit)

    p_md = sub.add_parser("mode", help="Show or set active work mode (auto|dev|review|research)")
    p_md.add_argument("value", nargs="?", choices=["auto", "dev", "review", "research"], help="Mode to activate")
    p_md.add_argument("--workspace", help="Workspace directory")
    p_md.add_argument("--json", action="store_true", help="Emit JSON output")
    p_md.set_defaults(func=cmd_mode)

    p_hp = sub.add_parser("hook-profile", help="Show or set active hook rigor profile (minimal|standard|strict)")
    p_hp.add_argument("value", nargs="?", choices=["minimal", "standard", "strict"], help="Profile to activate")
    p_hp.add_argument("--workspace", help="Workspace directory")
    p_hp.add_argument("--json", action="store_true", help="Emit JSON output")
    p_hp.set_defaults(func=cmd_hook_profile)

    p_hf = sub.add_parser("hookify", help="List or scaffold local declarative rules in .agents/hookify/*.md")
    p_hf.add_argument("action_cmd", choices=["list", "add"], help="list or add")
    p_hf.add_argument("name", nargs="?", default="", help="Rule slug (for add)")
    p_hf.add_argument("--event", default="command", choices=["command", "file", "prompt", "all"])
    p_hf.add_argument("--action", dest="rule_action", default="warn", choices=["deny", "ask", "warn"])
    p_hf.add_argument("--pattern", default="", help="Regex pattern")
    p_hf.add_argument("--msg", default="", help="Message shown when triggered")
    p_hf.add_argument("--workspace", help="Workspace directory")
    p_hf.add_argument("--json", action="store_true", help="Emit JSON output")
    p_hf.set_defaults(func=cmd_hookify)

    p_in = sub.add_parser("instinct", help="Continuous Learning v2 atomic instincts (status|add|reinforce|promote|export|import|evolve)")
    p_in.add_argument("inst_cmd", choices=["status", "add", "reinforce", "promote", "export", "import", "evolve"])
    p_in.add_argument("id", nargs="?", default="", help="Instinct ID or import source")
    p_in.add_argument("--trigger", default="", help="When condition")
    p_in.add_argument("--action", dest="action_txt", default="", help="Recommended action")
    p_in.add_argument("--domain", default="general", help="Domain cluster")
    p_in.add_argument("--confidence", type=float, default=0.6, help="Initial confidence 0.3..0.9")
    p_in.add_argument("--delta", type=float, default=0.1, help="Confidence delta for reinforce")
    p_in.add_argument("--note", default="", help="Evidence note")
    p_in.add_argument("--scope", default="project", choices=["project", "global"])
    p_in.add_argument("--force", action="store_true", help="Force promote < 0.7")
    p_in.add_argument("--out", default="", help="Export JSON path")
    p_in.add_argument("--src", default="", help="Import JSON path")
    p_in.add_argument("--min-cluster", type=int, default=3, help="Cluster size for evolve")
    p_in.add_argument("--apply", action="store_true", help="Write draft files during evolve")
    p_in.add_argument("--global-dir", default="", help="Override global instincts directory")
    p_in.add_argument("--workspace", help="Workspace directory")
    p_in.add_argument("--json", action="store_true", help="Emit JSON output")
    p_in.set_defaults(func=cmd_instinct)

    p_cp = sub.add_parser("checkpoint", help="Create, verify or list git workflow checkpoints")
    p_cp.add_argument("cp_cmd", choices=["create", "verify", "list"])
    p_cp.add_argument("name", nargs="?", default="", help="Checkpoint name")
    p_cp.add_argument("--workspace", help="Workspace directory")
    p_cp.add_argument("--json", action="store_true", help="Emit JSON output")
    p_cp.set_defaults(func=cmd_checkpoint)

    p_co = sub.add_parser("company", help="Show or initialize IT company BRAND-CONTEXT.md")
    p_co.add_argument("co_cmd", choices=["show", "init"])
    p_co.add_argument("--name", default="", help="Company commercial name (for init)")
    p_co.add_argument("--value-prop", dest="value_prop", default="", help="One-line value proposition")
    p_co.add_argument("--tone", default="", help="Brand tone of voice")
    p_co.add_argument("--icp", default="", help="Ideal customer profile")
    p_co.add_argument("--pricing", default="", help="Pricing tiers")
    p_co.add_argument("--jurisdiction", default="", help="Privacy/legal jurisdiction")
    p_co.add_argument("--stack", default="", help="Approved tech stack")
    p_co.add_argument("--workspace", help="Workspace directory")
    p_co.add_argument("--json", action="store_true", help="Emit JSON output")
    p_co.set_defaults(func=cmd_company)

    p_sq = sub.add_parser("squad", help="List, launch or export multi-department IT company squads")
    p_sq.add_argument("sq_cmd", choices=["list", "run", "export"])
    p_sq.add_argument("squad_id", nargs="?", default="proposal", help="proposal|launch|incident|audit-client|rfp|redteam (or md file for export)")
    p_sq.add_argument("target", nargs="?", default="demo", help="Client/project/incident slug")
    p_sq.add_argument("--out", default="", help="Output HTML path (for export)")
    p_sq.add_argument("--apply", action="store_true", help="Write squad markdown deliverable under harness/specs/squads/")
    p_sq.add_argument("--workspace", help="Workspace directory")
    p_sq.add_argument("--json", action="store_true", help="Emit JSON output")
    p_sq.set_defaults(func=cmd_squad)

    p_doc = sub.add_parser("doctor", help="Deep diagnostic check: validate.py, drift, EOL, stale refs, docs sync & Office hygiene")
    p_doc.add_argument("--deep", action="store_true", help="Run deep LF, stale-Argon, docs sync and Office hygiene checks")
    p_doc.add_argument("--workspace", help="Workspace directory")
    p_doc.add_argument("--json", action="store_true", help="Emit JSON output")
    p_doc.set_defaults(func=cmd_doctor)

    p_ev = sub.add_parser("evidence", help="Evidence Engine v2: list or record verifiable gate evidence (G1-G7)")
    p_ev.add_argument("ev_cmd", choices=["list", "record"])
    p_ev.add_argument("--gate", default="", help="Gate id G1..G7")
    p_ev.add_argument("--verdict", default="PASS", choices=["PASS", "FAIL", "BLOCKED"])
    p_ev.add_argument("--project", default="", help="Project slug")
    p_ev.add_argument("--reviewer", default="", help="Reviewer agent id (e.g. critic, evaluator)")
    p_ev.add_argument("--exit-code", dest="exit_code", type=int, default=None, help="Command exit code")
    p_ev.add_argument("--command", default="", help="Verification command run")
    p_ev.add_argument("--run-id", dest="run_id", default="", help="Optional execution run id")
    p_ev.add_argument("--summary", default="", help="Short summary")
    p_ev.add_argument("--limit", type=int, default=25, help="Max rows for list")
    p_ev.add_argument("--workspace", help="Workspace directory")
    p_ev.add_argument("--json", action="store_true", help="Emit JSON output")
    p_ev.set_defaults(func=cmd_evidence)

    p_inv = sub.add_parser("inventory", help="Discover real live repository inventory counts from disk")
    p_inv.add_argument("--workspace", help="Workspace directory")
    p_inv.add_argument("--json", action="store_true", help="Emit JSON output")
    p_inv.set_defaults(func=cmd_inventory)

    p_docs = sub.add_parser("docs", help="Audit documentation consistency against live inventory")
    p_docs.add_argument("docs_cmd", choices=["audit"])
    p_docs.add_argument("--workspace", help="Workspace directory")
    p_docs.add_argument("--json", action="store_true", help="Emit JSON output")
    p_docs.set_defaults(func=cmd_docs)

    p_run = sub.add_parser("run", help="Task Graph DAG & Run Ledger (create|list|show|next|pause|resume|cancel|complete|approve)")
    p_run.add_argument("run_cmd", choices=["create", "list", "show", "next", "pause", "resume", "cancel", "complete", "approve"])
    p_run.add_argument("target_id", nargs="?", default="", help="Run ID or Approval ID")
    p_run.add_argument("--project", default="", help="Project slug")
    p_run.add_argument("--objective", default="", help="Execution objective (for create)")
    p_run.add_argument("--mode", default="hybrid", choices=["supervised", "hybrid", "autonomous"])
    p_run.add_argument("--budget", type=int, default=50000, help="Token budget limit")
    p_run.add_argument("--task-id", dest="task_id", default="", help="Task ID (for complete)")
    p_run.add_argument("--evidence-id", dest="evidence_id", default="", help="Linked evidence ID (for complete)")
    p_run.add_argument("--decision", default="approved", choices=["approved", "rejected", "cancelled"])
    p_run.add_argument("--workspace", help="Workspace directory")
    p_run.add_argument("--json", action="store_true", help="Emit JSON output")
    p_run.set_defaults(func=cmd_run)

    p_mem = sub.add_parser("memory", help="Project-isolated Memory store (add|query|prune)")
    p_mem.add_argument("mem_cmd", choices=["add", "query", "prune"])
    p_mem.add_argument("--project", default="", help="Project slug (required for isolation)")
    p_mem.add_argument("--kind", default="", help="decision|error_fix|convention|architecture")
    p_mem.add_argument("--title", default="", help="Memory title")
    p_mem.add_argument("--content", default="", help="Memory content")
    p_mem.add_argument("--query", default="", help="Keyword query")
    p_mem.add_argument("--ttl-days", dest="ttl_days", type=int, default=90, help="TTL days")
    p_mem.add_argument("--limit", type=int, default=20, help="Max results")
    p_mem.add_argument("--workspace", help="Workspace directory")
    p_mem.add_argument("--json", action="store_true", help="Emit JSON output")
    p_mem.set_defaults(func=cmd_memory)

    p_an = sub.add_parser("analyze", help="Project Understanding Engine v2: zero-token repo architecture & frameworks analysis")
    p_an.add_argument("repo", nargs="?", default="", help="Repository path (defaults to workspace)")
    p_an.add_argument("--write", action="store_true", help="Write REPO-INTEL.md report")
    p_an.add_argument("--out", default="", help="Custom output markdown path")
    p_an.add_argument("--workspace", help="Workspace directory")
    p_an.add_argument("--json", action="store_true", help="Emit JSON output")
    p_an.set_defaults(func=cmd_analyze)

    p_im = sub.add_parser("impact", help="Change Impact Analyzer: confirmed/inferred/unknown dependents, tests & context pack")
    p_im.add_argument("target", help="Target source file path relative to repo or absolute")
    p_im.add_argument("--context-pack", action="store_true", help="Build a bounded Context Pack from impact & AST outlines")
    p_im.add_argument("--max-lines", type=int, default=250, help="Max lines budget for --context-pack")
    p_im.add_argument("--workspace", help="Workspace directory")
    p_im.add_argument("--json", action="store_true", help="Emit JSON output")
    p_im.set_defaults(func=cmd_impact)

    p_sl = sub.add_parser("slice", help="AST Outline & Symbol Slice: inspect structure or extract one symbol/range")
    p_sl.add_argument("target", help="Target file path relative to repo or absolute")
    p_sl.add_argument("--outline", action="store_true", help="Show structural symbol outline (default)")
    p_sl.add_argument("--symbol", default="", help="Extract exact symbol name (e.g. MyClass.method)")
    p_sl.add_argument("--range", dest="line_range", default="", help="Extract inclusive START:END line range")
    p_sl.add_argument("--workspace", help="Workspace directory")
    p_sl.add_argument("--json", action="store_true", help="Emit JSON output")
    p_sl.set_defaults(func=cmd_slice)

    p_evl = sub.add_parser("eval", help="Evaluation Lab L1-L3 (run|compare)")
    p_evl.add_argument("eval_cmd", choices=["run", "compare"])
    p_evl.add_argument("base", nargs="?", default="", help="Baseline JSON report (for compare)")
    p_evl.add_argument("curr", nargs="?", default="", help="Current JSON report (for compare)")
    p_evl.add_argument("--out", default="", help="Save JSON report path")
    p_evl.add_argument("--workspace", help="Workspace directory")
    p_evl.add_argument("--json", action="store_true", help="Emit JSON output")
    p_evl.set_defaults(func=cmd_eval)

    p_dl = sub.add_parser("data", help="Data Engineering Lab (profile|quality|schema|sql-lint)")
    p_dl.add_argument("data_cmd", choices=["profile", "quality", "schema", "sql-lint"])
    p_dl.add_argument("target", help="Dataset file (.csv/.tsv/.json/.jsonl) or SQL file/query")
    p_dl.add_argument("--max-null-pct", dest="max_null_pct", type=float, default=10.0)
    p_dl.add_argument("--table", default="", help="Target SQL table name (for schema)")
    p_dl.add_argument("--workspace", help="Workspace directory")
    p_dl.add_argument("--json", action="store_true", help="Emit JSON output")
    p_dl.set_defaults(func=cmd_data)

    p_sh = sub.add_parser("ship", help="1-command onboarding: install harness, optional company context, git hooks & Office register")
    p_sh.add_argument("target", help="Target repository directory")
    p_sh.add_argument("--profile", default="auto", choices=["auto", "nano", "lean", "tech", "business", "enterprise"])
    p_sh.add_argument("--company", action="store_true", help="Copy BRAND-CONTEXT.md into target repository")
    p_sh.add_argument("--no-duplicate", dest="no_duplicate", action="store_true", help="Omit local skills/agents when global plugin is enabled")
    p_sh.add_argument("--force-embedded", dest="force_embedded", action="store_true", help="Force full embedded install even when global plugin is active")
    p_sh.add_argument("--workspace", help="Source workspace directory")
    p_sh.add_argument("--json", action="store_true", help="Emit JSON output")
    p_sh.set_defaults(func=cmd_ship)

    p_pl = sub.add_parser("platform", help="Detect OS, Linux distro/family, libc, init, desktop/headless & clipboard profile")
    p_pl.add_argument("--json", action="store_true", help="Emit JSON output")
    p_pl.set_defaults(func=cmd_platform)

    p_ad = sub.add_parser("adapters", help="Universal AI Ecosystem: inspect 5 decoupled adapter layers or resolve provider/tier")
    p_ad.add_argument("--layer", default="all", choices=["all", "providers", "agents", "ides", "protocols", "platform"])
    p_ad.add_argument("--provider", default="", help="Resolve model mapping for a provider ID")
    p_ad.add_argument("--providers", default="", help="Comma-separated fallback chain for --invoke (e.g. openai,anthropic,ollama)")
    p_ad.add_argument("--invoke", default="", help="Send a prompt through the provider client with fallback")
    p_ad.add_argument("--probe-local", dest="probe_local", action="store_true", help="Read-only loopback probe for Ollama & LM Studio")
    p_ad.add_argument("--max-tokens", dest="max_tokens", type=int, default=512, help="Max output tokens for --invoke")
    p_ad.add_argument("--timeout", type=float, default=15.0, help="HTTP timeout in seconds")
    p_ad.add_argument("--tier", default="T1", choices=["T0", "T1_fast", "T1", "T2", "T3"])
    p_ad.add_argument("--workspace", help="Workspace directory")
    p_ad.add_argument("--json", action="store_true", help="Emit JSON output")
    p_ad.set_defaults(func=cmd_adapters)

    p_or = sub.add_parser("orchestrate", help="Multi-Agent Runtime & Orchestration (plan|run|list|show|inspect|workflow)")
    p_or.add_argument("orch_cmd", choices=["plan", "run", "list", "show", "inspect", "workflow"])
    p_or.add_argument("objective", nargs="*", help="Objective text (plan/run/workflow) or session ID (show/inspect)")
    p_or.add_argument("--project", default="", help="Project slug for memory isolation")
    p_or.add_argument("--providers", default="", help="Optional comma-separated provider fallback chain")
    p_or.add_argument("--backend", default="http", choices=["auto", "http", "cli", "dry_run"], help="Execution backend mode")
    p_or.add_argument("--mode", default="", help="Adaptive workflow mode override (auto|single|hybrid|multi)")
    p_or.add_argument("--strategy", default="", help="Adaptive routing strategy override")
    p_or.add_argument("--primary-provider", dest="primary_provider", default="", help="Primary provider override for workflow")
    p_or.add_argument("--agent-map", dest="agent_map", default="", help="Comma-separated role=agent_id overrides (e.g. coding=codex_cli)")
    p_or.add_argument("--resume", default="", help="Resume prior session ID skipping completed tasks")
    p_or.add_argument("--task-retries", dest="task_retries", type=int, default=0, help="Retries per external CLI task (0..3)")
    p_or.add_argument("--dry-run", dest="dry_run", action="store_true", help="Run offline deterministic DAG without HTTP/CLI calls")
    p_or.add_argument("--allow-writes", dest="allow_writes", action="store_true", help="Permit gated write_artifact tool inside workspace")
    p_or.add_argument("--persist-memory", dest="persist_memory", action="store_true", help="Persist verified findings into project memory.jsonl")
    p_or.add_argument("--no-security", dest="no_security", action="store_true", help="Omit T4_SECURITY node from default DAG")
    p_or.add_argument("--max-workers", dest="max_workers", type=int, default=3, help="Max parallel agents per wave (1..4)")
    p_or.add_argument("--max-tokens", dest="max_tokens", type=int, default=512, help="Max output tokens per agent call")
    p_or.add_argument("--timeout", type=float, default=15.0, help="HTTP timeout in seconds per agent call")
    p_or.add_argument("--limit", type=int, default=25, help="Max sessions for list")
    p_or.add_argument("--workspace", help="Workspace directory")
    p_or.add_argument("--json", action="store_true", help="Emit JSON output")
    p_or.set_defaults(func=cmd_orchestrate)

    p_ag = sub.add_parser("agents", help="External Agent Runtime: detect, hybrid route, or run official coding CLIs")
    p_ag.add_argument("ag_cmd", choices=["detect", "route", "run"])
    p_ag.add_argument("agent_id", nargs="?", default="", help="Agent ID (for run: codex_cli|claude_code|gemini_cli|antigravity_cli|cursor_agent)")
    p_ag.add_argument("prompt", nargs="*", help="Prompt text (for run)")
    p_ag.add_argument("--role", default="coding", help="Target role for route")
    p_ag.add_argument("--caps", default="", help="Required comma-separated capabilities")
    p_ag.add_argument("--prefer-backend", dest="prefer_backend", default="auto", choices=["auto", "cli", "http"])
    p_ag.add_argument("--prefer-agents", dest="prefer_agents", default="", help="Preferred CLI agent IDs")
    p_ag.add_argument("--prefer-providers", dest="prefer_providers", default="", help="Preferred HTTP provider IDs")
    p_ag.add_argument("--max-tier", dest="max_tier", default="T3", choices=["T0", "T1_fast", "T1", "T2", "T3"])
    p_ag.add_argument("--allow-writes", dest="allow_writes", action="store_true", help="Permit workspace writes")
    p_ag.add_argument("--no-probe", dest="no_probe", action="store_true", help="Skip --version probing during detect")
    p_ag.add_argument("--timeout", type=float, default=60.0, help="Subprocess timeout in seconds")
    p_ag.add_argument("--max-retries", dest="max_retries", type=int, default=0, help="Retries on transient failure (0..3)")
    p_ag.add_argument("--workspace", help="Workspace directory")
    p_ag.add_argument("--json", action="store_true", help="Emit JSON output")
    p_ag.set_defaults(func=cmd_agents)

    p_cf = sub.add_parser("config", help="Universal Agent Configuration & Adaptive Routing (show|set|diagnose|route)")
    p_cf.add_argument("cfg_cmd", choices=["show", "set", "diagnose", "route"])
    p_cf.add_argument("key", nargs="?", default="", help="Dot-path key for set (e.g. mode, routing_strategy, privacy.local_only)")
    p_cf.add_argument("value", nargs="?", default="", help="Value for set (JSON or string)")
    p_cf.add_argument("--scope", default="project", choices=["global", "project", "project_local"])
    p_cf.add_argument("--role", default="coding", help="Role for route")
    p_cf.add_argument("--caps", default="", help="Required comma-separated capabilities for route")
    p_cf.add_argument("--strategy", default="", help="Strategy override for route")
    p_cf.add_argument("--probe-local", dest="probe_local", action="store_true", help="Probe Ollama/LM Studio loopback endpoints")
    p_cf.add_argument("--workspace", help="Workspace directory")
    p_cf.add_argument("--json", action="store_true", help="Emit JSON output")
    p_cf.set_defaults(func=cmd_config)

    p_bm = sub.add_parser("benchmark", help="Provider-agnostic equivalence benchmarks")
    p_bm.add_argument("bm_cmd", choices=["equivalence"])
    p_bm.add_argument("objective", nargs="*", help="Benchmark objective")
    p_bm.add_argument("--targets", required=True, help="Comma-separated targets (e.g. provider:google,provider:openai)")
    p_bm.add_argument("--dry-run", dest="dry_run", action="store_true", help="Run structural dry-run equivalence check")
    p_bm.add_argument("--workspace", help="Workspace directory")
    p_bm.add_argument("--json", action="store_true", help="Emit JSON output")
    p_bm.set_defaults(func=cmd_benchmark)

    p_v9 = sub.add_parser("v9", help="IT-ENGINE v9.0 (Beta) Autonomous Engineering Intelligence runtime")
    p_v9.add_argument("v9_cmd", choices=["status", "plan", "context", "impact", "cycles", "route", "memory", "verify", "audit", "costs"])
    p_v9.add_argument("target", nargs="*", help="Objective, query, file path or task_kind")
    p_v9.add_argument("--max-chars", dest="max_chars", type=int, default=4000)
    p_v9.add_argument("--complexity", type=int, default=2)
    p_v9.add_argument("--deterministic", action="store_true")
    p_v9.add_argument("--local-only", dest="local_only", action="store_true")
    p_v9.add_argument("--state-dir", dest="state_dir", default="")
    p_v9.add_argument("--workspace", help="Workspace directory")
    p_v9.add_argument("--json", action="store_true", help="Emit JSON output (always JSON)")
    p_v9.set_defaults(func=cmd_v9)

    ns = parser.parse_args(filtered_argv)
    return int(ns.func(ns))


if __name__ == "__main__":
    raise SystemExit(main())

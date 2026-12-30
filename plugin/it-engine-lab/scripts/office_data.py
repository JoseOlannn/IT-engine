#!/usr/bin/env python3
"""IT Engine Lab — Live telemetry and Virtual Office state collector (pure stdlib)."""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from harness_meta import HARNESS_VERSION  # noqa: E402
from routing_engine import (  # noqa: E402
    plugin_data_read_dirs,
    read_disk_harness_version,
    read_pinned_office_workspace,
    read_recent_workspaces,
)
from office_roster import DEPARTMENTS, PHASES_META, STAFF_DEFS  # noqa: E402,F401


_GIT_CACHE: dict[str, dict[str, Any]] = {}
_RUNTIME_CACHE: dict[str, Any] = {"ts": 0.0, "data": None}
_TOKEN_AUDIT_CACHE: dict[tuple[str, str], tuple[float, dict[str, Any]]] = {}


def _get_cached_runtime_telemetry(ttl: float = 30.0) -> dict[str, Any]:
    now = time.monotonic()
    if _RUNTIME_CACHE["data"] is not None and (now - float(_RUNTIME_CACHE["ts"])) < ttl:
        return dict(_RUNTIME_CACHE["data"])
    try:
        from runtime_detector import detect_local_runtimes  # noqa: E402

        data = detect_local_runtimes(include_ollama=False)
    except Exception:
        data = {"runtimes": [], "installed_ids": [], "antigravity_live": {"available": False}, "ollama_models": []}
    _RUNTIME_CACHE["ts"] = now
    _RUNTIME_CACHE["data"] = data
    return dict(data)


def parse_progress(path: Path) -> tuple[dict[str, Any], list[str]]:
    if not path.is_file():
        return {"project": "none", "slug": "none", "phase": 0, "phase_status": "idle", "gates": {}, "next": ""}, []
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    fm: dict[str, Any] = {"gates": {}}
    log_lines: list[str] = []
    if lines and lines[0].strip() == "---":
        for i, line in enumerate(lines[1:], 1):
            if line.strip() == "---":
                body_lines = lines[i + 1 :]
                break
            if ":" in line:
                k, v = line.split(":", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k == "phase":
                    try:
                        fm[k] = int(v)
                    except ValueError:
                        fm[k] = 0
                elif k == "gates" and v.startswith("{") and v.endswith("}"):
                    gates_map: dict[str, str] = {}
                    inner = v[1:-1].strip()
                    if inner:
                        for part in inner.split(","):
                            if ":" in part:
                                gk, gv = part.split(":", 1)
                                gates_map[gk.strip()] = gv.strip().strip('"').strip("'")
                    fm["gates"] = gates_map
                else:
                    fm[k] = v
        else:
            body_lines = []
        log_lines = [ln[2:].strip() for ln in body_lines if ln.startswith("- ")][-8:]
    return fm, log_lines


def parse_tasks(tasks_path: Path) -> list[dict[str, Any]]:
    if not tasks_path.is_file():
        return []
    lines = tasks_path.read_text(encoding="utf-8", errors="replace").splitlines()
    tasks: list[dict[str, Any]] = []
    cur: dict[str, Any] | None = None
    for line in lines:
        m = re.match(r"^- \[([ xX!])\]\s+(.+)$", line)
        if m:
            if cur:
                tasks.append(cur)
            mark, title = m.group(1), m.group(2).strip()
            status = "done" if mark.lower() == "x" else ("blocked" if mark == "!" else "pending")
            tid_m = re.search(r"\b(T\d+(?:\.\d+)?)\b", title)
            cur = {
                "id": tid_m.group(1) if tid_m else f"T{len(tasks) + 1}",
                "title": title,
                "status": status,
                "parallel": "[P]" in title,
                "tier": "T1",
                "role": "role-developer",
                "verify": "",
            }
        elif cur and line.startswith("  "):
            s = line.strip()
            if "[P]" in s:
                cur["parallel"] = True
            t_m = re.search(r"\b(T[0-3])\b", s)
            if t_m:
                cur["tier"] = t_m.group(1)
            r_m = re.search(r"(role-[a-z-]+)", s)
            if r_m:
                cur["role"] = r_m.group(1)
            v_m = re.search(r"[`*_]*\bverify[`*_]*\s*:\s*(.+)", s, re.IGNORECASE)
            if v_m:
                cur["verify"] = v_m.group(1).strip().strip("`")
    if cur:
        tasks.append(cur)
    return tasks


def load_policy_summary(restrict_path: Path) -> dict[str, Any]:
    if not restrict_path.is_file():
        return {"total": 0, "deny": 0, "ask": 0, "sample_rules": []}
    deny_n = 0
    ask_n = 0
    rules: list[dict[str, str]] = []
    for raw in restrict_path.read_text(encoding="utf-8", errors="replace").splitlines():
        s = raw.strip()
        if not s or s.startswith("#") or " ::: " not in s:
            continue
        parts = s.split(" ::: ", 2)
        if len(parts) != 3:
            continue
        dec = parts[0].strip().lower()
        if dec == "deny":
            deny_n += 1
        elif dec in ("ask", "force_ask"):
            ask_n += 1
        rules.append({"d": "deny" if dec == "deny" else "force_ask", "p": parts[1], "r": parts[2].strip()})
    return {"total": len(rules), "deny": deny_n, "ask": ask_n, "rules": rules}


def resolve_state_dir(project_root: Path, harness_root: Path) -> Path:
    p_res = project_root.resolve()
    h_res = harness_root.resolve()
    if (p_res / "harness").is_dir():
        return p_res / "harness" / "state"
    proj_str = str(p_res)
    norm_proj = os.path.normcase(proj_str)
    sanitized = re.sub(r"[^A-Za-z0-9_-]+", "_", proj_str).strip("_") or "project"
    digest = hashlib.sha256(proj_str.encode("utf-8", errors="replace")).hexdigest()[:8]
    sub_name = f"{sanitized[:48]}_{digest}"
    existing: list[tuple[float, Path]] = []
    for base_data in plugin_data_read_dirs():
        direct = base_data / "state" / sub_name
        candidates: list[Path] = [direct] if direct.is_dir() else []
        state_root = base_data / "state"
        if not candidates and state_root.is_dir():
            for child in state_root.iterdir():
                ws_meta = child / "workspace.json"
                if not child.is_dir() or not ws_meta.is_file():
                    continue
                try:
                    meta_ws = str((json.loads(ws_meta.read_text(encoding="utf-8", errors="replace")) or {}).get("workspace") or "")
                    if meta_ws and os.path.normcase(str(Path(meta_ws).resolve())) == norm_proj:
                        candidates.append(child)
                except Exception:
                    continue
        for candidate in candidates:
            mtimes = [
                (candidate / fname).stat().st_mtime
                for fname in ("live-activity.json", "audit.jsonl")
                if (candidate / fname).is_file()
            ]
            existing.append((max(mtimes) if mtimes else 0.0, candidate))
    if existing:
        existing.sort(key=lambda pair: pair[0], reverse=True)
        return existing[0][1]
    if p_res != h_res:
        return plugin_data_read_dirs()[0] / "state" / sub_name
    return h_res / "harness" / "state"


def infer_role_from_text(text: str) -> str:
    low = (text or "").lower()
    if any(tok in low for tok in ("architect", "adr", "topolog")):
        return "architect"
    if any(tok in low for tok in ("refactor", "split", "modular")):
        return "refactorer"
    if any(tok in low for tok in ("release", "changelog", "semver")):
        return "release-manager"
    if any(tok in low for tok in ("playwright", "cypress", "e2e", "qa-automation")):
        return "role-qa-automation"
    if any(tok in low for tok in ("debug", "traceback", "stack")):
        return "debugger"
    if any(tok in low for tok in ("perf", "benchmark", "latency", "profiler")):
        return "performance-profiler"
    if any(tok in low for tok in ("wcag", "aria", "a11y", "accessibility")):
        return "role-accessibility"
    if any(tok in low for tok in ("android", "kotlin", "swift", "flutter", "mobile", "compose")):
        return "role-mobile"
    if any(tok in low for tok in ("ux", "ui", ".html", ".css", "oficina", "office", "diseñ", "visual")):
        return "role-ux-ui"
    if any(tok in low for tok in ("react", "frontend", ".tsx", ".jsx", ".vue")):
        return "role-frontend"
    if any(tok in low for tok in ("bola", "idor", "owasp", "api-security")):
        return "role-api-security"
    if any(tok in low for tok in ("openapi", "graphql", "endpoint", "backend-api")):
        return "role-backend-api"
    if any(tok in low for tok in ("rag", "prompt", "embedding", "ai-engineer")):
        return "role-ai-engineer"
    if any(tok in low for tok in ("n8n", "webhook", "automation", "cron")):
        return "role-automation"
    if any(tok in low for tok in (".sql", "postgres", "dba", "migration")):
        return "role-dba"
    if any(tok in low for tok in ("product", "story", "backlog")):
        return "role-product-owner"
    if any(tok in low for tok in ("otel", "opentelemetry", "prometheus", "observability", "trace")):
        return "role-observability"
    if any(tok in low for tok in ("sev1", "incident", "postmortem", "rollback")):
        return "role-incident-commander"
    if any(tok in low for tok in ("test", "pytest", "eval", "validate")):
        return "tester"
    if any(tok in low for tok in ("readme", "doc", "runbook", "retro")):
        return "doc-writer"
    if any(tok in low for tok in ("secret", "guard", "security", "iam", "hook")):
        return "role-devsecops"
    if any(tok in low for tok in ("docker", "terraform", "k8s", "helm", "deploy", "git", "cursor", "vscode")):
        return "role-devops"
    if any(tok in low for tok in ("marketing-pm", "marketing", "campaña", "campaign", "utm")):
        return "role-marketing-pm"
    if any(tok in low for tok in ("growth-seo", "seo", "opengraph", "sitemap", "aarrr", "funnel")):
        return "role-growth-seo"
    if any(tok in low for tok in ("copywriter", "copywriting", "brand", "microcopy", "release notes")):
        return "role-copywriter-brand"
    if any(tok in low for tok in ("revops", "sales", "crm", "pricing", "ltv", "cac")):
        return "role-sales-revops"
    if any(tok in low for tok in ("customer-success", "onboarding", "faq", "churn", "soporte")):
        return "role-customer-success"
    if any(tok in low for tok in ("legal-compliance", "gdpr", "ccpa", "lfpdppp", "privacy", "soc2", "legal")):
        return "role-legal-compliance"
    if any(tok in low for tok in ("finance-bizops", "unit economics", "roi", "margin", "presupuesto")):
        return "role-finance-bizops"
    if any(tok in low for tok in ("gtm-strategist", "go-to-market", "gtm", "launch readiness")):
        return "gtm-strategist"
    if any(tok in low for tok in ("business-analyst", "business case", "bpmn")):
        return "business-analyst"
    if any(tok in low for tok in ("cto", "build-vs-buy", "vendor due diligence")):
        return "role-cto-advisor"
    if any(tok in low for tok in ("presales", "rfp", "rfi", "poc scope", "sow")):
        return "role-presales-solutions"
    if any(tok in low for tok in ("scrum", "sprint", "cycle time", "blocker", "delivery lead")):
        return "role-scrum-delivery"
    if any(tok in low for tok in ("pentest", "redteam", "red-team", "cvss", "prompt injection")):
        return "role-pentester-redteam"
    if any(tok in low for tok in ("mlops", "llmops", "model registry", "drift", "inference")):
        return "role-mlops-platform"
    if any(tok in low for tok in ("finops", "budget", "cost", "token")):
        return "role-cloud-finops"
    if any(tok in low for tok in ("spec", "plan", "tasks")):
        return "planner"
    return "role-developer"


def get_cached_git_info(project_root: Path) -> tuple[str, list[tuple[str, str]]]:
    key = str(project_root)
    now_t = time.time()
    cached = _GIT_CACHE.get(key)
    if cached and (now_t - float(cached.get("ts", 0.0))) < 15.0:
        return str(cached.get("branch", "")), list(cached.get("commits", []))
    branch = ""
    commits: list[tuple[str, str]] = []
    if (project_root / ".git").exists():
        try:
            br = subprocess.run(
                ["git", "-C", key, "rev-parse", "--abbrev-ref", "HEAD"],
                capture_output=True,
                text=True,
                timeout=1,
            )
            if br.returncode == 0:
                branch = br.stdout.strip()
            gp = subprocess.run(
                ["git", "-C", key, "log", "-n", "6", "--pretty=format:%cs|%s"],
                capture_output=True,
                text=True,
                timeout=1,
            )
            if gp.returncode == 0:
                for raw_ln in reversed(gp.stdout.splitlines()):
                    if "|" in raw_ln:
                        cdate, cmsg = raw_ln.split("|", 1)
                        commits.append((cdate.strip(), cmsg.strip()))
        except Exception:
            pass
    _GIT_CACHE[key] = {"ts": now_t, "branch": branch, "commits": commits}
    return branch, commits


def _normalize_real_model_bucket(slot: str, model_name: str) -> str:
    low_slot = (slot or "").strip().lower()
    low_name = (model_name or "").strip().lower()
    if low_slot == "flash_lite":
        return "Gemini 4 Hydrogen [flash_lite]"
    if low_slot == "flash":
        return "Gemini Helium [flash]" if ("helium" in low_name or "argon" in low_name) else "Gemini 4 Neon [flash]"
    if low_slot == "pro":
        return "Gemini 4 Carbon [pro]"
    if low_slot in ("inherit", "session"):
        return "Orquestador [inherit]"
    if "hydrogen" in low_name:
        return "Gemini 4 Hydrogen [flash_lite]"
    if "helium" in low_name or "argon" in low_name:
        return "Gemini Helium [flash]"
    if "neon" in low_name:
        return "Gemini 4 Neon [flash]"
    if "carbon" in low_name and "orquestador" not in low_name:
        return "Gemini 4 Carbon [pro]"
    return "Orquestador [inherit]"


def read_live_activity(state_dir: Path) -> dict[str, Any]:
    live_file = state_dir / "live-activity.json"
    tier_effort = {
        "T0": ("low", "Bajo"),
        "T1_fast": ("low_medium", "Bajo-Medio"),
        "T1": ("medium", "Medio"),
        "T2": ("high", "Alto"),
        "T3": ("very_high", "Muy Alto"),
    }
    default_live: dict[str, Any] = {
        "status": "idle",
        "active_agent": "orquestador",
        "caller": "",
        "callee": "",
        "active_tool": "",
        "active_target": "",
        "active_summary": "",
        "model_slot": "inherit",
        "model_name": "Gemini 4 Carbon",
        "tier": "T2",
        "effort": "high",
        "effort_es": "Alto",
        "current_focus": "",
        "steps": [],
        "last_agent": "",
        "last_summary": "",
        "last_tool": "",
        "last_model": "",
        "last_effort_es": "",
        "real_model": "",
        "cache_hit_pct": 0.0,
        "completed_at": "",
        "updated_at": "",
        "stale_seconds": 999,
    }
    if not live_file.is_file():
        return default_live
    try:
        raw = json.loads(live_file.read_text(encoding="utf-8", errors="replace"))
        if not isinstance(raw, dict):
            return default_live
    except Exception:
        return default_live

    merged = {**default_live, **raw}
    eff_en, eff_es = tier_effort.get(str(merged.get("tier") or "T2"), ("high", "Alto"))
    if not raw.get("effort") or raw.get("effort") != eff_en:
        merged["effort"] = eff_en
    if not raw.get("effort_es") or raw.get("effort_es") != eff_es:
        merged["effort_es"] = eff_es
    stale = 0
    ts_str = str(merged.get("updated_at") or "").strip()
    if ts_str:
        try:
            dt_upd = datetime.strptime(ts_str, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
            stale = max(0, int((datetime.now(timezone.utc) - dt_upd).total_seconds()))
        except Exception:
            stale = 0
    else:
        stale = 999
    merged["stale_seconds"] = stale
    if stale > 90 and merged.get("status") != "idle":
        merged["status"] = "idle"
        merged["caller"] = ""
        merged["callee"] = ""
    return merged


def _process_audit_events(audit_events: list[dict[str, Any]]) -> dict[str, Any]:
    agent_counts: dict[str, int] = {}
    agent_actions: dict[str, list[dict[str, str]]] = {}
    agent_last_model: dict[str, str] = {}
    agent_last_effort: dict[str, str] = {}
    tier_effort_es = {"T0": "Bajo", "T1_fast": "Bajo-Medio", "T1": "Medio", "T2": "Alto", "T3": "Muy Alto"}
    real_model_runs: dict[str, int] = {
        "Gemini 4 Hydrogen [flash_lite]": 0,
        "Gemini Helium [flash]": 0,
        "Gemini 4 Neon [flash]": 0,
        "Gemini 4 Carbon [pro]": 0,
        "Orquestador [inherit]": 0,
    }
    activity_feed: list[dict[str, str]] = []
    recent_agents: list[str] = []
    route_counts: dict[str, int] = {"T0": 0, "T1_fast": 0, "T1": 0, "T2": 0, "T3": 0}
    recent_routes: list[dict[str, str]] = []
    guard_blocks = 0
    guard_asks = 0
    commands_ok = 0

    def record_action(
        aid: str, ts_val: str, kind_val: str, summary_val: str,
        target_val: str = "", source: str = "Audit en vivo", model_label: str = "",
        caller_val: str = "", callee_val: str = "", effort_label: str = "",
    ) -> None:
        if aid:
            agent_counts[aid] = agent_counts.get(aid, 0) + 1
            recent_agents.append(aid)
            if model_label:
                agent_last_model[aid] = model_label
            if effort_label:
                agent_last_effort[aid] = effort_label
            agent_actions.setdefault(aid, []).append({
                "ts": ts_val, "kind": kind_val, "summary": summary_val,
                "target": target_val, "source": source, "model": model_label, "effort": effort_label,
            })
        activity_feed.append({
            "ts": ts_val, "agent": aid or "orquestador", "kind": kind_val, "summary": summary_val,
            "target": target_val, "source": source, "model": model_label, "effort": effort_label,
            "caller": caller_val, "callee": callee_val,
        })

    for ev in audit_events:
        kind = str(ev.get("event") or "")
        ts_val = str(ev.get("ts") or "")
        ev_slot = str(ev.get("model_slot") or ev.get("model") or "")
        ev_model = str(ev.get("model_name") or "")
        ev_tier = str(ev.get("tier") or "")
        ev_effort = str(ev.get("effort_es") or tier_effort_es.get(ev_tier, ""))
        ev_caller, ev_callee = str(ev.get("caller") or ""), str(ev.get("callee") or "")
        if kind == "route":
            t_key = ev_tier if ev_tier in route_counts else "T2"
            rt_summary = str(ev.get("summary") or "")
            last_rt = recent_routes[-1] if recent_routes else None
            if not (last_rt and last_rt["tier"] == t_key and last_rt["summary"] == rt_summary[:85]):
                route_counts[t_key] = route_counts.get(t_key, 0) + 1
                recent_routes.append({
                    "ts": ts_val, "tier": t_key, "effort": ev_effort or tier_effort_es.get(t_key, "Alto"),
                    "model": ev_model or "Gemini 4 Carbon", "slot": ev_slot or "pro",
                    "role": str(ev.get("type") or "orquestador"), "summary": rt_summary[:85],
                })
            record_action(str(ev.get("type") or "orquestador"), ts_val, "route", f"Esfuerzo {ev_effort or tier_effort_es.get(t_key, 'Alto')} ({t_key}): {rt_summary[:65]}", "", "Audit en vivo", ev_model, effort_label=ev_effort)
        elif kind in ("agent", "skill", "edit"):
            at = str(ev.get("type") or "")
            summary = str(ev.get("summary") or ev.get("path") or (f"Ejecuto {at}" if at else kind))
            if kind == "agent" or ev_slot or ev_model:
                bucket = _normalize_real_model_bucket(ev_slot, ev_model)
                real_model_runs[bucket] = real_model_runs.get(bucket, 0) + 1
            record_action(at, ts_val, kind, summary, str(ev.get("path") or ""), "Audit en vivo", ev_model, ev_caller, ev_callee, ev_effort)
        elif kind == "guard":
            dec = str(ev.get("decision") or "")
            guard_blocks += int(dec == "deny")
            guard_asks += int(dec in ("ask", "force_ask"))
            cmd_txt = str(ev.get("cmd") or ev.get("tool") or "")
            if cmd_txt:
                record_action("role-devsecops", ts_val, "guard", f"Guardrail ({dec}): {cmd_txt[:70]}", "", "Audit en vivo", "Gemini 4 Carbon", effort_label="Alto")
        elif kind == "command":
            cmd_txt = str(ev.get("cmd") or ev.get("command") or "")
            commands_ok += int(not ev.get("error"))
            if cmd_txt:
                inferred = str(ev.get("type") or "") or infer_role_from_text(cmd_txt)
                if ev_slot or ev_model:
                    bucket = _normalize_real_model_bucket(ev_slot, ev_model)
                    real_model_runs[bucket] = real_model_runs.get(bucket, 0) + 1
                record_action(inferred, ts_val, "command", f"Ejecuto: {cmd_txt[:70]}", "", "Audit en vivo", ev_model, ev_caller, ev_callee, ev_effort)

    return {
        "agent_counts": agent_counts, "agent_actions": agent_actions,
        "agent_last_model": agent_last_model, "agent_last_effort": agent_last_effort,
        "real_model_runs": real_model_runs, "activity_feed": activity_feed,
        "recent_agents": recent_agents, "route_counts": route_counts,
        "recent_routes": recent_routes, "guard_blocks": guard_blocks,
        "guard_asks": guard_asks, "commands_ok": commands_ok,
        "record_action": record_action,
    }


def _collect_control_state(project_root: Path) -> dict[str, Any]:
    work_mode, hook_profile = "auto", "standard"
    instincts_list: list[dict[str, Any]] = []
    hookify_list: list[dict[str, Any]] = []
    checkpoints_list: list[dict[str, Any]] = []
    instincts_total = 0
    try:
        from harness_gates import get_work_mode, list_checkpoints  # noqa: E402

        work_mode = get_work_mode(project_root)
        checkpoints_list = [
            {"name": str(cp.get("name") or ""), "sha": str(cp.get("sha") or ""), "gates_passed": int(cp.get("gates_passed") or 0), "gates_total": int(cp.get("gates_total") or 7), "ts": str(cp.get("ts") or "")}
            for cp in list_checkpoints(project_root)[-5:]
        ]
    except Exception:
        pass
    try:
        from harness_hookify import get_hook_profile, load_hookify_rules  # noqa: E402

        hook_profile = get_hook_profile(project_root)
        hookify_list = [{"name": str(r.get("name") or ""), "event": str(r.get("event") or ""), "action": str(r.get("action") or "")} for r in load_hookify_rules(project_root)[:6]]
    except Exception:
        pass
    try:
        from harness_instincts import list_instincts  # noqa: E402

        raw_inst = list_instincts(project_root)
        instincts_list = [{"id": str(i.get("id") or ""), "domain": str(i.get("domain") or "general"), "confidence": float(i.get("confidence") or 0.5), "scope": str(i.get("scope") or "project"), "action": str(i.get("action") or "")[:70]} for i in raw_inst[:6]]
        instincts_total = len(raw_inst)
    except Exception:
        pass
    return {
        "work_mode": work_mode, "hook_profile": hook_profile, "instincts_count": instincts_total,
        "hookify_count": len(hookify_list), "instincts_list": instincts_list,
        "hookify_list": hookify_list, "checkpoints_list": list(reversed(checkpoints_list)),
    }


def _collect_company_state(project_root: Path, agent_counts: dict[str, int]) -> dict[str, Any]:
    try:
        from harness_company import list_squads, read_company_context  # noqa: E402

        co = read_company_context(project_root)
        dept_health = [
            {"id": d.get("id", ""), "label": d.get("label", d.get("name", "")), "total": sum(1 for s in STAFF_DEFS if s.get("room") == d.get("id")), "active": sum(1 for s in STAFF_DEFS if s.get("room") == d.get("id") and agent_counts.get(s["id"], 0) > 0)}
            for d in DEPARTMENTS
        ]
        sq_dir = project_root / "harness" / "specs" / "squads"
        deliv_rows = [{"name": p.name, "artifact": f"squad:{p.name}"} for p in sorted(sq_dir.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True)[:6]] if sq_dir.is_dir() else []
        return {"configured": bool(co.get("configured")), "name": str(co.get("name") or ""), "stack": str(co.get("stack") or ""), "squads": list_squads(), "dept_health": dept_health, "deliverables": deliv_rows}
    except Exception:
        return {"configured": False, "name": "", "squads": [], "dept_health": []}


_UNIVERSAL_DIAG_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}


def _collect_v9_state(project_root: Path) -> dict[str, Any]:
    """Lightweight (<2ms) v9.0 runtime summary — never runs a cold AST scan on render."""
    try:
        from v9_core import V9_ENGINE_VERSION  # noqa: E402

        v9_dir = project_root / "harness" / "state" / "v9"
        ckpt_p = v9_dir / "checkpoint.json"
        last_run: dict[str, Any] = {"run_id": None, "status": "idle", "spent_usd": 0.0, "task_count": 0}
        if ckpt_p.is_file():
            ckpt = json.loads(ckpt_p.read_text(encoding="utf-8", errors="replace"))
            last_run = {
                "run_id": ckpt.get("run_id"),
                "status": ckpt.get("status", "idle"),
                "spent_usd": ckpt.get("spent_usd", 0.0),
                "task_count": len(ckpt.get("tasks") or {}),
            }
        aud_p = v9_dir / "audit.jsonl"
        aud_count = len(aud_p.read_text(encoding="utf-8", errors="replace").splitlines()) if aud_p.is_file() else 0
        mem_p = v9_dir / "memory.jsonl"
        mem_count = len(mem_p.read_text(encoding="utf-8", errors="replace").splitlines()) if mem_p.is_file() else 0
        return {
            "ok": True,
            "engine_version": V9_ENGINE_VERSION,
            "last_run": last_run,
            "audit_events": aud_count,
            "memory_events": mem_count,
        }
    except Exception:
        return {"ok": False, "engine_version": "unavailable", "last_run": {"status": "idle"}}


def _collect_universal_state(project_root: Path) -> dict[str, Any]:
    try:
        from harness_orchestrator import list_sessions  # noqa: E402
        from harness_universal_config import diagnose_ecosystem, load_universal_config  # noqa: E402

        cfg = load_universal_config(project_root)["config"]
        key = str(project_root.resolve())
        now_m = time.monotonic()
        cached = _UNIVERSAL_DIAG_CACHE.get(key)
        if cached is not None and (now_m - cached[0]) < 30.0:
            diag = cached[1]
        else:
            diag = diagnose_ecosystem(project_root, config=cfg, probe_local=False, probe_version=False)
            _UNIVERSAL_DIAG_CACHE[key] = (now_m, diag)
        sessions = list_sessions(project_root, limit=5)
        return {
            "mode": str(cfg.get("mode") or "auto"),
            "routing_strategy": str(cfg.get("routing_strategy") or "hybrid"),
            "primary_provider": str(cfg.get("primary_provider") or ""),
            "local_only": bool((cfg.get("privacy") or {}).get("local_only")),
            "recommended_mode": str(diag.get("recommended_mode") or "unconfigured"),
            "available_providers": list(diag.get("available_providers") or []),
            "available_agents": list(diag.get("available_agents") or []),
            "state_counts": dict(diag.get("state_counts") or {}),
            "recent_sessions": [
                {"session_id": s.get("session_id", ""), "status": s.get("status", ""), "completed": f"{s.get('completed_count', 0)}/{s.get('task_count', 0)}"}
                for s in sessions
            ],
        }
    except Exception:
        return {"mode": "auto", "routing_strategy": "hybrid", "primary_provider": "", "local_only": False, "recommended_mode": "unconfigured", "available_providers": [], "available_agents": [], "state_counts": {}, "recent_sessions": []}


def _collect_workspaces_list(project_root: Path, harness_root: Path) -> tuple[str, list[dict[str, Any]]]:
    pinned_ws = read_pinned_office_workspace()
    pinned_norm = os.path.normcase(str(pinned_ws)) if pinned_ws else ""
    cur_norm = os.path.normcase(str(project_root))
    ws_seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for item in [*read_recent_workspaces(limit=10), {"workspace": str(project_root), "name": project_root.name or str(project_root), "updated_at": ""}]:
        ws_val = str(item.get("workspace") or "").strip()
        if not ws_val:
            continue
        try:
            ws_res = str(Path(ws_val).resolve())
        except Exception:
            ws_res = ws_val
        norm = os.path.normcase(ws_res)
        if norm in ws_seen:
            continue
        ws_seen.add(norm)
        try:
            ws_la = read_live_activity(resolve_state_dir(Path(ws_res), harness_root))
            ws_live_active = bool(ws_la.get("status") in ("running", "thinking") and int(ws_la.get("stale_seconds", 999)) <= 45)
        except Exception:
            ws_live_active = False
        out.append({"workspace": ws_res, "name": str(item.get("name") or Path(ws_res).name or ws_res), "updated_at": str(item.get("updated_at") or ""), "active": norm == cur_norm, "pinned": bool(pinned_norm and norm == pinned_norm), "live_active": ws_live_active})
    return (str(pinned_ws) if pinned_ws else ""), out


def _seed_fallback_feed(project_root: Path, progress: dict[str, Any], progress_logs: list[str], cached_commits: list[tuple[str, str]], record_action: Any) -> None:
    for log_ln in progress_logs[-5:]:
        record_action(infer_role_from_text(log_ln), str(progress.get("updated") or ""), "progress", log_ln[:110], "PROGRESS.md", "Historial del repo")
    for cdate, cmsg in cached_commits:
        record_action(infer_role_from_text(cmsg), cdate, "commit", f"Commit: {cmsg[:85]}", "", "Historial del repo")
    try:
        recent_files: list[tuple[float, Path]] = []
        for base_sub in (project_root / "assets" / "office", project_root / "scripts", project_root):
            if base_sub.is_dir():
                for fp in base_sub.iterdir() if base_sub == project_root else base_sub.rglob("*"):
                    if fp.is_file() and fp.suffix in (".py", ".html", ".css", ".js", ".md"):
                        recent_files.append((fp.stat().st_mtime, fp))
        for mtime, fp in sorted(recent_files, reverse=True)[:5]:
            rel = fp.relative_to(project_root).as_posix()
            record_action(infer_role_from_text(rel), datetime.fromtimestamp(mtime, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "workspace", f"Archivo actualizado: {rel}", rel, "Historial del repo")
    except Exception:
        pass


def _compute_finops_and_health(
    project_root: Path,
    harness_root: Path,
    state_dir: Path,
    audit_events: list[dict[str, Any]],
    agent_counts: dict[str, int],
    aud: dict[str, Any],
    live_info: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    tier_to_model = {"T0": "Gemini 4 Hydrogen", "T1_fast": "Gemini Helium", "T1": "Gemini 4 Neon", "T2": "Gemini 4 Carbon", "T3": "Gemini 4 Carbon"}
    roster_mix = {m: 0 for m in ("Gemini 4 Hydrogen", "Gemini Helium", "Gemini 4 Neon", "Gemini 4 Carbon")}
    model_mix = dict(roster_mix)
    for si in STAFF_DEFS:
        ml = tier_to_model.get(si["tier"], "Gemini 4 Neon")
        roster_mix[ml] = roster_mix.get(ml, 0) + 1
        d_cnt = agent_counts.get(si["id"], 0)
        if d_cnt > 0:
            model_mix[ml] = model_mix.get(ml, 0) + d_cnt

    test_log = state_dir / "last-test-output.log"
    test_log_bytes = test_log.stat().st_size if test_log.is_file() else 0
    saved_test_bytes = max(sum(int(ev.get("saved_bytes") or 0) for ev in audit_events), max(0, test_log_bytes - min(test_log_bytes, 1400)))
    test_log_bytes = max(test_log_bytes, sum(int(ev.get("raw_bytes") or 0) for ev in audit_events))
    static_tokens_val = total_tokens_val = potential_savings_val = 0
    dup_plugin_active = False
    try:
        from harness_eco import audit_token_footprint, estimate_finops_usd  # noqa: E402

        ta_key = (str(project_root), str(harness_root))
        now_ta = time.monotonic()
        cached_ta = _TOKEN_AUDIT_CACHE.get(ta_key)
        if cached_ta is not None and (now_ta - cached_ta[0]) < 30.0:
            ta_live = cached_ta[1]
        else:
            ta_live = audit_token_footprint(project_root, harness_root)
            _TOKEN_AUDIT_CACHE[ta_key] = (now_ta, ta_live)
        static_tokens_val = int(ta_live.get("workspace_tokens_per_turn") or 0)
        total_tokens_val = int(ta_live.get("total_tokens_per_turn") or static_tokens_val)
        potential_savings_val = int(ta_live.get("potential_savings_tokens_per_turn") or 0)
        dup_plugin_active = bool(ta_live.get("duplicate_it_engine_lab", False))
        usd_summary = estimate_finops_usd(project_root)
    except Exception:
        usd_summary = {"est_actual_usd": 0.0, "est_all_carbon_usd": 0.0, "est_saved_usd": 0.0, "routing_saved_pct": 0.0}

    route_counts = aud["route_counts"]
    real_model_runs = aud["real_model_runs"]
    last_audit_ts = str(audit_events[-1].get("ts") or "") if audit_events else ""
    last_live_ts = str(live_info.get("updated_at") or "")
    live_stale = int(live_info.get("stale_seconds")) if last_live_ts else 999
    try:
        audit_stale = max(0, int((datetime.now(timezone.utc) - datetime.strptime(last_audit_ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)).total_seconds())) if last_audit_ts else 999
    except Exception:
        audit_stale = 999
    stale_secs = min(live_stale, audit_stale)

    finops = {
        "roster_mix": roster_mix, "model_mix": model_mix, "real_model_runs": real_model_runs,
        "route_model_mix": {"Gemini 4 Carbon [T2/T3]": route_counts["T2"] + route_counts["T3"], "Gemini 4 Neon [T1]": route_counts["T1"], "Gemini Helium [T1_fast]": route_counts["T1_fast"], "Gemini 4 Hydrogen [T0]": route_counts["T0"]},
        "test_log_bytes": test_log_bytes, "saved_test_bytes": saved_test_bytes, "est_saved_tokens": saved_test_bytes // 4,
        "static_tokens_per_turn": max(0, static_tokens_val), "total_tokens_per_turn": max(0, total_tokens_val),
        "potential_savings_tokens_per_turn": max(0, potential_savings_val), "duplicate_plugin_active": dup_plugin_active,
        "usd_summary": usd_summary,
    }
    health = {
        "hooks_alive": bool(live_info.get("updated_at") or audit_events) and stale_secs <= 300,
        "stale_seconds": stale_secs,
        "last_event_ts": last_audit_ts if (last_audit_ts and audit_stale <= live_stale) else (last_live_ts or last_audit_ts),
        "route_counts": route_counts,
        "recent_routes": list(reversed(aud["recent_routes"][-6:])),
        "real_subagent_runs": sum(v for k, v in real_model_runs.items() if k != "Orquestador [inherit]"),
    }
    return finops, health


def collect_office_state(project_root: Path, harness_root: Path) -> dict[str, Any]:
    project_root = project_root.resolve()
    harness_root = harness_root.resolve()
    state_dir = resolve_state_dir(project_root, harness_root)

    progress, progress_logs = parse_progress(state_dir / "PROGRESS.md")
    phase_num = int(progress.get("phase") or 0)
    slug = str(progress.get("slug") or "none")
    proj_name_raw = str(progress.get("project") or "none")
    is_protocol_active = proj_name_raw not in ("", "none") and slug not in ("", "none")
    git_branch, cached_commits = get_cached_git_info(project_root)
    display_name = proj_name_raw if is_protocol_active else f"{project_root.name or 'Workspace'} · Modo Tarea Rápida"
    live_info = read_live_activity(state_dir)

    spec_dir = project_root / "harness" / "specs" / "projects" / slug
    artifacts = [
        {"name": fn, "exists": slug != "none" and (spec_dir / fn).is_file() and (spec_dir / fn).stat().st_size > 0, "path": str(spec_dir / fn) if slug != "none" else ""}
        for fn in ("spec.md", "deployment.md", "plan.md", "tasks.md", "credentials.md", "test-plan.md", "runbook.md")
    ]
    tasks = parse_tasks(spec_dir / "tasks.md") if slug != "none" else []

    audit_events: list[dict[str, Any]] = []
    audit_file = state_dir / "audit.jsonl"
    if audit_file.is_file():
        for ln in audit_file.read_text(encoding="utf-8", errors="replace").splitlines()[-80:]:
            try:
                if ln.strip():
                    audit_events.append(json.loads(ln))
            except Exception:
                pass

    aud = _process_audit_events(audit_events)
    agent_counts, activity_feed = aud["agent_counts"], aud["activity_feed"]
    if len(activity_feed) < 6:
        _seed_fallback_feed(project_root, progress, progress_logs, cached_commits, aud["record_action"])

    last_five_agents = set(aud["recent_agents"][-5:])
    departments_out = [
        {**dept, "agents": [{**ag, "status": "active" if (phase_num in ag["phases"] or ag["id"] in last_five_agents) else ("standby" if agent_counts.get(ag["id"], 0) > 0 else "idle"), "dispatches": agent_counts.get(ag["id"], 0)} for ag in dept["agents"]]}
        for dept in DEPARTMENTS
    ]

    dec_file, les_file = state_dir / "DECISIONS.md", project_root / "harness" / "feedback" / "LESSONS.md"
    decisions = [ln[3:].strip() for ln in dec_file.read_text(encoding="utf-8", errors="replace").splitlines() if ln.startswith("## ")][-6:] if dec_file.is_file() else []
    lessons = [ln[2:].strip() for ln in les_file.read_text(encoding="utf-8", errors="replace").splitlines() if ln.startswith("- ")][-6:] if les_file.is_file() else []
    proj_restrict = project_root / "harness" / "restrictions" / "critical-actions.txt"
    policy = load_policy_summary(proj_restrict if proj_restrict.is_file() else (harness_root / "harness" / "restrictions" / "critical-actions.txt"))
    unverified_file, snapshot_file = state_dir / ".unverified", state_dir / "compact-snapshot.md"
    unverified = unverified_file.is_file() and unverified_file.stat().st_size > 0
    snapshot_text = snapshot_file.read_text(encoding="utf-8", errors="replace").strip() if snapshot_file.is_file() else ""
    skills_dir = (project_root / ".agents" / "skills") if (project_root / ".agents" / "skills").is_dir() else (harness_root / "skills")
    skills_count = len([p for p in skills_dir.iterdir() if p.is_dir()]) if skills_dir.is_dir() else 29
    finops, health_info = _compute_finops_and_health(project_root, harness_root, state_dir, audit_events, agent_counts, aud, live_info)
    proj_dir_root = project_root / "harness" / "specs" / "projects"
    projects_list = [
        {"slug": pd.name, "active": pd.name == slug, "spec": (pd / "spec.md").is_file(), "plan": (pd / "plan.md").is_file(), "tasks": (pd / "tasks.md").is_file()}
        for pd in (sorted(p for p in proj_dir_root.iterdir() if p.is_dir()) if proj_dir_root.is_dir() else [])
    ]
    ws_pinned_str, workspaces_list = _collect_workspaces_list(project_root, harness_root)

    return {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "company": _collect_company_state(project_root, agent_counts),
        "universal": _collect_universal_state(project_root),
        "v9": _collect_v9_state(project_root),
        "server_version": HARNESS_VERSION,
        "disk_version": read_disk_harness_version(harness_root),
        "workspace": str(project_root),
        "workspace_name": project_root.name or str(project_root),
        "workspace_pinned": ws_pinned_str,
        "workspaces_list": workspaces_list,
        "mode": "workspace" if (project_root / ".agents").is_dir() else "plugin",
        "control": _collect_control_state(project_root),
        "projects_list": projects_list,
        "project": {"name": proj_name_raw, "display_name": display_name, "is_protocol_active": is_protocol_active, "branch": git_branch, "slug": slug, "phase": phase_num, "phase_status": progress.get("phase_status", "idle"), "gates": progress.get("gates", {}), "next": progress.get("next", ""), "updated": progress.get("updated", ""), "logs": progress_logs},
        "live": live_info,
        "phases": PHASES_META,
        "departments": departments_out,
        "staff": build_staff_profiles(agent_counts, aud["agent_actions"], aud["agent_last_model"], aud["agent_last_effort"]),
        "artifacts": artifacts,
        "tasks": tasks,
        "audit": list(reversed(audit_events[-35:])),
        "activity_feed": list(reversed(activity_feed[-20:])),
        "metrics": {"skills_count": skills_count, "subagents_count": sum(1 for s in STAFF_DEFS if s.get("kind") == "subagent"), "roles_count": sum(1 for s in STAFF_DEFS if s.get("kind") == "role"), "staff_count": len(STAFF_DEFS), "policy_total": policy["total"], "policy_deny": policy["deny"], "policy_ask": policy["ask"], "guard_blocks": aud["guard_blocks"], "guard_asks": aud["guard_asks"], "commands_ok": aud["commands_ok"], "agent_runs": sum(agent_counts.values()), "unverified": unverified},
        "finops": finops,
        "runtime_telemetry": _get_cached_runtime_telemetry(),
        "health": health_info,
        "policy_rules": policy.get("rules", []),
        "decisions": decisions,
        "lessons": lessons,
        "snapshot": snapshot_text,
        "active_run": (__import__("harness_runs").get_active_run(project_root) if (project_root / "harness" / "state" / "runs.jsonl").is_file() else None),
    }


def build_staff_profiles(
    agent_counts: dict[str, int],
    agent_actions: dict[str, list[dict[str, str]]] | None = None,
    agent_last_model: dict[str, str] | None = None,
    agent_last_effort: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    actions_map = agent_actions or {}
    models_map = agent_last_model or {}
    efforts_map = agent_last_effort or {}
    out: list[dict[str, Any]] = []
    for item in STAFF_DEFS:
        hist = list(reversed(actions_map.get(item["id"], [])[-5:]))
        last_act = hist[0]["summary"] if hist else ""
        last_mod = models_map.get(item["id"], "") or (hist[0].get("model", "") if hist else "")
        last_eff = efforts_map.get(item["id"], "") or (hist[0].get("effort", "") if hist else "") or item.get("effort", "Medio")
        out.append(
            {
                **item,
                "dispatches": agent_counts.get(item["id"], 0),
                "last_action": last_act,
                "last_model": last_mod,
                "last_effort": last_eff,
                "recent_actions": hist,
            }
        )
    return out

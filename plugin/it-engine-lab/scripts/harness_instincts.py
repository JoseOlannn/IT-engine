#!/usr/bin/env python3
"""IT Engine Lab — Continuous Learning v2: Project & Global Atomic Instincts (Stdlib).

Manages atomic behavioral rules with confidence scoring [0.3, 0.9], project vs global
scoping, secret-safe export/import, and clustering (`evolve`) into draft skills/rules.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


MIN_CONF = 0.3
MAX_CONF = 0.9
PROMOTE_THRESHOLD = 0.7


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _clamp_conf(val: float) -> float:
    return round(min(MAX_CONF, max(MIN_CONF, float(val))), 2)


def _project_id(project_root: Path) -> str:
    return hashlib.sha256(str(project_root.resolve()).encode("utf-8", errors="replace")).hexdigest()[:12]


def _dirs(project_root: Path, global_dir: Path | None = None) -> tuple[Path, Path]:
    proj_d = project_root.resolve() / "harness" / "feedback" / "instincts"
    glob_d = global_dir.resolve() if global_dir is not None else (Path.home() / ".gemini" / "config" / "it-engine-lab" / "instincts")
    return proj_d, glob_d


def _check_secret(text: str) -> list[str]:
    try:
        from harness_secrets import detect_secrets_in_text

        return detect_secrets_in_text(text)
    except Exception:
        return []


def _parse_instinct(path: Path, default_scope: str) -> dict[str, Any] | None:
    if path.name.startswith("_"):
        return None
    try:
        txt = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    lines = txt.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    end_idx = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end_idx is None:
        return None

    fm: dict[str, str] = {}
    for ln in lines[1:end_idx]:
        if ":" not in ln or ln.lstrip().startswith("#"):
            continue
        k, v = ln.split(":", 1)
        val = v.strip()
        if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
            if val[0] == '"':
                try:
                    val = str(json.loads(val))
                except Exception:
                    val = val[1:-1]
            else:
                val = val[1:-1]
        fm[k.strip().lower()] = val

    body = "\n".join(lines[end_idx + 1 :]).strip()
    action = ""
    evidence_lines: list[str] = []
    section = ""
    for bl in body.splitlines():
        low = bl.strip().lower()
        if low.startswith("## action"):
            section = "action"
            continue
        if low.startswith("## evidence"):
            section = "evidence"
            continue
        if section == "action" and bl.strip():
            action = (action + " " + bl.strip()).strip()
        elif section == "evidence" and bl.strip().startswith("- "):
            evidence_lines.append(bl.strip()[2:].strip())

    try:
        conf = _clamp_conf(float(fm.get("confidence", "0.6")))
    except ValueError:
        conf = 0.6
    try:
        ev_cnt = max(1, int(fm.get("evidence_count", str(max(1, len(evidence_lines))))))
    except ValueError:
        ev_cnt = max(1, len(evidence_lines))

    return {
        "id": fm.get("id") or path.stem,
        "trigger": fm.get("trigger", ""),
        "action": action or body.splitlines()[0].strip() if body else "",
        "confidence": conf,
        "domain": fm.get("domain", "general") or "general",
        "scope": fm.get("scope", default_scope) or default_scope,
        "project_id": fm.get("project_id", ""),
        "evidence_count": ev_cnt,
        "evidence": evidence_lines,
        "updated": fm.get("updated", ""),
        "path": str(path),
    }


def _write_instinct(dst_dir: Path, rec: dict[str, Any]) -> Path:
    dst_dir.mkdir(parents=True, exist_ok=True)
    slug = rec["id"]
    path = dst_dir / f"{slug}.md"
    ev_items = rec.get("evidence") or [f"Recorded at {rec['updated']}"]
    ev_block = "\n".join(f"- {item}" for item in ev_items[-10:])
    content = (
        "---\n"
        f"id: {slug}\n"
        f"trigger: {json.dumps(rec['trigger'], ensure_ascii=False)}\n"
        f"confidence: {rec['confidence']:.2f}\n"
        f"domain: {rec['domain']}\n"
        f"scope: {rec['scope']}\n"
        f"project_id: {rec.get('project_id', '')}\n"
        f"evidence_count: {int(rec.get('evidence_count', 1))}\n"
        f"updated: {rec['updated']}\n"
        "---\n\n"
        f"# {slug}\n\n"
        "## Action\n"
        f"{rec['action']}\n\n"
        "## Evidence\n"
        f"{ev_block}\n"
    )
    path.write_text(content, encoding="utf-8", newline="\n")
    rec["path"] = str(path)
    return path


def list_instincts(project_root: Path, global_dir: Path | None = None) -> list[dict[str, Any]]:
    """List combined project + global instincts sorted by (-confidence, id)."""
    proj_d, glob_d = _dirs(project_root, global_dir)
    merged: dict[str, dict[str, Any]] = {}
    for scope_name, folder in (("global", glob_d), ("project", proj_d)):
        if not folder.is_dir():
            continue
        for fp in sorted(folder.glob("*.md")):
            parsed = _parse_instinct(fp, scope_name)
            if parsed is not None:
                merged[parsed["id"]] = parsed
    return sorted(merged.values(), key=lambda x: (-float(x["confidence"]), str(x["id"])))


def add_instinct(
    project_root: Path,
    instinct_id: str,
    trigger: str,
    action: str,
    domain: str = "general",
    confidence: float = 0.6,
    scope: str = "project",
    evidence: str = "",
    global_dir: Path | None = None,
) -> dict[str, Any]:
    """Create or update an atomic instinct in project or global scope."""
    slug = re.sub(r"[^a-z0-9-]+", "-", (instinct_id or "").strip().lower()).strip("-")
    if not slug or slug.startswith("_"):
        return {"ok": False, "error": "Invalid instinct id (use kebab-case)."}
    if not trigger.strip() or not action.strip():
        return {"ok": False, "error": "Both trigger and action are required."}
    combined = f"{trigger}\n{action}\n{evidence}"
    secrets = _check_secret(combined)
    if secrets:
        return {"ok": False, "error": f"Refusing instinct with potential secret ({', '.join(secrets)})."}

    sc = "global" if str(scope).strip().lower() == "global" else "project"
    proj_d, glob_d = _dirs(project_root, global_dir)
    dst_dir = glob_d if sc == "global" else proj_d
    rec = {
        "id": slug,
        "trigger": trigger.strip(),
        "action": action.strip(),
        "confidence": _clamp_conf(confidence),
        "domain": re.sub(r"[^a-z0-9-]+", "-", (domain or "general").strip().lower()).strip("-") or "general",
        "scope": sc,
        "project_id": "" if sc == "global" else _project_id(project_root),
        "evidence_count": 1,
        "evidence": [evidence.strip()] if evidence.strip() else [f"Added manually ({_utc_now()})"],
        "updated": _utc_now(),
    }
    _write_instinct(dst_dir, rec)
    return {"ok": True, "instinct": rec}


def reinforce_instinct(
    project_root: Path,
    instinct_id: str,
    delta: float = 0.1,
    note: str = "",
    global_dir: Path | None = None,
) -> dict[str, Any]:
    """Adjust confidence within [0.3, 0.9] and increment evidence_count."""
    slug = instinct_id.strip().lower()
    proj_d, glob_d = _dirs(project_root, global_dir)
    for sc, folder in (("project", proj_d), ("global", glob_d)):
        cand = folder / f"{slug}.md"
        if cand.is_file():
            rec = _parse_instinct(cand, sc)
            if rec is None:
                break
            rec["confidence"] = _clamp_conf(float(rec["confidence"]) + float(delta))
            rec["evidence_count"] = int(rec.get("evidence_count", 1)) + 1
            rec["updated"] = _utc_now()
            ev_list = list(rec.get("evidence") or [])
            ev_list.append(note.strip() or f"Reinforced ({delta:+.2f} -> {rec['confidence']:.2f}) at {rec['updated']}")
            rec["evidence"] = ev_list
            _write_instinct(folder, rec)
            return {"ok": True, "instinct": rec}
    return {"ok": False, "error": f"Instinct not found: {instinct_id}"}


def promote_instinct(
    project_root: Path,
    instinct_id: str,
    force: bool = False,
    global_dir: Path | None = None,
) -> dict[str, Any]:
    """Promote a project-scoped instinct to global storage when confidence >= 0.7 (or force=True)."""
    slug = instinct_id.strip().lower()
    proj_d, glob_d = _dirs(project_root, global_dir)
    src = proj_d / f"{slug}.md"
    if not src.is_file():
        return {"ok": False, "error": f"Project instinct not found: {instinct_id}"}
    rec = _parse_instinct(src, "project")
    if rec is None:
        return {"ok": False, "error": f"Unable to parse instinct: {instinct_id}"}
    if float(rec["confidence"]) < PROMOTE_THRESHOLD and not force:
        return {"ok": False, "error": f"Confidence {rec['confidence']:.2f} < {PROMOTE_THRESHOLD:.2f} (use --force to promote)."}

    promoted = dict(rec)
    promoted["scope"] = "global"
    promoted["updated"] = _utc_now()
    ev = list(promoted.get("evidence") or [])
    ev.append(f"Promoted from project {promoted.get('project_id') or project_root.name} at {promoted['updated']}")
    promoted["evidence"] = ev
    _write_instinct(glob_d, promoted)
    return {"ok": True, "instinct": promoted}


def export_instincts(
    project_root: Path,
    out_path: Path | None = None,
    global_dir: Path | None = None,
) -> dict[str, Any]:
    """Export non-secret instincts as portable JSON."""
    items = list_instincts(project_root, global_dir=global_dir)
    safe_items: list[dict[str, Any]] = []
    skipped_secrets = 0
    for it in items:
        blob = f"{it.get('trigger', '')}\n{it.get('action', '')}\n" + "\n".join(it.get("evidence") or [])
        if _check_secret(blob):
            skipped_secrets += 1
            continue
        clean = {k: v for k, v in it.items() if k != "path"}
        safe_items.append(clean)

    payload = {"version": "2.1", "exported_at": _utc_now(), "count": len(safe_items), "instincts": safe_items}
    out_file = out_path.resolve() if out_path else (project_root.resolve() / "harness" / "feedback" / "instincts-export.json")
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return {"ok": True, "path": str(out_file), "count": len(safe_items), "skipped_secrets": skipped_secrets}


def import_instincts(
    project_root: Path,
    src_path: Path,
    scope: str = "project",
    global_dir: Path | None = None,
) -> dict[str, Any]:
    """Import portable JSON instincts, rejecting any item that matches secret patterns."""
    if not src_path.is_file():
        return {"ok": False, "error": f"Import file not found: {src_path}"}
    try:
        data = json.loads(src_path.read_text(encoding="utf-8", errors="replace"))
    except Exception as exc:
        return {"ok": False, "error": f"Invalid JSON: {exc}"}
    raw_list = data.get("instincts") if isinstance(data, dict) else (data if isinstance(data, list) else [])
    if not isinstance(raw_list, list):
        return {"ok": False, "error": "Invalid instincts payload"}

    imported = 0
    skipped = 0
    for item in raw_list:
        if not isinstance(item, dict):
            skipped += 1
            continue
        res = add_instinct(
            project_root,
            str(item.get("id") or ""),
            str(item.get("trigger") or ""),
            str(item.get("action") or ""),
            domain=str(item.get("domain") or "general"),
            confidence=float(item.get("confidence") or 0.6),
            scope=scope,
            evidence="Imported from bundle",
            global_dir=global_dir,
        )
        if res.get("ok"):
            imported += 1
        else:
            skipped += 1
    return {"ok": True, "imported": imported, "skipped": skipped}


def evolve_instincts(
    project_root: Path,
    min_cluster: int = 3,
    min_confidence: float = PROMOTE_THRESHOLD,
    write_drafts: bool = False,
    global_dir: Path | None = None,
) -> dict[str, Any]:
    """Cluster high-confidence instincts by domain into skill/rule proposals."""
    items = [it for it in list_instincts(project_root, global_dir=global_dir) if float(it["confidence"]) >= min_confidence]
    clusters: dict[str, list[dict[str, Any]]] = {}
    for it in items:
        clusters.setdefault(str(it.get("domain") or "general"), []).append(it)

    proposals: list[dict[str, Any]] = []
    proj_d, _ = _dirs(project_root, global_dir)
    for dom, grp in sorted(clusters.items()):
        if len(grp) < min_cluster:
            continue
        sk_name = f"learned-{dom}"
        rules_md = "\n".join(f"- **{g['trigger']}**: {g['action']} (`conf={g['confidence']:.2f}`)" for g in grp)
        draft = f"---\nname: {sk_name}\ndescription: \"Reglas aprendidas para {dom}.\"\n---\n\n# {sk_name}\n\n{rules_md}\n"
        out_path = ""
        if write_drafts:
            proj_d.mkdir(parents=True, exist_ok=True)
            df = proj_d / f"_evolved-{dom}.md"
            df.write_text(draft, encoding="utf-8", newline="\n")
            out_path = str(df)
        proposals.append(
            {
                "domain": dom,
                "count": len(grp),
                "instinct_ids": [g["id"] for g in grp],
                "suggested_skill": sk_name,
                "draft_path": out_path,
                "draft_markdown": draft,
            }
        )
    return {"ok": True, "eligible_instincts": len(items), "proposals": proposals}


def top_instincts_snippet(
    project_root: Path,
    limit: int = 3,
    min_confidence: float = PROMOTE_THRESHOLD,
    max_bytes: int = 300,
    global_dir: Path | None = None,
) -> str:
    """Return an Ultra-Eco bounded snippet (<= max_bytes) of top active instincts."""
    items = [it for it in list_instincts(project_root, global_dir=global_dir) if float(it["confidence"]) >= min_confidence]
    if not items:
        return ""
    parts: list[str] = []
    for it in items[:limit]:
        candidate = f"{it['id']}({it['confidence']:.1f}): {it['action']}"
        joined = "[it-engine-lab][instincts] " + " | ".join([*parts, candidate])
        if len(joined.encode("utf-8")) > max_bytes:
            break
        parts.append(candidate)
    if not parts:
        return ""
    return "[it-engine-lab][instincts] " + " | ".join(parts)

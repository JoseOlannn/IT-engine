#!/usr/bin/env python3
"""IT Engine Lab v8.0.0 — Project Understanding Engine (0 LLM tokens, pure Python 3 stdlib).

Analyzes any repository read-only to discover languages, manifests, entry points,
monolith hotspots (>600 lines), test ratio, internal Python import fan-in, risks,
and actionable recommendations. Optionally writes a compact `REPO-INTEL.md`.
"""

from __future__ import annotations

import ast
import os
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SKIP_DIRS: frozenset[str] = frozenset({
    ".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build",
    ".next", ".nuxt", "target", ".pytest_cache", ".mypy_cache", ".ruff_cache",
})

EXT_LANG: dict[str, str] = {
    ".py": "Python", ".js": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript",
    ".ts": "TypeScript", ".tsx": "TypeScript", ".jsx": "JavaScript",
    ".go": "Go", ".rs": "Rust", ".java": "Java", ".kt": "Kotlin",
    ".cs": "C#", ".rb": "Ruby", ".php": "PHP", ".sql": "SQL",
    ".html": "HTML", ".css": "CSS", ".md": "Markdown", ".yaml": "YAML", ".yml": "YAML",
    ".json": "JSON", ".toml": "TOML", ".sh": "Shell", ".ps1": "PowerShell",
}

MANIFEST_NAMES: frozenset[str] = frozenset({
    "pyproject.toml", "requirements.txt", "package.json", "pnpm-lock.yaml",
    "package-lock.json", "yarn.lock", "go.mod", "Cargo.toml", "pom.xml",
    "build.gradle", "Dockerfile", "docker-compose.yml", "docker-compose.yaml",
})

ENTRY_NAMES: frozenset[str] = frozenset({
    "main.py", "app.py", "manage.py", "wsgi.py", "asgi.py", "server.py",
    "index.js", "index.ts", "server.js", "server.ts", "main.go", "main.rs",
    "Makefile", "harness_cli.py",
})


def analyze_repository(
    repo_root: Path,
    *,
    write_report: bool = False,
    out_path: Path | None = None,
) -> dict[str, Any]:
    """Perform fast, zero-token static architectural analysis of any repository."""
    root = repo_root.resolve()
    if not root.is_dir():
        return {"ok": False, "error": f"Repository directory not found: {root}"}

    lang_loc: Counter[str] = Counter()
    lang_files: Counter[str] = Counter()
    manifests: list[str] = []
    entry_points: list[str] = []
    hotspots: list[dict[str, Any]] = []
    py_stems: set[str] = set()
    py_files: list[Path] = []
    total_files = 0
    total_loc = 0
    test_files = 0
    has_ci = (root / ".github" / "workflows").is_dir()
    has_env_unignored = False
    has_tf = False

    for cur_root, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        rel_dir = Path(cur_root).relative_to(root)
        # Skip generated plugin mirror inside this repo to avoid double-counting
        if rel_dir.parts and rel_dir.parts[0] == "plugin":
            dirnames[:] = []
            continue
        for fn in sorted(filenames):
            fp = Path(cur_root) / fn
            rel = fp.relative_to(root).as_posix()
            total_files += 1
            if fn in MANIFEST_NAMES:
                manifests.append(rel)
            if fn in ENTRY_NAMES:
                entry_points.append(rel)
            if fn.endswith(".tf"):
                has_tf = True
            low = fn.lower()
            if "test" in low or low.startswith("spec_") or "/tests/" in f"/{rel.lower()}":
                test_files += 1

            ext = fp.suffix.lower()
            lang = EXT_LANG.get(ext)
            if not lang:
                continue
            try:
                loc = len(fp.read_text(encoding="utf-8", errors="ignore").splitlines())
            except Exception:
                loc = 0
            total_loc += loc
            lang_loc[lang] += loc
            lang_files[lang] += 1
            if loc > 600 and ext in {".py", ".js", ".ts", ".tsx", ".jsx", ".go", ".rs", ".java", ".kt", ".cs"}:
                hotspots.append({"path": rel, "lines": loc, "lang": lang})
            if ext == ".py":
                py_stems.add(fp.stem)
                py_files.append(fp)

    hotspots.sort(key=lambda h: h["lines"], reverse=True)

    # Local Python import fan-in
    fan_in: Counter[str] = Counter()
    for pf in py_files[:250]:
        try:
            tree = ast.parse(pf.read_text(encoding="utf-8", errors="ignore"))
        except Exception:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    if top in py_stems and top != pf.stem:
                        fan_in[top] += 1
            elif isinstance(node, ast.ImportFrom) and node.module:
                top = node.module.split(".")[0]
                if top in py_stems and top != pf.stem:
                    fan_in[top] += 1

    if (root / ".env").is_file():
        gi = root / ".gitignore"
        gi_txt = gi.read_text(encoding="utf-8", errors="ignore") if gi.is_file() else ""
        if ".env" not in gi_txt:
            has_env_unignored = True

    risks: list[str] = []
    recs: list[str] = []
    if has_env_unignored:
        risks.append("Archivo .env detectado sin regla en .gitignore (riesgo Art. IV).")
        recs.append("Agregar .env a .gitignore y mantener solo .env.example.")
    if any(m.endswith("package.json") for m in manifests) and not any(
        m.endswith(("package-lock.json", "pnpm-lock.yaml", "yarn.lock")) for m in manifests
    ):
        risks.append("package.json sin lockfile detectado (builds no reproducibles).")
        recs.append("Generar y commitear lockfile (npm/pnpm/yarn).")
    if not has_ci:
        risks.append("Sin pipelines CI en .github/workflows/.")
        recs.append("Agregar CI automático para tests, lint y escaneo de secretos.")
    if test_files == 0:
        risks.append("Sin archivos de prueba detectados.")
        recs.append("Añadir pruebas mínimas de contrato/regresión antes de refactors.")
    if hotspots:
        recs.append(f"Refactorizar progresivamente hotspots >600L (top: {hotspots[0]['path']} con {hotspots[0]['lines']}L).")
    if has_tf:
        recs.append("Ejecutar siempre terraform plan (dry-run) y gate humano antes de apply/destroy.")

    languages = [
        {"language": lang, "files": lang_files[lang], "lines": loc}
        for lang, loc in lang_loc.most_common(10)
    ]
    report: dict[str, Any] = {
        "ok": True,
        "repo": str(root),
        "repo_name": root.name,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "summary": {
            "total_files": total_files,
            "total_loc": total_loc,
            "test_files": test_files,
            "has_ci": has_ci,
            "hotspots_count": len(hotspots),
        },
        "languages": languages,
        "manifests": manifests[:20],
        "entry_points": entry_points[:20],
        "top_hotspots": hotspots[:10],
        "top_local_modules": [{"module": m, "imports": c} for m, c in fan_in.most_common(10)],
        "risks": risks,
        "recommendations": recs,
    }

    if write_report or out_path is not None:
        dest = out_path or (root / "harness" / "state" / "REPO-INTEL.md")
        dest.parent.mkdir(parents=True, exist_ok=True)
        md_lines = [
            f"# Repository Intelligence — {root.name}",
            "",
            f"- **Generado:** {report['generated_at']} (`0` tokens LLM)",
            f"- **Archivos:** {total_files} · **LOC:** {total_loc:,} · **Tests:** {test_files} · **CI:** {'si' if has_ci else 'no'}",
            "",
            "## Lenguajes Principales",
            *[f"- {row['language']}: {row['files']} archivos ({row['lines']:,} líneas)" for row in languages[:6]],
            "",
            "## Manifiestos y Puntos de Entrada",
            f"- Manifiestos: {', '.join(manifests[:10]) or 'ninguno'}",
            f"- Entry points: {', '.join(entry_points[:10]) or 'ninguno'}",
            "",
            "## Hotspots (>600 líneas)",
            *([f"- `{h['path']}` ({h['lines']} L)" for h in hotspots[:8]] or ["- Ninguno"]),
            "",
            "## Riesgos y Recomendaciones",
            *([f"- [RIESGO] {r}" for r in risks] or ["- Sin riesgos críticos detectados"]),
            *([f"- [ACCION] {r}" for r in recs] or []),
            "",
        ]
        dest.write_text("\n".join(md_lines), encoding="utf-8", newline="\n")
        report["report_path"] = str(dest)

    return report

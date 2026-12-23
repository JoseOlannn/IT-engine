#!/usr/bin/env python3
"""IT Engine Lab — Project Intel Repository Scanner & Framework Detector.

Pure Python 3 stdlib, zero LLM tokens. Depends only on `intel_impact`.
"""

from __future__ import annotations

import ast
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from intel_impact import (
        JS_TS_EXTS,
        _extract_js_ts_imports,
        _is_test_file,
        _load_js_ts_config,
        _read_json_safe,
        _read_text_safe,
        _resolve_js_ts_spec,
        _walk_repo_files,
    )
except ImportError:
    from .intel_impact import (
        JS_TS_EXTS,
        _extract_js_ts_imports,
        _is_test_file,
        _load_js_ts_config,
        _read_json_safe,
        _read_text_safe,
        _resolve_js_ts_spec,
        _walk_repo_files,
    )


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
    "build.gradle", "build.gradle.kts", "Dockerfile", "docker-compose.yml", "docker-compose.yaml",
})

ENTRY_NAMES: frozenset[str] = frozenset({
    "main.py", "app.py", "manage.py", "wsgi.py", "asgi.py", "server.py",
    "index.js", "index.ts", "server.js", "server.ts", "main.go", "main.rs",
    "Makefile", "harness_cli.py",
})


def detect_frameworks(repo_root: Path) -> list[dict[str, Any]]:
    """Detect common web/backend/systems frameworks from manifests and config files."""
    root = repo_root.resolve()
    found: dict[str, list[str]] = defaultdict(list)

    def _add(name: str, evidence: str) -> None:
        if evidence not in found[name]:
            found[name].append(evidence)

    # 1. JS/TS ecosystem (package.json + framework config files)
    pkg = _read_json_safe(root / "package.json")
    js_deps: set[str] = set()
    for sec in ("dependencies", "devDependencies", "peerDependencies"):
        sec_map = pkg.get(sec)
        if isinstance(sec_map, dict):
            js_deps.update(str(k).lower() for k in sec_map.keys())

    if "react" in js_deps or "react-dom" in js_deps:
        _add("React", "package.json:react")
    if "next" in js_deps:
        _add("Next.js", "package.json:next")
    for cfg in ("next.config.js", "next.config.mjs", "next.config.ts", "next.config.cjs"):
        if (root / cfg).is_file():
            _add("Next.js", cfg)
    if "vue" in js_deps or "nuxt" in js_deps:
        _add("Vue", "package.json:vue/nuxt")
    for cfg in ("vue.config.js", "vue.config.cjs", "nuxt.config.js", "nuxt.config.ts"):
        if (root / cfg).is_file():
            _add("Vue", cfg)
    if "@angular/core" in js_deps:
        _add("Angular", "package.json:@angular/core")
    if (root / "angular.json").is_file():
        _add("Angular", "angular.json")
    if "express" in js_deps:
        _add("Express", "package.json:express")
    if "@nestjs/core" in js_deps:
        _add("NestJS", "package.json:@nestjs/core")
    if (root / "nest-cli.json").is_file():
        _add("NestJS", "nest-cli.json")

    # 2. Python ecosystem (pyproject.toml, requirements*.txt, manage.py)
    py_manifest_texts: list[tuple[str, str]] = []
    if (root / "pyproject.toml").is_file():
        py_manifest_texts.append(("pyproject.toml", _read_text_safe(root / "pyproject.toml").lower()))
    for req_f in sorted(root.glob("requirements*.txt")):
        py_manifest_texts.append((req_f.name, _read_text_safe(req_f).lower()))
    if (root / "manage.py").is_file():
        _add("Django", "manage.py")
    for m_name, txt in py_manifest_texts:
        if re.search(r"\bdjango\b", txt):
            _add("Django", m_name)
        if re.search(r"\bfastapi\b", txt):
            _add("FastAPI", m_name)
        if re.search(r"\bflask\b", txt):
            _add("Flask", m_name)

    # 3. Java/Kotlin Spring (pom.xml, build.gradle, build.gradle.kts)
    for jvm_f in ("pom.xml", "build.gradle", "build.gradle.kts"):
        p_jvm = root / jvm_f
        if p_jvm.is_file():
            txt = _read_text_safe(p_jvm).lower()
            if "springframework" in txt or "spring-boot" in txt:
                _add("Spring", jvm_f)

    # 4. Go & Rust
    if (root / "go.mod").is_file():
        _add("Go", "go.mod")
    if (root / "Cargo.toml").is_file():
        _add("Rust", "Cargo.toml")

    order = (
        "React", "Next.js", "Vue", "Angular", "Django", "FastAPI",
        "Flask", "Express", "NestJS", "Spring", "Go", "Rust",
    )
    return [{"name": fw, "evidence": found[fw]} for fw in order if fw in found]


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
    js_ts_files: list[Path] = []
    all_rel_set: set[str] = set()
    total_files = 0
    total_loc = 0
    test_files = 0
    has_ci = (root / ".github" / "workflows").is_dir()
    has_env_unignored = False
    has_tf = False

    for fp in _walk_repo_files(root):
        rel = fp.relative_to(root).as_posix()
        fn = fp.name
        all_rel_set.add(rel)
        total_files += 1
        if fn in MANIFEST_NAMES:
            manifests.append(rel)
        if fn in ENTRY_NAMES:
            entry_points.append(rel)
        if fn.endswith(".tf"):
            has_tf = True
        if _is_test_file(rel):
            test_files += 1

        ext = fp.suffix.lower()
        lang = EXT_LANG.get(ext)
        if not lang:
            continue
        loc = len(_read_text_safe(fp).splitlines())
        total_loc += loc
        lang_loc[lang] += loc
        lang_files[lang] += 1
        if loc > 600 and ext in {".py", ".js", ".ts", ".tsx", ".jsx", ".go", ".rs", ".java", ".kt", ".cs"}:
            hotspots.append({"path": rel, "lines": loc, "lang": lang})
        if ext == ".py":
            py_stems.add(fp.stem)
            py_files.append(fp)
        elif ext in JS_TS_EXTS:
            js_ts_files.append(fp)

    hotspots.sort(key=lambda h: h["lines"], reverse=True)
    frameworks = detect_frameworks(root)
    js_cfg = _load_js_ts_config(root)

    # Local Python import fan-in
    fan_in: Counter[str] = Counter()
    for pf in py_files[:250]:
        try:
            tree = ast.parse(_read_text_safe(pf))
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

    # Local JS/TS import fan-in
    js_fan_in: Counter[str] = Counter()
    for jf in js_ts_files[:250]:
        static_specs, _ = _extract_js_ts_imports(_read_text_safe(jf))
        rel_self = jf.relative_to(root).as_posix()
        for spec in static_specs:
            resolved, _ = _resolve_js_ts_spec(spec, jf, root, all_rel_set, js_cfg)
            if resolved and resolved != rel_self:
                js_fan_in[resolved] += 1

    if (root / ".env").is_file():
        gi = root / ".gitignore"
        gi_txt = _read_text_safe(gi) if gi.is_file() else ""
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
            "frameworks_count": len(frameworks),
        },
        "languages": languages,
        "frameworks": frameworks,
        "framework_configs": js_cfg["configs_detected"],
        "manifests": manifests[:20],
        "entry_points": entry_points[:20],
        "top_hotspots": hotspots[:10],
        "top_local_modules": [{"module": m, "imports": c} for m, c in fan_in.most_common(10)],
        "top_js_ts_modules": [{"module": m, "imports": c} for m, c in js_fan_in.most_common(10)],
        "risks": risks,
        "recommendations": recs,
    }

    if write_report or out_path is not None:
        dest = out_path or (root / "harness" / "state" / "REPO-INTEL.md")
        dest.parent.mkdir(parents=True, exist_ok=True)
        fw_line = ", ".join(f"{fw['name']} ({'/'.join(fw['evidence'][:2])})" for fw in frameworks) or "ninguno detectado"
        md_lines = [
            f"# Repository Intelligence — {root.name}",
            "",
            f"- **Generado:** {report['generated_at']} (`0` tokens LLM)",
            f"- **Archivos:** {total_files} · **LOC:** {total_loc:,} · **Tests:** {test_files} · **CI:** {'si' if has_ci else 'no'}",
            "",
            "## Lenguajes Principales",
            *[f"- {row['language']}: {row['files']} archivos ({row['lines']:,} líneas)" for row in languages[:6]],
            "",
            "## Frameworks Detectados",
            f"- {fw_line}",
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

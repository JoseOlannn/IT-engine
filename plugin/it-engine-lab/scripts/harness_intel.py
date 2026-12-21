#!/usr/bin/env python3
"""IT Engine Lab v8.1.0 — Project Understanding Engine v2 & Change Impact Analyzer.

Zero-token, pure Python 3 stdlib static analyzer for any repository:
  - Discovers languages, frameworks (React, Next.js, Vue, Angular, Django, FastAPI,
    Flask, Express, NestJS, Spring, Go, Rust), manifests, entry points, monolith
    hotspots (>600 lines), local Python & JS/TS import fan-in, risks & recommendations.
  - `analyze_impact()` (`it-engine impact <file>`) classifies dependents into:
      * confirmed_dependents  (exact static AST / relative / tsconfig-jsconfig alias)
      * inferred_dependents   (2-hop transitive, framework-config alias, heuristic ref)
      * unknown_dependencies  (dynamic import/require, importlib, unresolved alias)
    and identifies candidate tests while explicitly stating `is_exhaustive = False`.
"""

from __future__ import annotations

import ast
import json
import os
import re
from collections import Counter, defaultdict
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

JS_TS_EXTS: tuple[str, ...] = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs")
CODE_EXTS: frozenset[str] = frozenset({".py", *JS_TS_EXTS})

MANIFEST_NAMES: frozenset[str] = frozenset({
    "pyproject.toml", "requirements.txt", "package.json", "pnpm-lock.yaml",
    "package-lock.json", "yarn.lock", "go.mod", "Cargo.toml", "pom.xml",
    "build.gradle", "build.gradle.kts", "Dockerfile", "docker-compose.yml", "docker-compose.yaml",
})

FRAMEWORK_CONFIG_NAMES: frozenset[str] = frozenset({
    "tsconfig.json", "jsconfig.json", "angular.json", "nest-cli.json",
    "next.config.js", "next.config.mjs", "next.config.ts", "next.config.cjs",
    "vite.config.js", "vite.config.mjs", "vite.config.ts", "vite.config.cjs",
    "nuxt.config.js", "nuxt.config.ts", "vue.config.js", "vue.config.cjs",
    "webpack.config.js", "webpack.config.cjs", "webpack.config.mjs",
    "manage.py",
})

ENTRY_NAMES: frozenset[str] = frozenset({
    "main.py", "app.py", "manage.py", "wsgi.py", "asgi.py", "server.py",
    "index.js", "index.ts", "server.js", "server.ts", "main.go", "main.rs",
    "Makefile", "harness_cli.py",
})

_JS_COMMENT_RE = re.compile(r"//[^\n]*|/\*[\s\S]*?\*/")
_JSONC_TRAILING_COMMA_RE = re.compile(r",\s*([}\]])")
_JS_STATIC_FROM_RE = re.compile(r"""(?:^|[\n;])\s*(?:import|export)\s+(?:type\s+)?(?:[\s\S]{0,160}?\s+from\s+)?['"]([^'"]+)['"]""")
_JS_REQUIRE_STATIC_RE = re.compile(r"""\brequire\s*\(\s*['"]([^'"]+)['"]\s*\)""")
_JS_IMPORT_DYNAMIC_RE = re.compile(r"""\bimport\s*\(\s*([^)]+?)\s*\)""")
_JS_REQUIRE_DYNAMIC_RE = re.compile(r"""\brequire\s*\(\s*([^)]+?)\s*\)""")
_PY_DYNAMIC_IMPORT_RE = re.compile(r"""\b(?:importlib\.import_module|__import__)\s*\(\s*([^)]+?)\s*\)""")
_VITE_ALIAS_RE = re.compile(r"""['"]([@#~][^'"]*|src|app|lib|components)['"]\s*:\s*(?:path\.resolve\([^,]+,\s*)?['"]([^'"]+)['"]""")


def _strip_jsonc(raw: str) -> str:
    no_comments = _JS_COMMENT_RE.sub("", raw)
    return _JSONC_TRAILING_COMMA_RE.sub(r"\1", no_comments)


def _read_text_safe(fp: Path) -> str:
    try:
        return fp.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def _read_json_safe(fp: Path, *, jsonc: bool = False) -> dict[str, Any]:
    if not fp.is_file():
        return {}
    raw = _read_text_safe(fp)
    if jsonc:
        raw = _strip_jsonc(raw)
    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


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


def _load_js_ts_config(repo_root: Path) -> dict[str, Any]:
    """Load confirmed aliases (tsconfig/jsconfig/package.json) and inferred framework aliases."""
    root = repo_root.resolve()
    confirmed_paths: list[tuple[str, list[str], str]] = []
    inferred_aliases: list[tuple[str, str, str]] = []
    base_url = ""
    configs_detected: list[str] = []

    for cfg_name in ("tsconfig.json", "jsconfig.json"):
        cfg_p = root / cfg_name
        if not cfg_p.is_file():
            continue
        configs_detected.append(cfg_name)
        data = _read_json_safe(cfg_p, jsonc=True)
        co = data.get("compilerOptions")
        if not isinstance(co, dict):
            continue
        if isinstance(co.get("baseUrl"), str) and not base_url:
            base_url = co["baseUrl"].strip()
        paths_map = co.get("paths")
        if isinstance(paths_map, dict):
            for pat, targets in paths_map.items():
                if isinstance(pat, str) and isinstance(targets, list):
                    clean_targets = [str(t) for t in targets if isinstance(t, str)]
                    if clean_targets:
                        confirmed_paths.append((pat, clean_targets, cfg_name))

    pkg = _read_json_safe(root / "package.json")
    pkg_imports = pkg.get("imports")
    if isinstance(pkg_imports, dict):
        for pat, target in pkg_imports.items():
            if isinstance(pat, str) and isinstance(target, str):
                confirmed_paths.append((pat, [target], "package.json#imports"))
            elif isinstance(pat, str) and isinstance(target, dict):
                default_t = target.get("default")
                if isinstance(default_t, str):
                    confirmed_paths.append((pat, [default_t], "package.json#imports"))

    for fw_cfg in sorted(FRAMEWORK_CONFIG_NAMES):
        if fw_cfg in ("tsconfig.json", "jsconfig.json", "manage.py"):
            continue
        fp = root / fw_cfg
        if not fp.is_file():
            continue
        configs_detected.append(fw_cfg)
        if fw_cfg.startswith(("vite.config.", "webpack.config.", "next.config.", "nuxt.config.")):
            txt = _read_text_safe(fp)
            for m in _VITE_ALIAS_RE.finditer(txt):
                inferred_aliases.append((m.group(1), m.group(2), fw_cfg))

    return {
        "base_url": base_url,
        "confirmed_paths": confirmed_paths,
        "inferred_aliases": inferred_aliases,
        "configs_detected": configs_detected,
    }


def _extract_js_ts_imports(src: str) -> tuple[list[str], list[str]]:
    """Extract static import specifiers and dynamic import/require expressions from JS/TS."""
    cleaned = _JS_COMMENT_RE.sub("", src)
    static_specs: list[str] = []
    seen_s: set[str] = set()
    for rx in (_JS_STATIC_FROM_RE, _JS_REQUIRE_STATIC_RE):
        for m in rx.finditer(cleaned):
            spec = m.group(1).strip()
            if spec and spec not in seen_s:
                seen_s.add(spec)
                static_specs.append(spec)

    dynamic_exprs: list[str] = []
    seen_d: set[str] = set()
    for rx in (_JS_IMPORT_DYNAMIC_RE, _JS_REQUIRE_DYNAMIC_RE):
        for m in rx.finditer(cleaned):
            expr = m.group(1).strip()
            if not expr:
                continue
            # Exclude pure string literal require('foo') (already handled as static),
            # but keep dynamic import('foo') or any variable/template expression.
            is_literal = len(expr) >= 2 and expr[0] == expr[-1] and expr[0] in ("'", '"')
            if rx is _JS_REQUIRE_DYNAMIC_RE and is_literal:
                continue
            if expr not in seen_d:
                seen_d.add(expr)
                dynamic_exprs.append(expr[:100])
    return static_specs, dynamic_exprs


def _probe_js_ts_file(candidate: Path, file_set: set[str], root: Path) -> str | None:
    """Resolve a candidate JS/TS path to a tracked relative posix file path if present."""
    candidates: list[Path] = [candidate]
    if candidate.suffix.lower() not in JS_TS_EXTS:
        for ext in JS_TS_EXTS:
            candidates.append(Path(f"{candidate}{ext}"))
        for ext in JS_TS_EXTS:
            candidates.append(candidate / f"index{ext}")
    for cand in candidates:
        try:
            rel = cand.resolve().relative_to(root).as_posix()
        except Exception:
            continue
        if rel in file_set:
            return rel
    return None


def _resolve_js_ts_spec(
    spec: str,
    importer_path: Path,
    root: Path,
    file_set: set[str],
    js_cfg: dict[str, Any],
) -> tuple[str | None, str]:
    """Resolve a JS/TS import specifier. Returns (rel_path_or_None, confidence_kind)."""
    if spec.startswith(("./", "../")):
        resolved = _probe_js_ts_file(importer_path.parent / spec, file_set, root)
        return (resolved, "confirmed_relative") if resolved else (None, "unresolved_relative")

    base_dir = (root / js_cfg["base_url"]) if js_cfg.get("base_url") else root

    # 1. Confirmed paths from tsconfig.json / jsconfig.json / package.json#imports
    for pat, targets, source_cfg in js_cfg.get("confirmed_paths") or []:
        if pat.endswith("/*") and spec.startswith(pat[:-1]):
            rest = spec[len(pat) - 1:]
            for tgt in targets:
                mapped = tgt[:-1] + rest if tgt.endswith("/*") else tgt
                resolved = _probe_js_ts_file(base_dir / mapped, file_set, root)
                if resolved:
                    return resolved, f"confirmed_alias:{source_cfg}"
        elif spec == pat:
            for tgt in targets:
                resolved = _probe_js_ts_file(base_dir / tgt, file_set, root)
                if resolved:
                    return resolved, f"confirmed_alias:{source_cfg}"

    # 2. Inferred aliases extracted from vite/webpack/next/nuxt config files
    for alias_key, alias_tgt, fw_cfg in js_cfg.get("inferred_aliases") or []:
        if spec == alias_key or spec.startswith(f"{alias_key}/"):
            suffix = spec[len(alias_key):].lstrip("/")
            base_alias = root / alias_tgt.lstrip("./")
            resolved = _probe_js_ts_file(base_alias / suffix if suffix else base_alias, file_set, root)
            if resolved:
                return resolved, f"inferred_alias:{fw_cfg}"

    # 3. Fallback baseUrl resolution when baseUrl is set
    if js_cfg.get("base_url") and not spec.startswith(("@", "#")):
        resolved = _probe_js_ts_file(base_dir / spec, file_set, root)
        if resolved:
            return resolved, "confirmed_base_url"

    # 4. Potential unresolved alias (e.g. @/foo, ~/foo, #foo)
    if spec.startswith(("@/", "~/", "#")):
        return None, "unresolved_alias"
    return None, "external"


def _resolve_py_imports(
    pf: Path,
    root: Path,
    py_by_module: dict[str, str],
    py_by_stem: dict[str, list[str]],
) -> tuple[list[tuple[str, str]], list[str]]:
    """Return (confirmed_targets_with_kind, dynamic_import_exprs) for a Python file."""
    src = _read_text_safe(pf)
    confirmed: list[tuple[str, str]] = []
    dynamic_exprs: list[str] = []
    try:
        tree = ast.parse(src)
    except Exception:
        return confirmed, dynamic_exprs

    rel_parts = list(pf.relative_to(root).with_suffix("").parts)
    if rel_parts and rel_parts[-1] == "__init__":
        pkg_parts = rel_parts[:-1]
    else:
        pkg_parts = rel_parts[:-1]

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                mod = alias.name
                if mod in py_by_module:
                    confirmed.append((py_by_module[mod], "confirmed_py_import"))
                else:
                    top = mod.split(".")[0]
                    if top in py_by_module:
                        confirmed.append((py_by_module[top], "confirmed_py_import"))
        elif isinstance(node, ast.ImportFrom):
            if node.level and node.level > 0:
                up = node.level - 1
                base_parts = pkg_parts[: max(0, len(pkg_parts) - up)]
                if node.module:
                    cand_mod = ".".join([*base_parts, node.module])
                    if cand_mod in py_by_module:
                        confirmed.append((py_by_module[cand_mod], "confirmed_py_relative"))
                    else:
                        for alias in node.names:
                            sub_mod = f"{cand_mod}.{alias.name}"
                            if sub_mod in py_by_module:
                                confirmed.append((py_by_module[sub_mod], "confirmed_py_relative"))
                else:
                    for alias in node.names:
                        cand_mod = ".".join([*base_parts, alias.name])
                        if cand_mod in py_by_module:
                            confirmed.append((py_by_module[cand_mod], "confirmed_py_relative"))
            elif node.module:
                if node.module in py_by_module:
                    confirmed.append((py_by_module[node.module], "confirmed_py_import"))
                else:
                    # Handle `from pkg import mod`
                    matched_sub = False
                    for alias in node.names:
                        sub_mod = f"{node.module}.{alias.name}"
                        if sub_mod in py_by_module:
                            confirmed.append((py_by_module[sub_mod], "confirmed_py_import"))
                            matched_sub = True
                    if not matched_sub:
                        top = node.module.split(".")[0]
                        if top in py_by_module:
                            confirmed.append((py_by_module[top], "confirmed_py_import"))
                        elif len(py_by_stem.get(node.module.split(".")[-1], [])) == 1:
                            confirmed.append((py_by_stem[node.module.split(".")[-1]][0], "confirmed_py_stem"))

    for m in _PY_DYNAMIC_IMPORT_RE.finditer(src):
        expr = m.group(1).strip()[:100]
        if expr:
            dynamic_exprs.append(expr)
    return confirmed, dynamic_exprs


def _is_test_file(rel_posix: str) -> bool:
    low = rel_posix.lower()
    name = low.rsplit("/", 1)[-1]
    return (
        "test" in name
        or name.startswith("spec_")
        or ".spec." in name
        or ".test." in name
        or "/tests/" in f"/{low}"
        or "/__tests__/" in f"/{low}"
    )


def _walk_repo_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for cur_root, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        rel_dir = Path(cur_root).relative_to(root)
        # Skip generated plugin mirror inside this repo to avoid double-counting
        if rel_dir.parts and rel_dir.parts[0] == "plugin":
            dirnames[:] = []
            continue
        for fn in sorted(filenames):
            files.append(Path(cur_root) / fn)
    return files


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


def analyze_impact(repo_root: Path, target_file: str | Path) -> dict[str, Any]:
    """Analyze likely impacted files & candidate tests for a target source file.

    Distinguishes explicitly between:
      - confirmed_dependents: direct static imports resolved unambiguously
      - inferred_dependents: 2-hop transitive dependents, framework-config aliases, heuristic refs
      - unknown_dependencies: dynamic imports/requires or unresolved aliases
    Always reports `is_exhaustive = False`.
    """
    root = repo_root.resolve()
    if not root.is_dir():
        return {"ok": False, "error": f"Repository directory not found: {root}"}

    raw_t = Path(target_file)
    target_path = raw_t.resolve() if raw_t.is_absolute() else (root / raw_t).resolve()
    if not target_path.is_file():
        return {"ok": False, "error": f"Target file not found: {target_file}"}
    try:
        target_rel = target_path.relative_to(root).as_posix()
    except ValueError:
        return {"ok": False, "error": f"Target file is outside repository root: {target_file}"}

    all_files = _walk_repo_files(root)
    all_rel_set = {fp.relative_to(root).as_posix() for fp in all_files}
    code_files = [fp for fp in all_files if fp.suffix.lower() in CODE_EXTS]

    py_by_module: dict[str, str] = {}
    py_by_stem: dict[str, list[str]] = defaultdict(list)
    for fp in code_files:
        if fp.suffix.lower() != ".py":
            continue
        rel_p = fp.relative_to(root)
        rel_posix = rel_p.as_posix()
        mod_parts = list(rel_p.with_suffix("").parts)
        if mod_parts and mod_parts[-1] == "__init__":
            mod_parts = mod_parts[:-1]
        if mod_parts:
            py_by_module[".".join(mod_parts)] = rel_posix
        py_by_stem[fp.stem].append(rel_posix)

    js_cfg = _load_js_ts_config(root)

    # Build reverse dependency graph: target -> [(importer, kind), ...]
    confirmed_rev: dict[str, list[tuple[str, str]]] = defaultdict(list)
    inferred_rev: dict[str, list[tuple[str, str]]] = defaultdict(list)
    unknown_deps: list[dict[str, str]] = []

    target_stem = target_path.stem
    target_stem_low = target_stem.lower()
    target_name_low = target_path.name.lower()
    target_no_ext = target_path.with_suffix("").relative_to(root).as_posix()
    target_stem_re = re.compile(rf"\b{re.escape(target_stem)}\b") if len(target_stem) >= 3 else None

    for fp in code_files:
        rel_posix = fp.relative_to(root).as_posix()
        if rel_posix == target_rel:
            continue
        ext = fp.suffix.lower()
        if ext == ".py":
            c_edges, dyn_exprs = _resolve_py_imports(fp, root, py_by_module, py_by_stem)
            seen_t: set[str] = set()
            for tgt, kind in c_edges:
                if tgt not in seen_t:
                    seen_t.add(tgt)
                    confirmed_rev[tgt].append((rel_posix, kind))
            for expr in dyn_exprs:
                if target_stem_low in expr.lower() or target_rel.lower() in expr.lower():
                    unknown_deps.append({"path": rel_posix, "kind": "dynamic_py_import", "detail": expr})
                else:
                    unknown_deps.append({"path": rel_posix, "kind": "dynamic_py_import_unscoped", "detail": expr})
        else:
            src = _read_text_safe(fp)
            static_specs, dyn_exprs = _extract_js_ts_imports(src)
            for spec in static_specs:
                resolved, kind = _resolve_js_ts_spec(spec, fp, root, all_rel_set, js_cfg)
                if resolved and resolved != rel_posix:
                    if kind.startswith("confirmed_"):
                        confirmed_rev[resolved].append((rel_posix, kind))
                    else:
                        inferred_rev[resolved].append((rel_posix, kind))
                elif kind == "unresolved_alias":
                    if spec.endswith((f"/{target_stem}", target_stem)) or target_no_ext.endswith(spec.lstrip("@~#/")):
                        unknown_deps.append({"path": rel_posix, "kind": "unresolved_alias", "detail": spec})
            for expr in dyn_exprs:
                if target_stem_low in expr.lower() or target_name_low in expr.lower():
                    unknown_deps.append({"path": rel_posix, "kind": "dynamic_js_import", "detail": expr})
                elif any(tok in expr for tok in ("$", "+", "`", "[")) or not (expr.startswith(("'", '"')) and expr.endswith(("'", '"'))):
                    unknown_deps.append({"path": rel_posix, "kind": "dynamic_js_import_unscoped", "detail": expr})

    confirmed_map: dict[str, str] = {}
    for imp, kind in confirmed_rev.get(target_rel, []):
        confirmed_map.setdefault(imp, kind)

    inferred_map: dict[str, str] = {}
    for imp, kind in inferred_rev.get(target_rel, []):
        if imp not in confirmed_map:
            inferred_map.setdefault(imp, kind)

    # 2-hop transitive dependents of confirmed direct dependents
    for direct_imp in list(confirmed_map.keys()):
        for hop2, _ in confirmed_rev.get(direct_imp, []):
            if hop2 != target_rel and hop2 not in confirmed_map and hop2 not in inferred_map:
                inferred_map[hop2] = f"transitive_via:{direct_imp}"

    # Heuristic stem references in code/test files not already confirmed/inferred
    if target_stem_re is not None and target_stem_low not in ("index", "main", "app", "utils", "config", "init", "__init__"):
        for fp in code_files:
            rel_posix = fp.relative_to(root).as_posix()
            if rel_posix == target_rel or rel_posix in confirmed_map or rel_posix in inferred_map:
                continue
            txt = _read_text_safe(fp)
            if target_stem_re.search(txt):
                inferred_map[rel_posix] = "heuristic_stem_ref"

    confirmed_dependents = [{"path": p, "kind": k} for p, k in sorted(confirmed_map.items())]
    inferred_dependents = [{"path": p, "kind": k} for p, k in sorted(inferred_map.items())]

    # Candidate tests (confirmed imports first, then naming/reference convention)
    candidate_tests_map: dict[str, str] = {}
    for row in confirmed_dependents:
        if _is_test_file(row["path"]):
            candidate_tests_map[row["path"]] = "confirmed"
    for row in inferred_dependents:
        if _is_test_file(row["path"]) and row["path"] not in candidate_tests_map:
            candidate_tests_map[row["path"]] = "inferred"
    for fp in code_files:
        rel_posix = fp.relative_to(root).as_posix()
        if rel_posix == target_rel or rel_posix in candidate_tests_map or not _is_test_file(rel_posix):
            continue
        low_name = fp.name.lower()
        if target_stem_low in low_name and len(target_stem_low) >= 3:
            candidate_tests_map[rel_posix] = "inferred_filename"

    candidate_tests = [
        {"path": p, "confidence": conf}
        for p, conf in sorted(candidate_tests_map.items(), key=lambda x: (0 if x[1] == "confirmed" else 1, x[0]))
    ]

    # Cap unscoped dynamic imports to keep output concise while reporting exact count
    scoped_unknown = [u for u in unknown_deps if not u["kind"].endswith("_unscoped")]
    unscoped_unknown = [u for u in unknown_deps if u["kind"].endswith("_unscoped")]
    reported_unknown = scoped_unknown[:20] + unscoped_unknown[: max(0, 20 - len(scoped_unknown))]

    caveats = [
        "Static analysis is NOT exhaustive (is_exhaustive=False).",
        "Runtime reflection, dependency injection, dynamic import()/require() or importlib may create unseen edges.",
    ]
    if unscoped_unknown:
        caveats.append(f"Detected {len(unscoped_unknown)} unscoped dynamic import expression(s) across the repo.")
    if js_cfg["configs_detected"]:
        caveats.append(f"JS/TS config files inspected: {', '.join(js_cfg['configs_detected'])}.")

    return {
        "ok": True,
        "repo": str(root),
        "target": target_rel,
        "is_exhaustive": False,
        "confirmed_dependents": confirmed_dependents,
        "inferred_dependents": inferred_dependents,
        "unknown_dependencies": reported_unknown,
        "unknown_total_count": len(unknown_deps),
        "candidate_tests": candidate_tests,
        "framework_configs_detected": js_cfg["configs_detected"],
        "caveats": caveats,
    }

#!/usr/bin/env python3
"""IT Engine Lab — Project Intel Change Impact & Static Dependency Helpers.

Leaf module (zero local imports) shared by `intel_scanner`, `intel_slice`, and
the `harness_intel` facade. Pure Python 3 stdlib, zero LLM tokens.
"""

from __future__ import annotations

import ast
import json
import os
import re
from collections import defaultdict
from pathlib import Path
from typing import Any


SKIP_DIRS: frozenset[str] = frozenset({
    ".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build",
    ".next", ".nuxt", "target", ".pytest_cache", ".mypy_cache", ".ruff_cache",
})

JS_TS_EXTS: tuple[str, ...] = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs")
CODE_EXTS: frozenset[str] = frozenset({".py", *JS_TS_EXTS})

FRAMEWORK_CONFIG_NAMES: frozenset[str] = frozenset({
    "tsconfig.json", "jsconfig.json", "angular.json", "nest-cli.json",
    "next.config.js", "next.config.mjs", "next.config.ts", "next.config.cjs",
    "vite.config.js", "vite.config.mjs", "vite.config.ts", "vite.config.cjs",
    "nuxt.config.js", "nuxt.config.ts", "vue.config.js", "vue.config.cjs",
    "webpack.config.js", "webpack.config.cjs", "webpack.config.mjs",
    "manage.py",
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


def _detect_mirror_py_paths(py_files: list[Path], root: Path) -> set[str]:
    """Identify `.agents/scripts/<rel>` files that mirror an existing `scripts/<rel>` primary file.

    Does NOT blindly ignore `.agents/` in repositories that do not contain a `scripts/` mirror pair.
    """
    rel_set = {fp.relative_to(root).as_posix() for fp in py_files}
    mirrors: set[str] = set()
    for rel in rel_set:
        if rel.startswith(".agents/scripts/"):
            suffix = rel[len(".agents/scripts/"):]
            if f"scripts/{suffix}" in rel_set:
                mirrors.add(rel)
    return mirrors


def _resolve_py_imports(
    pf: Path,
    root: Path,
    py_by_module: dict[str, str],
    py_by_stem: dict[str, list[str]],
    py_by_dir_stem: dict[tuple[str, str], str] | None = None,
    mirror_paths: set[str] | None = None,
    ambiguous_out: list[dict[str, Any]] | None = None,
) -> tuple[list[tuple[str, str]], list[str]]:
    """Return (confirmed_targets_with_kind, dynamic_import_exprs) for a Python file.

    Resolves deterministically in priority order:
      1. Exact qualified module match (`py_by_module`)
      2. Same-directory sibling module/package (`py_by_dir_stem`)
      3. Top-level package match (`py_by_module`)
      4. Unique global stem fallback (filtering mirror duplicates for matching importer scope)
         -> When multiple non-mirror candidates match, records ambiguity instead of guessing.
    """
    src = _read_text_safe(pf)
    confirmed: list[tuple[str, str]] = []
    dynamic_exprs: list[str] = []
    try:
        tree = ast.parse(src)
    except Exception:
        return confirmed, dynamic_exprs

    rel_posix = pf.relative_to(root).as_posix()
    rel_parts = list(pf.relative_to(root).with_suffix("").parts)
    pkg_parts = rel_parts[:-1]
    importer_dir = pf.relative_to(root).parent.as_posix()
    dir_map = py_by_dir_stem or {}
    mirrors = mirror_paths or set()
    is_importer_mirror = rel_posix in mirrors

    def _filtered_stem_cands(stem: str) -> list[str]:
        raw = py_by_stem.get(stem, [])
        if not raw:
            return []
        if is_importer_mirror:
            same_scope = [c for c in raw if c in mirrors]
        else:
            same_scope = [c for c in raw if c not in mirrors]
        return sorted(same_scope if same_scope else raw)

    def _resolve_flat_or_qualified(mod_name: str) -> tuple[str | None, str]:
        if mod_name in py_by_module:
            return py_by_module[mod_name], "confirmed_py_import"
        top = mod_name.split(".")[0]
        sib_full = dir_map.get((importer_dir, mod_name))
        if sib_full:
            return sib_full, "confirmed_py_sibling"
        sib_top = dir_map.get((importer_dir, top))
        if sib_top:
            return sib_top, "confirmed_py_sibling"
        if top in py_by_module:
            return py_by_module[top], "confirmed_py_import"
        leaf = mod_name.split(".")[-1]
        cands = _filtered_stem_cands(leaf)
        if len(cands) == 1:
            return cands[0], "confirmed_py_stem"
        if len(cands) > 1 and ambiguous_out is not None:
            ambiguous_out.append({
                "path": rel_posix,
                "kind": "ambiguous_py_import",
                "detail": mod_name,
                "candidates": cands,
            })
        return None, "external"

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                tgt, kind = _resolve_flat_or_qualified(alias.name)
                if tgt:
                    confirmed.append((tgt, kind))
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
                    matched_sub = False
                    for alias in node.names:
                        sub_mod = f"{node.module}.{alias.name}"
                        if sub_mod in py_by_module:
                            confirmed.append((py_by_module[sub_mod], "confirmed_py_import"))
                            matched_sub = True
                    if not matched_sub:
                        tgt, kind = _resolve_flat_or_qualified(node.module)
                        if tgt:
                            confirmed.append((tgt, kind))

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
    py_files = [fp for fp in code_files if fp.suffix.lower() == ".py"]
    mirror_paths = _detect_mirror_py_paths(py_files, root)
    target_is_mirror = target_rel in mirror_paths
    skip_mirror_scan = mirror_paths if not target_is_mirror else set()

    py_by_module: dict[str, str] = {}
    py_by_stem: dict[str, list[str]] = defaultdict(list)
    py_by_dir_stem: dict[tuple[str, str], str] = {}
    for fp in py_files:
        rel_p = fp.relative_to(root)
        rel_posix = rel_p.as_posix()
        mod_parts = list(rel_p.with_suffix("").parts)
        if mod_parts and mod_parts[-1] == "__init__":
            mod_parts = mod_parts[:-1]
            if mod_parts:
                pkg_parent = rel_p.parent.parent.as_posix()
                py_by_dir_stem[(pkg_parent, rel_p.parent.name)] = rel_posix
        else:
            py_by_dir_stem[(rel_p.parent.as_posix(), fp.stem)] = rel_posix
        if mod_parts:
            py_by_module[".".join(mod_parts)] = rel_posix
        py_by_stem[fp.stem].append(rel_posix)

    js_cfg = _load_js_ts_config(root)

    # Build reverse dependency graph: target -> [(importer, kind), ...]
    confirmed_rev: dict[str, list[tuple[str, str]]] = defaultdict(list)
    inferred_rev: dict[str, list[tuple[str, str]]] = defaultdict(list)
    unknown_deps: list[dict[str, str]] = []
    ambiguous_imports: list[dict[str, Any]] = []

    target_stem = target_path.stem
    target_stem_low = target_stem.lower()
    target_name_low = target_path.name.lower()
    target_no_ext = target_path.with_suffix("").relative_to(root).as_posix()
    target_stem_re = re.compile(rf"\b{re.escape(target_stem)}\b") if len(target_stem) >= 3 else None

    for fp in code_files:
        rel_posix = fp.relative_to(root).as_posix()
        if rel_posix == target_rel or rel_posix in skip_mirror_scan:
            continue
        ext = fp.suffix.lower()
        if ext == ".py":
            file_ambig: list[dict[str, Any]] = []
            c_edges, dyn_exprs = _resolve_py_imports(
                fp,
                root,
                py_by_module,
                py_by_stem,
                py_by_dir_stem=py_by_dir_stem,
                mirror_paths=mirror_paths,
                ambiguous_out=file_ambig,
            )
            seen_t: set[str] = set()
            for tgt, kind in c_edges:
                if tgt not in seen_t:
                    seen_t.add(tgt)
                    confirmed_rev[tgt].append((rel_posix, kind))
            for amb in file_ambig:
                cands = amb.get("candidates") or []
                if target_rel in cands or target_stem == str(amb.get("detail") or "").split(".")[-1]:
                    ambiguous_imports.append(amb)
                    unknown_deps.append({
                        "path": rel_posix,
                        "kind": "ambiguous_py_import",
                        "detail": f"{amb['detail']} -> {', '.join(cands)}",
                    })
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
            if rel_posix == target_rel or rel_posix in skip_mirror_scan or rel_posix in confirmed_map or rel_posix in inferred_map:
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
        if rel_posix == target_rel or rel_posix in skip_mirror_scan or rel_posix in candidate_tests_map or not _is_test_file(rel_posix):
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
    if mirror_paths and not target_is_mirror:
        caveats.append(f"Skipped {len(mirror_paths)} mirrored `.agents/scripts/` file(s) matching `scripts/`.")
    if ambiguous_imports:
        caveats.append(f"Detected {len(ambiguous_imports)} ambiguous Python import(s) (not marked confirmed).")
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
        "ambiguous_imports": ambiguous_imports,
        "unknown_dependencies": reported_unknown,
        "unknown_total_count": len(unknown_deps),
        "candidate_tests": candidate_tests,
        "framework_configs_detected": js_cfg["configs_detected"],
        "caveats": caveats,
    }

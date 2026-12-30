#!/usr/bin/env python3
"""IT-ENGINE v9.0 (Beta) — Project Intelligence Engine.

Pure Python 3.11+ stdlib. Integrates `intel_scanner` & `intel_impact` (v8.3.0) with
SHA-256 cached AST graph, cycle detection, risk classification & selective context retrieval.
"""

from __future__ import annotations

import ast
import hashlib
import re
from pathlib import Path
from typing import Any

_EXCLUDE_PARTS = {".git", "__pycache__", ".venv", "node_modules", "research", "plugin", ".agents"}


class ProjectIntelligence:
    """Deterministic repository intelligence with SHA-256/mtime cache invalidation."""

    def __init__(self, repo_root: Path) -> None:
        self.repo_root = Path(repo_root).resolve()
        self._cache_fp = ""
        self._cache_data: dict[str, Any] | None = None

    def _iter_python_files(self) -> list[Path]:
        return [
            fp for fp in sorted(self.repo_root.rglob("*.py"))
            if not any(pt in _EXCLUDE_PARTS for pt in fp.relative_to(self.repo_root).parts)
        ]

    def _fingerprint(self, files: list[Path]) -> str:
        h = hashlib.sha256()
        for fp in files:
            try:
                st = fp.stat()
                rel = fp.relative_to(self.repo_root).as_posix()
                h.update(f"{rel}:{st.st_size}:{st.st_mtime_ns}\n".encode("utf-8"))
            except OSError:
                continue
        return h.hexdigest()

    def scan(self, *, force_refresh: bool = False) -> dict[str, Any]:
        files = self._iter_python_files()
        fp_hash = self._fingerprint(files)
        if not force_refresh and self._cache_data is not None and self._cache_fp == fp_hash:
            return dict(self._cache_data, cache_hit=True)

        stems = {fp.stem: fp.relative_to(self.repo_root).as_posix() for fp in files}
        modules: dict[str, dict[str, Any]] = {}
        edges: dict[str, list[str]] = {}
        reverse_edges: dict[str, list[str]] = {}

        for fp in files:
            rel = fp.relative_to(self.repo_root).as_posix()
            src = fp.read_text(encoding="utf-8", errors="replace")
            raw_sha = hashlib.sha256(src.encode("utf-8")).hexdigest()[:12]
            try:
                tree = ast.parse(src, filename=rel)
            except SyntaxError:
                modules[rel] = {"sha": raw_sha, "lines": len(src.splitlines()), "classes": [], "functions": [], "imports": [], "is_test": False, "syntax_error": True}
                edges[rel] = []
                continue

            classes = [nd.name for nd in tree.body if isinstance(nd, ast.ClassDef)]
            functions = [nd.name for nd in tree.body if isinstance(nd, (ast.FunctionDef, ast.AsyncFunctionDef))]
            imports: set[str] = set()
            for nd in ast.walk(tree):
                if isinstance(nd, ast.Import):
                    for a in nd.names:
                        top = a.name.split(".")[0]
                        if top in stems and stems[top] != rel:
                            imports.add(stems[top])
                elif isinstance(nd, ast.ImportFrom) and nd.module and nd.level == 0:
                    top = nd.module.split(".")[0]
                    if top in stems and stems[top] != rel:
                        imports.add(stems[top])
            dep_list = sorted(imports)
            edges[rel] = dep_list
            for dep in dep_list:
                reverse_edges.setdefault(dep, []).append(rel)
            modules[rel] = {
                "sha": raw_sha,
                "lines": len(src.splitlines()),
                "chars": len(src),
                "classes": classes,
                "functions": functions,
                "imports": dep_list,
                "is_test": fp.name.startswith("test_") or "tests" in fp.parts,
                "syntax_error": False,
            }

        for rel, info in modules.items():
            info["dependents"] = sorted(reverse_edges.get(rel, []))
            info["fan_in"] = len(info["dependents"])
            info["fan_out"] = len(info["imports"])

        conventions = {
            "has_pyproject": (self.repo_root / "pyproject.toml").is_file(),
            "has_gitattributes": (self.repo_root / ".gitattributes").is_file(),
            "has_agents_md": (self.repo_root / "AGENTS.md").is_file(),
            "has_constitution": (self.repo_root / "CONSTITUTION.md").is_file(),
            "test_modules": sum(1 for m in modules.values() if m.get("is_test")),
        }
        cycles = self._find_cycles(edges)
        result = {
            "repo_root": str(self.repo_root),
            "fingerprint": fp_hash[:16],
            "file_count": len(modules),
            "total_lines": sum(m["lines"] for m in modules.values()),
            "cycles": cycles,
            "conventions": conventions,
            "modules": modules,
            "edges": edges,
            "hotspots": sorted(
                [{"file": r, "fan_in": m["fan_in"], "fan_out": m["fan_out"], "lines": m["lines"]} for r, m in modules.items()],
                key=lambda x: (x["fan_in"], x["lines"]),
                reverse=True,
            )[:10],
            "cache_hit": False,
        }
        self._cache_fp = fp_hash
        self._cache_data = result
        return result

    @staticmethod
    def _find_cycles(edges: dict[str, list[str]]) -> list[list[str]]:
        color: dict[str, int] = {}
        cycles: list[list[str]] = []

        def dfs(u: str, path: list[str]) -> None:
            color[u] = 1
            for v in edges.get(u, ()):
                if color.get(v) == 1:
                    cycles.append(path[path.index(v):] + [v])
                elif color.get(v, 0) == 0:
                    dfs(v, path + [v])
            color[u] = 2

        for node in sorted(edges):
            if color.get(node, 0) == 0:
                dfs(node, [node])
        return cycles

    def detect_ast_cycles(self) -> dict[str, Any]:
        idx = self.scan()
        return {"ok": len(idx["cycles"]) == 0, "cycle_count": len(idx["cycles"]), "cycles": idx["cycles"], "file_count": idx["file_count"]}

    def impact_analysis(self, rel_path: str) -> dict[str, Any]:
        idx = self.scan()
        target = rel_path.replace("\\", "/")
        if target not in idx["modules"]:
            # Delegate to v8.3.0 multi-language analyzer when available (JS/TS, etc.)
            try:
                from intel_impact import analyze_impact
                return analyze_impact(self.repo_root, target)
            except Exception:
                return {"ok": False, "error": f"unknown_module:{target}"}
        visited: set[str] = set()
        queue = [target]
        while queue:
            cur = queue.pop(0)
            for dep_by in idx["modules"].get(cur, {}).get("dependents", []):
                if dep_by not in visited and dep_by != target:
                    visited.add(dep_by)
                    queue.append(dep_by)
        dependents = sorted(visited)
        tests = [d for d in dependents if idx["modules"][d].get("is_test")]
        return {
            "ok": True,
            "target": target,
            "direct_dependents": idx["modules"][target]["dependents"],
            "transitive_dependents": dependents,
            "test_candidates": tests,
            "risk": self.classify_change_risk([target, *dependents[:5]]),
        }

    def analyze_frameworks(self) -> dict[str, Any]:
        """Reuse v8.3.0 `intel_scanner.analyze_repository` for multi-language/framework mapping."""
        try:
            from intel_scanner import analyze_repository
            return analyze_repository(self.repo_root)
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def classify_change_risk(self, files: list[str]) -> dict[str, Any]:
        idx = self.scan()
        score = 0
        reasons: list[str] = []
        for raw in files:
            rel = raw.replace("\\", "/")
            low = rel.lower()
            if any(k in low for k in ("secret", "security", "auth", "iam", "hook", "guard", "policy")):
                score += 4
                reasons.append(f"security_sensitive:{rel}")
            mod = idx["modules"].get(rel)
            if mod:
                if mod["fan_in"] >= 10:
                    score += 4
                    reasons.append(f"high_fan_in({mod['fan_in']}):{rel}")
                elif mod["fan_in"] >= 3:
                    score += 2
                    reasons.append(f"shared_module({mod['fan_in']}):{rel}")
                if mod["lines"] >= 600:
                    score += 1
                    reasons.append(f"large_module({mod['lines']}L):{rel}")
        level = "critical" if score >= 8 else ("high" if score >= 4 else ("medium" if score >= 2 else "low"))
        return {"level": level, "score": score, "reasons": reasons[:8]}

    def retrieve_relevant_context(self, query: str, *, max_chars: int = 4000, top_k: int = 5) -> dict[str, Any]:
        idx = self.scan()
        tokens = [t for t in re.findall(r"[a-zA-Z0-9_]{3,}", query.lower()) if t not in {"the", "and", "for", "with", "that", "from"}]
        scored: list[tuple[int, str, dict[str, Any]]] = []
        for rel, info in idx["modules"].items():
            blob = " ".join([rel, *info["classes"], *info["functions"]]).lower()
            sc = sum(3 if tok in rel.lower() else (2 if tok in blob else 0) for tok in tokens)
            if sc > 0:
                sc += min(2, info["fan_in"] // 5)
                scored.append((sc, rel, info))
        scored.sort(key=lambda item: (-item[0], item[1]))

        selected: list[dict[str, Any]] = []
        used = 0
        for sc, rel, info in scored[:max(1, top_k)]:
            summary = f"{rel} (lines={info['lines']}, fan_in={info['fan_in']}, classes={info['classes'][:5]}, funcs={info['functions'][:8]})"
            if used + len(summary) > max_chars and selected:
                break
            selected.append({"file": rel, "score": sc, "summary": summary, "sha": info["sha"]})
            used += len(summary)

        total_repo_chars = sum(int(m.get("chars") or m["lines"] * 38) for m in idx["modules"].values())
        sel_full_chars = sum(int(idx["modules"][item["file"]].get("chars") or 0) for item in selected if item["file"] in idx["modules"])
        file_sel_red_pct = round(100.0 * max(0, total_repo_chars - sel_full_chars) / max(1, total_repo_chars), 2)
        summary_red_pct = round(100.0 * max(0, total_repo_chars - used) / max(1, total_repo_chars), 2)
        return {
            "query": query,
            "selected_count": len(selected),
            "selected_chars": used,
            "summary_index_chars": used,
            "selected_files_full_chars": sel_full_chars,
            "exact_repo_chars": total_repo_chars,
            "estimated_repo_chars": total_repo_chars,
            "file_selection_reduction_pct": file_sel_red_pct,
            "summary_index_reduction_pct": summary_red_pct,
            "reduction_pct": file_sel_red_pct,
            "files": selected,
        }

"""Project Intelligence Engine: AST map, dependency graph, risk classifier & selective context retrieval."""

from __future__ import annotations

import ast
import hashlib
import re
from pathlib import Path
from typing import Any

_EXCLUDE_PARTS = {".git", "__pycache__", ".venv", "node_modules", "research", "plugin", ".agents"}


class ProjectIntelligence:
    """Deterministic repository understanding with SHA-256 cache invalidation."""

    def __init__(self, repo_root: Path) -> None:
        self.repo_root = Path(repo_root).resolve()
        self._cache_fingerprint = ""
        self._index_cache: dict[str, Any] | None = None

    def _iter_python_files(self) -> list[Path]:
        files: list[Path] = []
        for fp in sorted(self.repo_root.rglob("*.py")):
            rel_parts = fp.relative_to(self.repo_root).parts
            if any(pt in _EXCLUDE_PARTS for pt in rel_parts):
                continue
            files.append(fp)
        return files

    def _compute_fingerprint(self, files: list[Path]) -> str:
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
        fp_hash = self._compute_fingerprint(files)
        if not force_refresh and self._index_cache is not None and self._cache_fingerprint == fp_hash:
            return dict(self._index_cache, cache_hit=True)

        stems: dict[str, str] = {}
        for fp in files:
            rel = fp.relative_to(self.repo_root).as_posix()
            stems[fp.stem] = rel

        modules: dict[str, dict[str, Any]] = {}
        edges: dict[str, list[str]] = {}
        reverse_edges: dict[str, list[str]] = {}

        for fp in files:
            rel = fp.relative_to(self.repo_root).as_posix()
            src = fp.read_text(encoding="utf-8", errors="replace")
            raw_hash = hashlib.sha256(src.encode("utf-8")).hexdigest()[:12]
            try:
                tree = ast.parse(src, filename=rel)
            except SyntaxError:
                modules[rel] = {"sha": raw_hash, "lines": len(src.splitlines()), "classes": [], "functions": [], "imports": [], "syntax_error": True}
                edges[rel] = []
                continue

            classes: list[str] = []
            functions: list[str] = []
            imports: set[str] = set()
            for nd in tree.body:
                if isinstance(nd, ast.ClassDef):
                    classes.append(nd.name)
                elif isinstance(nd, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    functions.append(nd.name)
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
                "sha": raw_hash,
                "lines": len(src.splitlines()),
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

        result = {
            "repo_root": str(self.repo_root),
            "fingerprint": fp_hash[:16],
            "file_count": len(modules),
            "total_lines": sum(m["lines"] for m in modules.values()),
            "modules": modules,
            "edges": edges,
            "hotspots": sorted(
                [{"file": r, "fan_in": m["fan_in"], "fan_out": m["fan_out"], "lines": m["lines"]} for r, m in modules.items()],
                key=lambda x: (x["fan_in"], x["lines"]),
                reverse=True,
            )[:10],
            "cache_hit": False,
        }
        self._cache_fingerprint = fp_hash
        self._index_cache = result
        return result

    def impact_analysis(self, rel_path: str) -> dict[str, Any]:
        idx = self.scan()
        target = rel_path.replace("\\", "/")
        if target not in idx["modules"]:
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
        test_candidates = [d for d in dependents if idx["modules"][d].get("is_test")]
        risk = self.classify_change_risk([target, *dependents[:5]])
        return {
            "ok": True,
            "target": target,
            "direct_dependents": idx["modules"][target]["dependents"],
            "transitive_dependents": dependents,
            "test_candidates": test_candidates,
            "risk": risk,
        }

    def classify_change_risk(self, files: list[str]) -> dict[str, Any]:
        idx = self.scan()
        score = 0
        reasons: list[str] = []
        for raw in files:
            rel = raw.replace("\\", "/").lower()
            if any(k in rel for k in ("secret", "security", "auth", "iam", "hook", "guard", "policy")):
                score += 4
                reasons.append(f"security_sensitive:{raw}")
            mod = idx["modules"].get(raw.replace("\\", "/"))
            if mod:
                if mod["fan_in"] >= 10:
                    score += 4
                    reasons.append(f"high_fan_in({mod['fan_in']}):{raw}")
                elif mod["fan_in"] >= 3:
                    score += 2
                    reasons.append(f"shared_module({mod['fan_in']}):{raw}")
                if mod["lines"] >= 600:
                    score += 1
                    reasons.append(f"large_module({mod['lines']}L):{raw}")
        if score >= 8:
            level = "critical"
        elif score >= 4:
            level = "high"
        elif score >= 2:
            level = "medium"
        else:
            level = "low"
        return {"level": level, "score": score, "reasons": reasons[:8]}

    def retrieve_relevant_context(self, query: str, *, max_chars: int = 4000, top_k: int = 5) -> dict[str, Any]:
        """Rank files deterministically by token overlap + symbol match without dumping the whole repo."""
        idx = self.scan()
        tokens = [t for t in re.findall(r"[a-zA-Z0-9_]{3,}", query.lower()) if t not in {"the", "and", "for", "with", "that", "from"}]
        scored: list[tuple[int, str, dict[str, Any]]] = []
        for rel, info in idx["modules"].items():
            blob = " ".join([rel, *info["classes"], *info["functions"]]).lower()
            score = sum(3 if tok in rel.lower() else (2 if tok in blob else 0) for tok in tokens)
            if score > 0:
                score += min(2, info["fan_in"] // 5)
                scored.append((score, rel, info))
        scored.sort(key=lambda item: (-item[0], item[1]))

        selected: list[dict[str, Any]] = []
        used = 0
        for sc, rel, info in scored[:max(1, top_k)]:
            summary = f"{rel} (lines={info['lines']}, fan_in={info['fan_in']}, classes={info['classes'][:5]}, funcs={info['functions'][:8]})"
            if used + len(summary) > max_chars and selected:
                break
            selected.append({"file": rel, "score": sc, "summary": summary, "sha": info["sha"]})
            used += len(summary)

        total_repo_chars = sum(m["lines"] * 38 for m in idx["modules"].values())
        return {
            "query": query,
            "selected_count": len(selected),
            "selected_chars": used,
            "estimated_repo_chars": total_repo_chars,
            "reduction_pct": round(100.0 * max(0, total_repo_chars - used) / max(1, total_repo_chars), 2),
            "files": selected,
        }

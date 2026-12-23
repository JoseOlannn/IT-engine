#!/usr/bin/env python3
"""IT Engine Lab — Project Intel AST Outline, Symbol Slicing & Context Pack.

Pure Python 3 stdlib, zero LLM tokens. Depends only on `intel_impact`.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Any

try:
    from intel_impact import (
        JS_TS_EXTS,
        _read_text_safe,
        analyze_impact,
    )
except ImportError:
    from .intel_impact import (
        JS_TS_EXTS,
        _read_text_safe,
        analyze_impact,
    )


def _find_brace_end(lines: list[str], start_idx: int) -> int:
    """Find closing brace line (1-indexed) for JS/TS/Go block starting near start_idx."""
    depth = 0
    seen_open = False
    for idx in range(start_idx, len(lines)):
        ln = lines[idx]
        # Ignore string literals crudely to reduce false braces
        stripped = re.sub(r"""'[^'\\]*'|"[^"\\]*"|`[^`\\]*`""", "", ln)
        stripped = stripped.split("//", 1)[0]
        if "{" in stripped:
            seen_open = True
        depth += stripped.count("{") - stripped.count("}")
        if seen_open and depth <= 0:
            return idx + 1
    return min(len(lines), start_idx + 1)


def outline_file(repo_root: Path, target_file: str | Path) -> dict[str, Any]:
    """Return compact AST/structural outline with Lstart-Lend ranges (0 LLM tokens)."""
    root = repo_root.resolve()
    raw_t = Path(target_file)
    fp = raw_t.resolve() if raw_t.is_absolute() else (root / raw_t).resolve()
    if not fp.is_file():
        return {"ok": False, "error": f"File not found: {target_file}"}
    try:
        rel = fp.relative_to(root).as_posix()
    except ValueError:
        rel = fp.name

    text = _read_text_safe(fp)
    lines = text.splitlines()
    n_bytes = len(text.encode("utf-8", errors="replace"))
    ext = fp.suffix.lower()
    symbols: list[dict[str, Any]] = []

    if ext == ".py":
        try:
            tree = ast.parse(text)
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    end_l = getattr(node, "end_lineno", node.lineno) or node.lineno
                    prefix = "async def" if isinstance(node, ast.AsyncFunctionDef) else "def"
                    sig = lines[node.lineno - 1].strip() if 1 <= node.lineno <= len(lines) else f"{prefix} {node.name}(...)"
                    symbols.append({
                        "name": node.name,
                        "qualified_name": node.name,
                        "kind": "function",
                        "start_line": node.lineno,
                        "end_line": end_l,
                        "lines": end_l - node.lineno + 1,
                        "signature": sig[:120],
                    })
                elif isinstance(node, ast.ClassDef):
                    end_l = getattr(node, "end_lineno", node.lineno) or node.lineno
                    sig = lines[node.lineno - 1].strip() if 1 <= node.lineno <= len(lines) else f"class {node.name}"
                    symbols.append({
                        "name": node.name,
                        "qualified_name": node.name,
                        "kind": "class",
                        "start_line": node.lineno,
                        "end_line": end_l,
                        "lines": end_l - node.lineno + 1,
                        "signature": sig[:120],
                    })
                    for child in node.body:
                        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            c_end = getattr(child, "end_lineno", child.lineno) or child.lineno
                            c_sig = lines[child.lineno - 1].strip() if 1 <= child.lineno <= len(lines) else f"def {child.name}(...)"
                            symbols.append({
                                "name": child.name,
                                "qualified_name": f"{node.name}.{child.name}",
                                "kind": "method",
                                "start_line": child.lineno,
                                "end_line": c_end,
                                "lines": c_end - child.lineno + 1,
                                "signature": c_sig[:120],
                            })
        except SyntaxError as exc:
            return {"ok": False, "error": f"Python parse error in {rel}: {exc}"}
    elif ext in JS_TS_EXTS:
        pat = re.compile(
            r"^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?"
            r"(class|function|interface|type)\s+([A-Za-z_][A-Za-z0-9_]*)"
            r"|^\s*(?:export\s+)?const\s+([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(?:async\s*)?(?:\([^)]*\)|[A-Za-z_][A-Za-z0-9_]*)\s*=>"
        )
        for idx, ln in enumerate(lines):
            m = pat.match(ln)
            if not m:
                continue
            if m.group(1):
                kind, sname = m.group(1), m.group(2)
            else:
                kind, sname = "const_fn", m.group(3)
            end_l = _find_brace_end(lines, idx) if "{" in ln or (idx + 1 < len(lines) and "{" in lines[idx + 1]) else idx + 1
            symbols.append({
                "name": sname,
                "qualified_name": sname,
                "kind": kind,
                "start_line": idx + 1,
                "end_line": end_l,
                "lines": end_l - idx,
                "signature": ln.strip()[:120],
            })
    elif ext == ".go":
        pat = re.compile(r"^\s*(?:func\s+(?:\([^)]*\)\s*)?([A-Za-z_][A-Za-z0-9_]*)|type\s+([A-Za-z_][A-Za-z0-9_]*)\s+(struct|interface))")
        for idx, ln in enumerate(lines):
            m = pat.match(ln)
            if not m:
                continue
            sname = m.group(1) or m.group(2)
            kind = "func" if m.group(1) else m.group(3)
            end_l = _find_brace_end(lines, idx)
            symbols.append({
                "name": sname,
                "qualified_name": sname,
                "kind": kind,
                "start_line": idx + 1,
                "end_line": end_l,
                "lines": end_l - idx,
                "signature": ln.strip()[:120],
            })
    else:
        hdrs: list[tuple[int, str]] = [
            (idx + 1, ln.strip()) for idx, ln in enumerate(lines) if re.match(r"^#{1,3}\s+", ln)
        ]
        for h_i, (s_line, h_txt) in enumerate(hdrs):
            end_l = hdrs[h_i + 1][0] - 1 if h_i + 1 < len(hdrs) else len(lines)
            clean_name = re.sub(r"^#+\s*", "", h_txt)[:60]
            symbols.append({
                "name": clean_name,
                "qualified_name": clean_name,
                "kind": "heading",
                "start_line": s_line,
                "end_line": max(s_line, end_l),
                "lines": max(1, end_l - s_line + 1),
                "signature": h_txt[:120],
            })

    outline_bytes = sum(len(f"{s['kind']} {s['qualified_name']} L{s['start_line']}-L{s['end_line']}: {s['signature']}\n".encode("utf-8")) for s in symbols)
    full_tok = (n_bytes + 3) // 4
    out_tok = (outline_bytes + 3) // 4
    saved_pct = round(((full_tok - out_tok) / full_tok) * 100.0, 1) if full_tok > 0 else 0.0
    return {
        "ok": True,
        "path": rel,
        "total_lines": len(lines),
        "bytes": n_bytes,
        "est_full_tokens": full_tok,
        "outline_est_tokens": out_tok,
        "saved_pct": saved_pct,
        "symbols_count": len(symbols),
        "symbols": symbols,
    }


def slice_symbol(
    repo_root: Path,
    target_file: str | Path,
    symbol: str = "",
    *,
    line_range: str = "",
) -> dict[str, Any]:
    """Extract only the requested symbol or START:END line slice from a file."""
    root = repo_root.resolve()
    raw_t = Path(target_file)
    fp = raw_t.resolve() if raw_t.is_absolute() else (root / raw_t).resolve()
    if not fp.is_file():
        return {"ok": False, "error": f"File not found: {target_file}"}
    try:
        rel = fp.relative_to(root).as_posix()
    except ValueError:
        rel = fp.name

    text = _read_text_safe(fp)
    lines = text.splitlines()
    full_bytes = len(text.encode("utf-8", errors="replace"))
    full_tok = (full_bytes + 3) // 4

    if line_range:
        m = re.match(r"^\s*(\d+)\s*[:-]\s*(\d+)\s*$", line_range)
        if not m:
            return {"ok": False, "error": f"Invalid line range '{line_range}'. Use START:END."}
        start_l = max(1, int(m.group(1)))
        end_l = min(len(lines), int(m.group(2)))
        if start_l > end_l:
            return {"ok": False, "error": f"Empty range {start_l}:{end_l} for {len(lines)} lines."}
        sliced = "\n".join(lines[start_l - 1:end_l])
        s_bytes = len(sliced.encode("utf-8", errors="replace"))
        s_tok = (s_bytes + 3) // 4
        return {
            "ok": True,
            "path": rel,
            "symbol": f"L{start_l}-L{end_l}",
            "start_line": start_l,
            "end_line": end_l,
            "lines": end_l - start_l + 1,
            "content": sliced,
            "bytes": s_bytes,
            "est_tokens": s_tok,
            "full_file_est_tokens": full_tok,
            "saved_pct": round(((full_tok - s_tok) / full_tok) * 100.0, 1) if full_tok > 0 else 0.0,
        }

    out = outline_file(root, fp)
    if not out.get("ok"):
        return out
    q = (symbol or "").strip()
    if not q:
        return {"ok": False, "error": "Provide --symbol NAME or --range START:END."}
    syms = out.get("symbols") or []
    match = next((s for s in syms if s["qualified_name"] == q or s["name"] == q), None)
    if match is None:
        q_low = q.lower()
        match = next((s for s in syms if s["qualified_name"].lower() == q_low or s["name"].lower() == q_low), None)
    if match is None:
        suggestions = [s["qualified_name"] for s in syms if q.lower() in s["qualified_name"].lower()][:5]
        return {
            "ok": False,
            "error": f"Symbol '{q}' not found in {rel}.",
            "suggestions": suggestions or [s["qualified_name"] for s in syms[:5]],
        }
    s_l, e_l = int(match["start_line"]), int(match["end_line"])
    sliced = "\n".join(lines[s_l - 1:e_l])
    s_bytes = len(sliced.encode("utf-8", errors="replace"))
    s_tok = (s_bytes + 3) // 4
    return {
        "ok": True,
        "path": rel,
        "symbol": match["qualified_name"],
        "kind": match["kind"],
        "start_line": s_l,
        "end_line": e_l,
        "lines": e_l - s_l + 1,
        "content": sliced,
        "bytes": s_bytes,
        "est_tokens": s_tok,
        "full_file_est_tokens": full_tok,
        "saved_pct": round(((full_tok - s_tok) / full_tok) * 100.0, 1) if full_tok > 0 else 0.0,
    }


def build_context_pack(
    repo_root: Path,
    target_file: str | Path,
    *,
    max_lines: int = 250,
) -> dict[str, Any]:
    """Build a bounded, prioritized Context Pack from analyze_impact() + outline_file()."""
    root = repo_root.resolve()
    imp = analyze_impact(root, target_file)
    if not imp.get("ok"):
        return imp
    budget = max(20, int(max_lines))
    used_lines = 0
    entries: list[dict[str, Any]] = []
    naive_full_bytes = 0
    pack_bytes = 0

    def _add_file_entry(rel_p: str, role: str, max_slice: int) -> None:
        nonlocal used_lines, naive_full_bytes, pack_bytes
        if used_lines >= budget:
            return
        fp = root / rel_p
        if not fp.is_file():
            return
        txt = _read_text_safe(fp)
        naive_full_bytes += len(txt.encode("utf-8", errors="replace"))
        f_lines = txt.splitlines()
        out = outline_file(root, fp)
        syms = (out.get("symbols") or [])[:12] if out.get("ok") else []
        take = min(max_slice, budget - used_lines)
        snippet_lines: list[str] = []
        if role == "target" and syms:
            for s in syms[:take]:
                snippet_lines.append(f"L{s['start_line']}-L{s['end_line']} {s['kind']} {s['qualified_name']}")
        else:
            t_stem = Path(imp["target"]).stem.lower()
            for idx, ln in enumerate(f_lines, 1):
                if t_stem in ln.lower() or re.match(r"^\s*(?:from |import |export )", ln):
                    snippet_lines.append(f"L{idx}: {ln.strip()[:120]}")
                    if len(snippet_lines) >= take:
                        break
            if not snippet_lines:
                snippet_lines = [f"L{idx}: {ln[:120]}" for idx, ln in enumerate(f_lines[:take], 1)]
        blob = "\n".join(snippet_lines)
        pack_bytes += len(blob.encode("utf-8", errors="replace"))
        used_lines += len(snippet_lines)
        entries.append({
            "path": rel_p,
            "role": role,
            "lines_included": len(snippet_lines),
            "total_lines": len(f_lines),
            "excerpt": snippet_lines,
        })

    _add_file_entry(imp["target"], "target", min(40, budget))
    for row in (imp.get("confirmed_dependents") or [])[:8]:
        _add_file_entry(row["path"], "confirmed_dependent", 18)
    for row in (imp.get("candidate_tests") or [])[:5]:
        if all(e["path"] != row["path"] for e in entries):
            _add_file_entry(row["path"], "candidate_test", 18)
    for row in (imp.get("inferred_dependents") or [])[:4]:
        if all(e["path"] != row["path"] for e in entries):
            _add_file_entry(row["path"], "inferred_dependent", 10)

    naive_tok = (naive_full_bytes + 3) // 4
    pack_tok = (pack_bytes + 3) // 4
    saved_pct = round(((naive_tok - pack_tok) / naive_tok) * 100.0, 1) if naive_tok > 0 else 0.0
    return {
        "ok": True,
        "target": imp["target"],
        "is_exhaustive": False,
        "max_lines": budget,
        "lines_used": used_lines,
        "entries": entries,
        "estimated_pack_tokens": pack_tok,
        "naive_full_tokens": naive_tok,
        "saved_pct": saved_pct,
        "caveats": imp.get("caveats") or [],
    }

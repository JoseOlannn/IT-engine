#!/usr/bin/env python3
"""IT Engine Lab v8.0.0 — Data Engineering Lab (pure Python 3 stdlib).

Local dataset profiling, quality validation, PostgreSQL DDL schema suggestion,
and static SQL anti-pattern linting — zero external dependencies.
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Any


DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?)?")


def _is_null(val: Any) -> bool:
    return val is None or (isinstance(val, str) and val.strip().lower() in ("", "null", "none", "nan"))


def _infer_value_type(val: Any) -> str:
    if isinstance(val, bool):
        return "bool"
    if isinstance(val, int):
        return "int"
    if isinstance(val, float):
        return "float"
    s = str(val).strip()
    if s.lower() in ("true", "false"):
        return "bool"
    if re.match(r"^-?\d+$", s):
        return "int"
    if re.match(r"^-?\d+\.\d+$", s):
        return "float"
    if DATE_RE.match(s):
        return "date"
    return "string"


def _load_tabular(path: Path) -> tuple[list[str], list[dict[str, Any]]]:
    p = path.resolve()
    if not p.is_file():
        raise FileNotFoundError(f"Dataset not found: {p}")
    ext = p.suffix.lower()
    if ext in (".csv", ".tsv"):
        delim = "\t" if ext == ".tsv" else ","
        with p.open("r", encoding="utf-8", errors="replace", newline="") as fh:
            reader = csv.DictReader(fh, delimiter=delim)
            cols = list(reader.fieldnames or [])
            rows = [dict(r) for r in reader]
        return cols, rows
    if ext == ".jsonl":
        rows = []
        cols_set: list[str] = []
        for ln in p.read_text(encoding="utf-8", errors="replace").splitlines():
            if not ln.strip():
                continue
            obj = json.loads(ln)
            if isinstance(obj, dict):
                rows.append(obj)
                for k in obj:
                    if k not in cols_set:
                        cols_set.append(k)
        return cols_set, rows
    if ext == ".json":
        raw = json.loads(p.read_text(encoding="utf-8", errors="replace"))
        if isinstance(raw, list):
            rows = [r for r in raw if isinstance(r, dict)]
            cols_set = []
            for r in rows:
                for k in r:
                    if k not in cols_set:
                        cols_set.append(k)
            return cols_set, rows
        raise ValueError("JSON dataset must be a list of objects.")
    raise ValueError(f"Unsupported dataset format '{ext}'. Use .csv, .tsv, .json, or .jsonl.")


def _resolve_col_type(types_seen: set[str]) -> str:
    if not types_seen:
        return "string"
    if types_seen == {"int"}:
        return "int"
    if types_seen.issubset({"int", "float"}):
        return "float"
    if len(types_seen) == 1:
        return next(iter(types_seen))
    return "string"


def profile_dataset(path: Path) -> dict[str, Any]:
    """Profile row count, inferred types, nulls, distinct counts & numeric stats."""
    cols, rows = _load_tabular(path)
    total = len(rows)
    col_profiles: list[dict[str, Any]] = []
    for col in cols:
        nulls = 0
        types_seen: set[str] = set()
        distinct: set[str] = set()
        nums: list[float] = []
        for r in rows:
            val = r.get(col)
            if _is_null(val):
                nulls += 1
                continue
            vt = _infer_value_type(val)
            types_seen.add(vt)
            distinct.add(str(val).strip())
            if vt in ("int", "float"):
                try:
                    nums.append(float(val))
                except Exception:
                    pass
        inferred = _resolve_col_type(types_seen)
        prof: dict[str, Any] = {
            "column": col,
            "type": inferred,
            "types_seen": sorted(types_seen),
            "null_count": nulls,
            "null_pct": round((nulls / total) * 100.0, 2) if total else 0.0,
            "distinct_count": len(distinct),
        }
        if nums and inferred in ("int", "float"):
            prof["min"] = min(nums)
            prof["max"] = max(nums)
            prof["mean"] = round(sum(nums) / len(nums), 4)
        col_profiles.append(prof)
    return {
        "ok": True,
        "path": str(path.resolve()),
        "row_count": total,
        "column_count": len(cols),
        "columns": col_profiles,
    }


def run_data_quality(path: Path, *, max_null_pct: float = 10.0) -> dict[str, Any]:
    """Validate dataset against non-empty, duplicate row, null threshold & type consistency rules."""
    cols, rows = _load_tabular(path)
    prof = profile_dataset(path)
    seen_keys: set[tuple[str, ...]] = set()
    dup_rows = 0
    for r in rows:
        key = tuple(str(r.get(c, "")).strip() for c in cols)
        if key in seen_keys:
            dup_rows += 1
        else:
            seen_keys.add(key)

    issues: list[str] = []
    if prof["row_count"] == 0:
        issues.append("Dataset is empty (0 rows).")
    if dup_rows > 0:
        issues.append(f"Detected {dup_rows} exact duplicate row(s).")
    for cp in prof["columns"]:
        if cp["null_pct"] > max_null_pct:
            issues.append(f"Column '{cp['column']}' null_pct={cp['null_pct']}% exceeds max {max_null_pct}%.")
        if len(cp["types_seen"]) > 1 and not set(cp["types_seen"]).issubset({"int", "float"}):
            issues.append(f"Column '{cp['column']}' has mixed types: {cp['types_seen']}.")

    return {
        "ok": len(issues) == 0,
        "path": str(path.resolve()),
        "row_count": prof["row_count"],
        "duplicate_rows": dup_rows,
        "max_null_pct": max_null_pct,
        "issues": issues,
    }


def suggest_schema(path: Path, *, table_name: str = "") -> dict[str, Any]:
    """Generate PostgreSQL-compatible CREATE TABLE DDL from inferred column profiles."""
    prof = profile_dataset(path)
    tname = re.sub(r"[^a-z0-9_]+", "_", (table_name or path.stem).strip().lower()).strip("_") or "dataset"
    pg_map = {"int": "BIGINT", "float": "DOUBLE PRECISION", "bool": "BOOLEAN", "date": "TIMESTAMP", "string": "TEXT"}
    col_defs = []
    for cp in prof["columns"]:
        cname = re.sub(r"[^a-z0-9_]+", "_", cp["column"].strip().lower()).strip("_") or "col"
        pg_type = pg_map.get(cp["type"], "TEXT")
        nn = " NOT NULL" if prof["row_count"] > 0 and cp["null_count"] == 0 else ""
        col_defs.append(f"  {cname} {pg_type}{nn}")
    ddl = f"CREATE TABLE {tname} (\n" + ",\n".join(col_defs) + "\n);"
    return {"ok": True, "table": tname, "ddl": ddl, "column_count": len(col_defs)}


def lint_sql(source: str | Path) -> dict[str, Any]:
    """Static SQL lint for common safety and performance anti-patterns."""
    src_p = Path(source)
    if src_p.is_file():
        sql_text = src_p.read_text(encoding="utf-8", errors="replace")
    else:
        sql_text = str(source or "")

    findings: list[dict[str, str]] = []
    stmts = [s.strip() for s in sql_text.split(";") if s.strip()]
    for st in stmts:
        low = re.sub(r"\s+", " ", st).strip().lower()
        if re.search(r"\bselect\s+\*(?:\s|,|$)", low):
            findings.append({"rule": "no-select-star", "severity": "warn", "detail": f"Avoid SELECT *: {st[:60]}"})
        if re.match(r"^(delete|update)\b", low) and " where " not in f" {low} ":
            findings.append({"rule": "dml-missing-where", "severity": "error", "detail": f"Missing WHERE clause: {st[:60]}"})
        if re.match(r"^drop\s+table\b", low) and "if exists" not in low:
            findings.append({"rule": "drop-without-if-exists", "severity": "warn", "detail": f"Use DROP TABLE IF EXISTS: {st[:60]}"})
        if re.search(r"\boffset\s+\d{3,}", low):
            findings.append({"rule": "large-offset-smell", "severity": "warn", "detail": f"Large OFFSET hurts pagination; prefer keyset: {st[:60]}"})

    errors = sum(1 for f in findings if f["severity"] == "error")
    return {"ok": errors == 0 and len(findings) == 0, "errors": errors, "findings": findings}

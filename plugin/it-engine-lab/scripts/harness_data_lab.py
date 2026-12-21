#!/usr/bin/env python3
"""IT Engine Lab v8.1.0 — Data Engineering Lab (streaming, pure Python 3 stdlib).

Incremental streaming dataset profiling, quality validation, PostgreSQL DDL schema
suggestion, and static SQL anti-pattern linting — zero external dependencies.

Memory bounds & exactness guarantees:
  - CSV, TSV, JSONL, and JSON (array of objects) are streamed incrementally without
    materializing the full dataset in RAM.
  - Per-column distinct tracking is bounded by `MAX_EXACT_DISTINCT = 10_000`.
    When exceeded, `distinct_capped=True`, `distinct_exact=False`, and `exact_results=False`
    are explicitly reported with a note in `limitations`.
  - Duplicate row detection stores SHA-256 digests (32 B/unique row) bounded by
    `MAX_EXACT_DUPLICATE_HASHES = 100_000`. When exceeded, `duplicate_check_capped=True`
    and `duplicate_check_exact=False` are explicitly reported.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
from pathlib import Path
from typing import Any, Iterator


MAX_EXACT_DISTINCT = 10_000
MAX_EXACT_DUPLICATE_HASHES = 100_000
_JSON_CHUNK_SIZE = 65_536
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


def _iter_json_array(fh: Any) -> Iterator[dict[str, Any]]:
    """Incrementally decode a top-level JSON array of objects without loading the whole file."""
    decoder = json.JSONDecoder()
    buf = ""
    eof = False

    def _refill() -> bool:
        nonlocal buf, eof
        if eof:
            return False
        chunk = fh.read(_JSON_CHUNK_SIZE)
        if not chunk:
            eof = True
            return False
        buf += chunk
        return True

    pos = 0
    while True:
        while pos < len(buf) and buf[pos].isspace():
            pos += 1
        if pos < len(buf):
            break
        if not _refill():
            raise ValueError("JSON dataset must be a list of objects.")

    if buf[pos] != "[":
        raise ValueError("JSON dataset must be a list of objects.")
    pos += 1

    expect_more = False
    while True:
        while True:
            while pos < len(buf) and buf[pos].isspace():
                pos += 1
            if pos < len(buf):
                break
            if not _refill():
                raise ValueError("JSON dataset must be a valid list of objects (unterminated array).")

        if buf[pos] == "]":
            if expect_more:
                raise ValueError("JSON dataset has trailing comma before ']'.")
            return
        if buf[pos] == ",":
            pos += 1
            expect_more = True
            continue

        # Trim consumed prefix to keep buffer small
        if pos > _JSON_CHUNK_SIZE:
            buf = buf[pos:]
            pos = 0

        while True:
            try:
                obj, end = decoder.raw_decode(buf, pos)
                pos = end
                expect_more = False
                if isinstance(obj, dict):
                    yield obj
                break
            except json.JSONDecodeError:
                if not _refill():
                    raise ValueError("JSON dataset must be a valid list of objects.")


def _stream_tabular(path: Path) -> tuple[list[str], Iterator[dict[str, Any]]]:
    """Open a CSV, TSV, JSON, or JSONL dataset and return (initial_cols, streaming_row_iter)."""
    p = path.resolve()
    if not p.is_file():
        raise FileNotFoundError(f"Dataset not found: {p}")
    ext = p.suffix.lower()

    if ext in (".csv", ".tsv"):
        delim = "\t" if ext == ".tsv" else ","
        fh = p.open("r", encoding="utf-8", errors="replace", newline="")
        reader = csv.DictReader(fh, delimiter=delim)
        cols = list(reader.fieldnames or [])

        def _csv_gen() -> Iterator[dict[str, Any]]:
            try:
                for row in reader:
                    yield row
            finally:
                fh.close()

        return cols, _csv_gen()

    if ext == ".jsonl":
        fh = p.open("r", encoding="utf-8", errors="replace")

        def _jsonl_gen() -> Iterator[dict[str, Any]]:
            try:
                for ln in fh:
                    if not ln.strip():
                        continue
                    obj = json.loads(ln)
                    if isinstance(obj, dict):
                        yield obj
            finally:
                fh.close()

        return [], _jsonl_gen()

    if ext == ".json":
        fh = p.open("r", encoding="utf-8", errors="replace")

        def _json_gen() -> Iterator[dict[str, Any]]:
            try:
                yield from _iter_json_array(fh)
            finally:
                fh.close()

        return [], _json_gen()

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


def _row_sha256(row: dict[str, Any], ordered_cols: list[str] | None = None) -> bytes:
    """Compute a deterministic 32-byte SHA-256 digest for duplicate row detection."""
    if ordered_cols:
        parts = [f"{c}={str(row.get(c, '')).strip()}" for c in ordered_cols]
    else:
        parts = [f"{k}={str(row.get(k, '')).strip()}" for k in sorted(row.keys())]
    payload = "\x1f".join(parts).encode("utf-8", errors="replace")
    return hashlib.sha256(payload).digest()


def _stream_analyze(
    path: Path,
    *,
    max_exact_distinct: int = MAX_EXACT_DISTINCT,
    check_duplicates: bool = False,
    max_duplicate_hashes: int = MAX_EXACT_DUPLICATE_HASHES,
) -> dict[str, Any]:
    """Single-pass streaming profiler (and optional bounded SHA-256 duplicate detector)."""
    distinct_limit = max(1, int(max_exact_distinct))
    dup_limit = max(1, int(max_duplicate_hashes))

    initial_cols, row_iter = _stream_tabular(path)
    cols_order: list[str] = list(initial_cols)
    cols_seen: set[str] = set(initial_cols)
    fixed_schema = bool(initial_cols)

    # Per-column O(1) numeric stats + bounded distinct set
    stats: dict[str, dict[str, Any]] = {}

    def _ensure_col(col: str) -> dict[str, Any]:
        st = stats.get(col)
        if st is None:
            st = {
                "nulls": 0,
                "present": 0,
                "types_seen": set(),
                "distinct": set(),
                "distinct_capped": False,
                "num_count": 0,
                "num_sum": 0.0,
                "num_min": None,
                "num_max": None,
            }
            stats[col] = st
            if col not in cols_seen:
                cols_seen.add(col)
                cols_order.append(col)
        return st

    for col in initial_cols:
        _ensure_col(col)

    total = 0
    dup_rows = 0
    dup_capped = False
    seen_hashes: set[bytes] = set()

    for row in row_iter:
        total += 1
        if not fixed_schema:
            for k in row.keys():
                if k not in cols_seen:
                    _ensure_col(k)

        if check_duplicates:
            digest = _row_sha256(row, initial_cols if fixed_schema else None)
            if digest in seen_hashes:
                dup_rows += 1
            elif len(seen_hashes) < dup_limit:
                seen_hashes.add(digest)
            else:
                dup_capped = True

        for col in cols_order:
            st = _ensure_col(col)
            if col not in row:
                continue
            st["present"] += 1
            val = row.get(col)
            if _is_null(val):
                st["nulls"] += 1
                continue
            vt = _infer_value_type(val)
            st["types_seen"].add(vt)
            sval = str(val).strip()
            dset: set[str] = st["distinct"]
            if sval not in dset:
                if len(dset) < distinct_limit:
                    dset.add(sval)
                else:
                    st["distinct_capped"] = True
            if vt in ("int", "float"):
                try:
                    num = float(val)
                    st["num_count"] += 1
                    st["num_sum"] += num
                    if st["num_min"] is None or num < st["num_min"]:
                        st["num_min"] = num
                    if st["num_max"] is None or num > st["num_max"]:
                        st["num_max"] = num
                except Exception:
                    pass

    col_profiles: list[dict[str, Any]] = []
    any_distinct_capped = False
    limitations: list[str] = []

    for col in cols_order:
        st = stats[col]
        # Missing keys in sparse JSON/JSONL rows count as nulls
        nulls = st["nulls"] + max(0, total - st["present"])
        inferred = _resolve_col_type(st["types_seen"])
        capped = bool(st["distinct_capped"])
        if capped:
            any_distinct_capped = True
            d_note = f">={distinct_limit} (capped at max_exact_distinct={distinct_limit}; lower bound only)"
        else:
            d_note = "exact"
        prof: dict[str, Any] = {
            "column": col,
            "type": inferred,
            "types_seen": sorted(st["types_seen"]),
            "null_count": nulls,
            "null_pct": round((nulls / total) * 100.0, 2) if total else 0.0,
            "distinct_count": len(st["distinct"]),
            "distinct_capped": capped,
            "distinct_exact": not capped,
            "distinct_note": d_note,
        }
        if st["num_count"] > 0 and inferred in ("int", "float"):
            prof["min"] = st["num_min"]
            prof["max"] = st["num_max"]
            prof["mean"] = round(st["num_sum"] / st["num_count"], 4)
        col_profiles.append(prof)

    if any_distinct_capped:
        capped_cols = [cp["column"] for cp in col_profiles if cp["distinct_capped"]]
        limitations.append(
            f"distinct_count is a lower bound (>={distinct_limit}) for column(s): {', '.join(capped_cols)} "
            f"(bounded by max_exact_distinct={distinct_limit})."
        )
    if check_duplicates and dup_capped:
        limitations.append(
            f"duplicate_rows is a lower bound; SHA-256 hash cache capped at max_duplicate_hashes={dup_limit}, "
            "so duplicates beyond unique-row cap are NOT guaranteed to be detected."
        )

    return {
        "row_count": total,
        "column_count": len(cols_order),
        "columns": col_profiles,
        "streaming": True,
        "max_exact_distinct": distinct_limit,
        "any_distinct_capped": any_distinct_capped,
        "duplicate_rows": dup_rows,
        "duplicate_check_capped": dup_capped if check_duplicates else False,
        "duplicate_check_exact": (not dup_capped) if check_duplicates else True,
        "max_duplicate_hashes": dup_limit if check_duplicates else 0,
        "exact_results": (not any_distinct_capped) and (not (check_duplicates and dup_capped)),
        "limitations": limitations,
    }


def profile_dataset(
    path: Path,
    *,
    max_exact_distinct: int = MAX_EXACT_DISTINCT,
) -> dict[str, Any]:
    """Stream-profile row count, inferred types, nulls, bounded distinct counts & O(1) numeric stats."""
    res = _stream_analyze(path, max_exact_distinct=max_exact_distinct, check_duplicates=False)
    return {
        "ok": True,
        "path": str(path.resolve()),
        "row_count": res["row_count"],
        "column_count": res["column_count"],
        "columns": res["columns"],
        "streaming": True,
        "max_exact_distinct": res["max_exact_distinct"],
        "any_distinct_capped": res["any_distinct_capped"],
        "exact_results": res["exact_results"],
        "limitations": res["limitations"],
    }


def run_data_quality(
    path: Path,
    *,
    max_null_pct: float = 10.0,
    max_exact_distinct: int = MAX_EXACT_DISTINCT,
    max_duplicate_hashes: int = MAX_EXACT_DUPLICATE_HASHES,
) -> dict[str, Any]:
    """Validate dataset in streaming mode against emptiness, bounded SHA-256 duplicates, nulls & types."""
    res = _stream_analyze(
        path,
        max_exact_distinct=max_exact_distinct,
        check_duplicates=True,
        max_duplicate_hashes=max_duplicate_hashes,
    )
    dup_rows = res["duplicate_rows"]
    issues: list[str] = []
    if res["row_count"] == 0:
        issues.append("Dataset is empty (0 rows).")
    if dup_rows > 0:
        suffix = " (lower bound; hash cap reached)" if res["duplicate_check_capped"] else ""
        issues.append(f"Detected {dup_rows} exact duplicate row(s){suffix}.")
    for cp in res["columns"]:
        if cp["null_pct"] > max_null_pct:
            issues.append(f"Column '{cp['column']}' null_pct={cp['null_pct']}% exceeds max {max_null_pct}%.")
        if len(cp["types_seen"]) > 1 and not set(cp["types_seen"]).issubset({"int", "float"}):
            issues.append(f"Column '{cp['column']}' has mixed types: {cp['types_seen']}.")

    return {
        "ok": len(issues) == 0,
        "path": str(path.resolve()),
        "row_count": res["row_count"],
        "duplicate_rows": dup_rows,
        "duplicate_check_capped": res["duplicate_check_capped"],
        "duplicate_check_exact": res["duplicate_check_exact"],
        "max_duplicate_hashes": res["max_duplicate_hashes"],
        "max_null_pct": max_null_pct,
        "streaming": True,
        "any_distinct_capped": res["any_distinct_capped"],
        "exact_results": res["exact_results"],
        "limitations": res["limitations"],
        "issues": issues,
    }


def suggest_schema(path: Path, *, table_name: str = "") -> dict[str, Any]:
    """Generate PostgreSQL-compatible CREATE TABLE DDL from streaming column profiles."""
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

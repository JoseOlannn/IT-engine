#!/usr/bin/env python3
"""IT-ENGINE v9.0 (Beta) — Persistent Engineering Memory (7 Typed Stores).

Pure Python 3.11+ stdlib. Supports provenance, versioning, TTL expiration,
contradiction detection, secret rejection, export & controlled deletion.
"""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any

try:
    from v9_security import detect_secrets_in_text, utc_now
except ImportError:
    from .v9_security import detect_secrets_in_text, utc_now

MEMORY_STORES: tuple[str, ...] = (
    "project",
    "adr",
    "task",
    "error",
    "verified_solution",
    "user_preference",
    "execution_history",
)


class EngineeringMemory:
    """Versioned JSONL-backed memory protecting against secrets & stale contradictions."""

    def __init__(self, store_path: Path) -> None:
        self.store_path = Path(store_path)
        self._records: dict[str, dict[str, Any]] = {}
        self._load()

    def _load(self) -> None:
        if not self.store_path.is_file():
            return
        for ln in self.store_path.read_text(encoding="utf-8", errors="replace").splitlines():
            if not ln.strip():
                continue
            try:
                rec = json.loads(ln)
            except json.JSONDecodeError:
                continue
            mid = str(rec.get("id") or "")
            if not mid:
                continue
            if rec.get("_deleted"):
                self._records.pop(mid, None)
            else:
                self._records[mid] = rec

    def _append(self, rec: dict[str, Any]) -> None:
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        with self.store_path.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(rec, ensure_ascii=True) + "\n")

    @staticmethod
    def _is_expired(rec: dict[str, Any], now_epoch: float) -> bool:
        exp = rec.get("expires_epoch")
        return exp is not None and now_epoch >= float(exp)

    def put(
        self,
        store: str,
        key: str,
        value: Any,
        *,
        source: str,
        evidence_id: str = "",
        commit_sha: str = "",
        ttl_s: float | None = None,
        tags: list[str] | None = None,
    ) -> dict[str, Any]:
        if store not in MEMORY_STORES:
            return {"ok": False, "error": f"invalid_store:{store}"}
        sec_hits = detect_secrets_in_text(json.dumps(value, ensure_ascii=False))
        if sec_hits:
            return {"ok": False, "error": "secret_blocked", "findings": sec_hits}

        now_epoch = time.time()
        mid = f"{store}:{key}"
        prev = self._records.get(mid)
        version = int(prev["version"]) + 1 if prev else 1
        contradictions: list[dict[str, Any]] = []
        if prev and not self._is_expired(prev, now_epoch) and prev.get("value") != value:
            contradictions.append({
                "key": mid,
                "previous_version": prev["version"],
                "previous_value_hash": hashlib.sha256(json.dumps(prev.get("value"), sort_keys=True).encode("utf-8")).hexdigest()[:12],
                "new_value_hash": hashlib.sha256(json.dumps(value, sort_keys=True).encode("utf-8")).hexdigest()[:12],
                "previous_source": prev.get("provenance", {}).get("source", ""),
                "new_source": source,
            })

        rec = {
            "id": mid,
            "store": store,
            "key": key,
            "value": value,
            "version": version,
            "created_at": prev["created_at"] if prev else utc_now(),
            "updated_at": utc_now(),
            "updated_epoch": now_epoch,
            "expires_epoch": (now_epoch + float(ttl_s)) if ttl_s is not None else None,
            "tags": list(tags or []),
            "provenance": {"source": source, "evidence_id": evidence_id, "commit_sha": commit_sha},
            "contradictions": contradictions,
        }
        self._records[mid] = rec
        self._append(rec)
        return {"ok": True, "record": rec, "contradiction_detected": bool(contradictions)}

    def get(self, store: str, key: str, *, include_expired: bool = False) -> dict[str, Any] | None:
        rec = self._records.get(f"{store}:{key}")
        if rec is None:
            return None
        if not include_expired and self._is_expired(rec, time.time()):
            return None
        return dict(rec)

    def query(
        self,
        store: str | None = None,
        *,
        text: str = "",
        tag: str = "",
        include_expired: bool = False,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        now_epoch = time.time()
        needle = text.lower().strip()
        out: list[dict[str, Any]] = []
        for rec in self._records.values():
            if store and rec.get("store") != store:
                continue
            if not include_expired and self._is_expired(rec, now_epoch):
                continue
            if tag and tag not in (rec.get("tags") or []):
                continue
            if needle and needle not in f"{rec.get('key', '')} {json.dumps(rec.get('value', ''), ensure_ascii=False)}".lower():
                continue
            out.append(dict(rec))
        out.sort(key=lambda r: float(r.get("updated_epoch") or 0.0), reverse=True)
        return out[:max(1, limit)]

    def list_contradictions(self) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        for rec in self._records.values():
            items.extend(rec.get("contradictions") or [])
        return items

    def delete(self, store: str, key: str) -> bool:
        mid = f"{store}:{key}"
        if mid not in self._records:
            return False
        self._records.pop(mid)
        self._append({"id": mid, "_deleted": True, "deleted_at": utc_now()})
        return True

    def prune_expired(self) -> int:
        now_epoch = time.time()
        expired = [(r["store"], r["key"]) for r in list(self._records.values()) if self._is_expired(r, now_epoch)]
        for st, ky in expired:
            self.delete(st, ky)
        return len(expired)

    def export_json(self) -> dict[str, Any]:
        now_epoch = time.time()
        active = [r for r in self._records.values() if not self._is_expired(r, now_epoch)]
        return {
            "exported_at": utc_now(),
            "store_counts": {s: sum(1 for r in active if r["store"] == s) for s in MEMORY_STORES},
            "contradiction_count": len(self.list_contradictions()),
            "records": active,
        }

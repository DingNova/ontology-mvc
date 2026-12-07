"""哈希链审计日志：append-only，写回留痕且可校验未被篡改。"""
from __future__ import annotations

import json
from pathlib import Path

from ..util import now_iso, sha256_text, read_jsonl, reset_jsonl

GENESIS = "0" * 64


class AuditLog:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            reset_jsonl(self.path)
        self._prev = self._last_hash()

    def _last_hash(self) -> str:
        rows = read_jsonl(self.path)
        return rows[-1]["hash"] if rows else GENESIS

    def append(self, record: dict) -> dict:
        body = {"ts": now_iso(), "prev_hash": self._prev, **record}
        h = sha256_text(json.dumps(body, ensure_ascii=False, sort_keys=True))
        entry = {**body, "hash": h}
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        self._prev = h
        return entry

    def verify_chain(self) -> dict:
        rows = read_jsonl(self.path)
        prev = GENESIS
        broken = []
        for i, row in enumerate(rows):
            h = row.pop("hash", None)
            if row.get("prev_hash") != prev or sha256_text(json.dumps(row, ensure_ascii=False, sort_keys=True)) != h:
                broken.append(i)
            prev = h or GENESIS
        return {"entries": len(rows), "broken_links": broken, "chain_valid": not broken}

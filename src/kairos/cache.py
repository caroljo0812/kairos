"""Simple in-memory + optional disk cache with TTL."""
from __future__ import annotations
import json
import os
import time
from pathlib import Path
from typing import Any


class Cache:
    def __init__(self, ttl_seconds: int = 3600, disk_dir: str | None = None):
        self.ttl = ttl_seconds
        self._mem: dict[str, tuple[float, Any]] = {}
        self.disk_dir = Path(disk_dir) if disk_dir else None
        if self.disk_dir:
            self.disk_dir.mkdir(parents=True, exist_ok=True)

    def get(self, key: str) -> Any | None:
        now = time.time()
        if key in self._mem:
            ts, val = self._mem[key]
            if now - ts < self.ttl:
                return val
            self._mem.pop(key, None)
        if self.disk_dir:
            path = self.disk_dir / f"{key}.json"
            if path.exists():
                age = now - path.stat().st_mtime
                if age < self.ttl:
                    try:
                        return json.loads(path.read_text())
                    except json.JSONDecodeError:
                        path.unlink(missing_ok=True)
        return None

    def set(self, key: str, val: Any) -> None:
        self._mem[key] = (time.time(), val)
        if self.disk_dir:
            path = self.disk_dir / f"{key}.json"
            path.write_text(json.dumps(val, default=str))


_default = Cache(
    ttl_seconds=int(os.environ.get("KAIROS_CACHE_TTL_SECONDS", "3600")),
    disk_dir=os.environ.get("KAIROS_CACHE_DIR") or None,
)


def get_cache() -> Cache:
    return _default

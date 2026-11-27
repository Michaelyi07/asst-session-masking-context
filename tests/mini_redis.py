"""Minimal in-memory Redis emulation for tests (deterministic, no network).

Supports the exact command surface SessionMapStore uses:
hget / hset / hgetall / hincrby / expire / ttl / pipeline().execute()
"""
from __future__ import annotations


class MiniRedis:
    def __init__(self):
        self._hashes: dict[str, dict[str, str]] = {}
        self._ttls: dict[str, int] = {}
        self._pipeline: list | None = None

    # -- pipeline support --
    def pipeline(self):
        self._pipeline = []
        return self

    def execute(self):
        ops = self._pipeline or []
        self._pipeline = None
        results = []
        for name, args in ops:
            results.append(self._direct(name, *args))
        return results

    def _direct(self, name, *args):
        """Dispatch a command: recorded when inside a pipeline, else immediate."""
        if self._pipeline is not None:
            self._pipeline.append((name, args))
            return None
        return getattr(self, "_" + name)(*args)

    # -- commands (public wrappers) --
    def hget(self, key, field):
        return self._direct("hget", key, field)

    def hset(self, key, field, value):
        return self._direct("hset", key, field, value)

    def hgetall(self, key):
        return self._direct("hgetall", key)

    def hincrby(self, key, field, delta=1):
        return self._direct("hincrby", key, field, delta)

    def expire(self, key, seconds):
        return self._direct("expire", key, seconds)

    def ttl(self, key):
        return self._direct("ttl", key)

    # -- command implementations --
    def _hget(self, key, field):
        return self._hashes.get(key, {}).get(field)

    def _hset(self, key, field, value):
        self._hashes.setdefault(key, {})[field] = str(value)
        return 1

    def _hgetall(self, key):
        return dict(self._hashes.get(key, {}))

    def _hincrby(self, key, field, delta=1):
        cur = int(self._hashes.get(key, {}).get(field, 0))
        new = cur + int(delta)
        self._hashes.setdefault(key, {})[field] = str(new)
        return new

    def _expire(self, key, seconds):
        self._ttls[key] = int(seconds)
        return True

    def _ttl(self, key):
        return self._ttls.get(key, -2 if key not in self._hashes else -1)

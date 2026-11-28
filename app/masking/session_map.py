"""Session-scoped PII mapping store.

Scope (order verbatim): 映射表存 Redis（键含 conversation_id，TTL 24 小时），
同一会话内同一原值映射同一占位符。

Storage layout (per conversation):
  asst:mask:{conversation_id}       HASH  forward  {class:normalized -> placeholder}
  asst:maskr:{conversation_id}      HASH  reverse  {placeholder -> original}
Both keys get TTL 86400s refreshed on every write.

Production: point REDIS_URL env var at the real Redis (S2-IAM/S5-GW deployment).
Tests: offline via committed `tests/mini_redis.py` -> `store=SessionMapStore(redis_client=MiniRedis())`.
The connection point for the real deployment is this class only.
"""
from __future__ import annotations

import os
import re
from datetime import timedelta

_CONV_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")

TTL_SECONDS = 24 * 3600  # 订单原文：TTL 24 小时


class SessionMapStore:
    """Redis-backed bidirectional map, conversation-scoped, TTL 24h.

    Works with any redis-py compatible client (redis.Redis, fakeredis).
    """

    def __init__(self, redis_client=None, ttl_seconds: int = TTL_SECONDS):
        if redis_client is None:
            import redis  # imported lazily so tests can run with fakeredis only
            redis_client = redis.Redis.from_url(os.environ["REDIS_URL"])
        self._r = redis_client
        self._ttl = ttl_seconds

    @staticmethod
    def _keys(conversation_id: str) -> tuple[str, str]:
        # defense in depth: never build a Redis key from an unsanitized id
        if not _CONV_ID.fullmatch(conversation_id):
            raise ValueError("conversation_id must match ^[A-Za-z0-9_-]{1,64}$")
        base = f"asst:mask:{conversation_id}"
        return base, f"asst:maskr:{conversation_id}"

    @staticmethod
    def _dec(v):
        if isinstance(v, bytes):
            return v.decode("utf-8")
        return v

    def get_placeholder(self, conversation_id: str, field_key: str) -> str | None:
        fwd, _ = self._keys(conversation_id)
        got = self._r.hget(fwd, field_key)
        return None if got is None else self._dec(got)

    def put(self, conversation_id: str, field_key: str,
            placeholder: str, original: str) -> None:
        """Store forward+reverse mapping and refresh TTL on both keys."""
        fwd, rev = self._keys(conversation_id)
        pipe = self._r.pipeline()
        pipe.hset(fwd, field_key, placeholder)
        pipe.hset(rev, placeholder, original)
        pipe.expire(fwd, self._ttl)
        pipe.expire(rev, self._ttl)
        pipe.execute()

    def get_original(self, conversation_id: str, placeholder: str) -> str | None:
        _, rev = self._keys(conversation_id)
        got = self._r.hget(rev, placeholder)
        return None if got is None else self._dec(got)

    def all_originals(self, conversation_id: str) -> dict[str, str]:
        """Reverse map {placeholder -> original} for display backfill."""
        _, rev = self._keys(conversation_id)
        raw = self._r.hgetall(rev) or {}
        return {self._dec(k): self._dec(v) for k, v in raw.items()}

    def next_index(self, conversation_id: str, class_name: str) -> int:
        """Atomic counter for placeholder indices (review m2: HINCRBY so
        concurrent writers never share an index), with TTL refreshed in the
        same pipeline (review m6: no no-TTL window between counter and map).

        Counter field `_idx:{class}` lives in the forward hash; normalized
        originals can never start with `_idx:` (they are digits / ids / emails
        / label-captured wechat ids), so the field namespace cannot collide.
        """
        fwd, _ = self._keys(conversation_id)
        idx_field = f"_idx:{class_name}"
        pipe = self._r.pipeline()
        pipe.hincrby(fwd, idx_field, 1)
        pipe.expire(fwd, self._ttl)
        pipe.expire(self._keys(conversation_id)[1], self._ttl)
        n = pipe.execute()[0]
        return int(n)

    def ttl_seconds(self, conversation_id: str) -> int | None:
        fwd, _ = self._keys(conversation_id)
        return self._r.ttl(fwd)

    # -- convenience for tests/integration --
    @staticmethod
    def ttl_delta() -> timedelta:
        return timedelta(seconds=TTL_SECONDS)

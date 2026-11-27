"""Session-level masking service (助手侧会话级映射, layer 1).

订单原文：用户消息与工具结果送模型前，把手机号、固定电话、邮箱、身份证号、
银行卡号、微信号替换为占位符，同一会话内同一原值映射同一占位符……回答展示前回填。

Placeholder format: 【手机号1】【手机号2】… — unique per (conversation, class,
normalized original) so exact backfill is possible; the token itself can never
match any PII regex (AC-1 requires zero hits in the model request body).
"""
from __future__ import annotations

from .patterns import CN_LABEL, PATTERNS, luhn_ok, normalize
from .session_map import SessionMapStore


class MaskingService:
    def __init__(self, store: SessionMapStore):
        self.store = store

    def truncate_masked(self, text: str, limit: int) -> str:
        """Truncate ALREADY-MASKED text to `limit` chars, dropping a trailing
        cut-in-half placeholder (an unterminated 「【…」 fragment can never be
        backfilled). Shared by the session title and the 800-char summary."""
        out = text[:limit]
        open_pos = out.rfind("【")
        if open_pos != -1 and "】" not in out[open_pos:]:
            out = out[:open_pos]
        return out

    # ---- internal ----
    def _next_placeholder(self, conversation_id: str, class_name: str) -> str:
        """Assign the next index for this class in this session and persist it.

        Index base is derived from (conversation_id, class) so different
        sessions get different token numbers (proposal promise: cross-session
        tokens differ — 1-in-90000 collision odds, documented in README),
        while tokens stay stable within one session. The counter is an atomic
        HINCRBY (review m2) and TTL is refreshed in the same pipeline (review
        m6); both live in SessionMapStore.next_index.
        """
        import hashlib
        n = int(self.store.next_index(conversation_id, class_name))
        base = int(hashlib.sha256(f"{conversation_id}|{class_name}".encode()).hexdigest()[:8], 16) % 90000
        return f"【{CN_LABEL[class_name]}{base + n}】"

    def _mask_one_class(self, text: str, class_name: str, conversation_id: str) -> str:
        pattern = PATTERNS[class_name]
        out = []
        last = 0
        for m in pattern.finditer(text):
            value = m.group()
            if class_name == "bank_card" and not luhn_ok(value):
                continue  # Luhn filter: 结构命中但校验不过 -> 不替换
            normalized = normalize(class_name, value)
            field_key = f"{class_name}:{normalized}"
            placeholder = self.store.get_placeholder(conversation_id, field_key)
            if placeholder is None:
                placeholder = self._next_placeholder(conversation_id, class_name)
                self.store.put(conversation_id, field_key, placeholder, value)
            out.append(text[last:m.start()])
            out.append(placeholder)
            last = m.end()
        out.append(text[last:])
        return "".join(out)

    # ---- public API (deliverable: 脱敏与回填函数) ----
    def mask_for_model(self, text: str, conversation_id: str) -> str:
        """Layer-1 masking: replace all six PII families with session-stable
        placeholders. Runs in the fixed order (id_card first, wechat last)."""
        for class_name in PATTERNS:  # dict order == 铁律顺序
            text = self._mask_one_class(text, class_name, conversation_id)
        return text

    def backfill_for_display(self, text: str, conversation_id: str) -> str:
        """回答展示前回填：placeholders -> original values."""
        mapping = self.store.all_originals(conversation_id)
        for placeholder, original in mapping.items():
            text = text.replace(placeholder, original)
        return text

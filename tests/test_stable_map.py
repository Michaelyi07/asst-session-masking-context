"""AC-2: same phone twice in the same session -> same placeholder; exact
backfill on display; cross-session tokens differ; TTL is 24h."""
from __future__ import annotations

import re

PHONE = "19900001234"


def test_same_session_same_token_and_backfill(pipeline, store):
    conv = "conv_stable"
    r1 = pipeline.handle_turn(conv, f"先打这个手机 {PHONE} 确认时间。")
    r2 = pipeline.handle_turn(conv, f"再打一次 {PHONE}，他还是没接。")
    tok1 = re.findall(r"【手机号\d+】", r1["masked_user"])
    tok2 = re.findall(r"【手机号\d+】", r2["masked_user"])
    assert tok1 and tok2, "phone not masked"
    assert tok1 == tok2, "same session must map the same original to the same placeholder"
    # 回答展示前回填：exact original restored
    answer = f"已呼叫 {tok1[0]} 两次，均未接通。"
    display = pipeline.display(conv, answer)
    assert display == f"已呼叫 {PHONE} 两次，均未接通。"
    assert tok1[0] not in display


def test_cross_session_tokens_differ(pipeline):
    r1 = pipeline.handle_turn("conv_aaa", f"手机 {PHONE} 找张三。")
    r2 = pipeline.handle_turn("conv_bbb", f"手机 {PHONE} 找李四。")
    tok1 = re.findall(r"【手机号\d+】", r1["masked_user"])[0]
    tok2 = re.findall(r"【手机号\d+】", r2["masked_user"])[0]
    assert tok1 != tok2, "different conversation_id must yield a different token"


def test_backfill_only_within_own_session(pipeline):
    """A token from conv_aaa must NOT be backfilled in conv_bbb (scoped map)."""
    ra = pipeline.handle_turn("conv_iso_a", f"手机 {PHONE}")
    tok = re.findall(r"【手机号\d+】", ra["masked_user"])[0]
    other = pipeline.display("conv_iso_b", f"token {tok} here")
    assert tok in other, "token must survive in a session where it was never mapped"


def test_ttl_24h(store):
    conv = "conv_ttl"
    store.put(conv, "phone_mobile:19900001234", "【手机号1】", PHONE)
    ttl = store.ttl_seconds(conv)
    assert ttl is not None and 0 < ttl <= 24 * 3600


def test_landline_86_prefix_normalizes_to_same_token(pipeline):
    """Review m5: 同一固话带不带 86 前缀 -> 同一占位符（normalized original）。"""
    r1 = pipeline.handle_turn("conv_ll1", "打总部座机 010-65257766 确认。")
    r2 = pipeline.handle_turn("conv_ll1", "再打 +86 010-65257766 这个总机。")
    tok1 = re.findall(r"【固定电话\d+】", r1["masked_user"])
    tok2 = re.findall(r"【固定电话\d+】", r2["masked_user"])
    assert tok1 and tok2 and tok1 == tok2


def test_conversation_id_strictly_validated():
    """Review follow-up: conversation_id is validated server-side (strict
    charset) BEFORE any Redis key is built — no key injection via ':' or
    newlines in a malformed frontend-supplied id."""
    import pytest
    from app.masking.service import MaskingService
    from app.masking.session_map import SessionMapStore
    from app.pipeline import AssistantPipeline, ConversationIdError
    from tests.mini_redis import MiniRedis
    store = SessionMapStore(redis_client=MiniRedis())
    svc = MaskingService(store)
    pl = AssistantPipeline(svc)
    for bad in ["a:b", "line1\nline2", "", "x" * 65, "空格 id"]:
        with pytest.raises(ConversationIdError):
            pl.handle_turn(bad, "hello")
    # a canonical UUID is accepted
    res = pl.handle_turn("3f2b8c1e-5d4a-4e6f-9a0b-1c2d3e4f5a6b", "hello")
    assert res["conversation_id"] == "3f2b8c1e-5d4a-4e6f-9a0b-1c2d3e4f5a6b"

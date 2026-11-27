"""AC-4: the original phone number does not appear in the conversation title.
订单原文③：会话标题取首问前 30 字，生成前同样先脱敏。
Proposal promise additionally kept: display side backfills the title."""
from __future__ import annotations

import re

from tests.conftest import count_hits

PHONE = "16600001234"


def test_title_has_no_raw_phone_and_keeps_token(pipeline):
    res = pipeline.handle_turn(
        "conv_title", f"帮我联系 19900001234 的张三，问一下下周的活动安排和场地报价。")
    title = res["title_masked"]
    assert count_hits(title) == {"phone_mobile": 0, "email": 0, "id_card": 0}
    assert "19900001234" not in title
    assert "【手机号" in title, "masked token must survive in the stored title"


def test_title_is_first_30_chars(pipeline):
    q = "请帮我把这封长邮件总结成三句话的摘要，然后转发给项目团队的所有成员查看。"
    res = pipeline.handle_turn("conv_title30", q)
    assert len(res["title_masked"]) == 30
    assert res["title_masked"] == res["masked_user"][:30]


def test_title_display_backfill(pipeline):
    conv = "conv_title_disp"
    res = pipeline.handle_turn(conv, f"手机 {PHONE} 的客户要退款。")
    title = res["title_masked"]
    assert PHONE not in title
    display = pipeline.display(conv, title)
    assert PHONE in display, "display side backfills the title to the original (proposal promise)"


def test_title_truncation_never_splits_token(pipeline):
    """Review MAJOR-1 regression: the placeholder must not be cut in half at the
    30-char boundary (a split token can never be backfilled)."""
    q = "请帮我立刻联系这位客户的紧急联系人，他的手机号是19900001234，地址是朝阳区。"
    res = pipeline.handle_turn("conv_title_cut", q)
    title = res["title_masked"]
    assert len(title) <= 30
    assert title.count("【") == title.count("】"), f"unterminated placeholder in: {title!r}"
    # backfill round-trip stays consistent
    display = pipeline.display("conv_title_cut", title)
    assert "【" not in display or "】" in display

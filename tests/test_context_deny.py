"""AC-3: a lead object the user cannot view contributes NOTHING to the model
request body. Allow path injects the (masked) <=800-char summary. Also: enum
validation, free-text page data is ignored, IAM is called before assembly."""
from __future__ import annotations

from app.context.iam import IamStub
from app.context.page_context import PageContextError, parse_page_context

PC_DENY = {"route": "/leads/lead_404", "object_type": "lead", "object_id": "lead_404"}
PC_ALLOW = {"route": "/leads/lead_001", "object_type": "lead", "object_id": "lead_001"}

# strings that exist in the lead_404 fixture (tools.py) and must never leak
FORBIDDEN_404 = ["lead_404", "19900005678", "lisi@utwuguan.example.com",
                 "李四", "UT-无权科技", "商机确认", "线索摘要"]


def test_deny_no_object_fields_in_model_request(pipeline):
    iam = IamStub(allowed={("lead", "lead_001")})
    res = pipeline.handle_turn("conv_deny", "帮我看看这个线索的情况",
                               PC_DENY, user_id="u1", iam=iam,
                               summary_tool=lambda t, o: __import__(
                                   "app.context.tools", fromlist=["get_object_summary"]
                               ).get_object_summary(t, o))
    body = str(res["model_request"]["body"])
    for s in FORBIDDEN_404:
        assert s not in body, f"denied object field leaked: {s}"
    # 系统提示中只写「当前页面对象不可见」（订单原文逐字）
    assert "当前页面对象不可见" in body
    assert res["context_denied"] is True


def test_deny_fixed_line_is_exactly_the_order_string(pipeline):
    from app.context.injection import DENY_LINE
    assert DENY_LINE == "当前页面对象不可见"


def test_iam_called_before_assembly(pipeline):
    iam = IamStub(allowed=set())
    pipeline.handle_turn("conv_order", "看下线索", PC_DENY, user_id="u1", iam=iam)
    assert iam.calls == [("u1", "lead", "lead_404")], "IAM must be consulted with the object identity"


def test_allow_injects_masked_summary_under_800(pipeline):
    iam = IamStub(allowed={("lead", "lead_001")})
    res = pipeline.handle_turn("conv_allow", "看看这个线索",
                               PC_ALLOW, user_id="u1", iam=iam,
                               summary_tool=lambda t, o: __import__(
                                   "app.context.tools", fromlist=["get_object_summary"]
                               ).get_object_summary(t, o))
    body = str(res["model_request"]["body"])
    assert "当前页面" in body and "线索摘要" in body
    # summary phone must be masked
    assert "19900001234" not in body
    assert "【手机号" in body
    assert res["context_denied"] is False


def test_enum_rejects_unknown_object_type():
    import pytest
    with pytest.raises(PageContextError):
        parse_page_context({"route": "/x", "object_type": "customer", "object_id": "c1"})
    with pytest.raises(PageContextError):
        parse_page_context({"route": "/x", "object_type": "", "object_id": "c1"})


def test_none_type_needs_no_object_id():
    pc = parse_page_context({"route": "/home", "object_type": "none"})
    assert pc.object_id is None


def test_missing_object_id_rejected():
    import pytest
    with pytest.raises(PageContextError):
        parse_page_context({"route": "/leads/x", "object_type": "lead"})


def test_free_text_page_data_never_reaches_prompt(pipeline):
    """订单原文：前端不得直接把页面数据拼进提示词，后端只认 object_type 与 object_id。"""
    iam = IamStub(allowed=set())  # deny everything
    payload = dict(PC_DENY)
    payload["page_data"] = {"raw_paste": "联系人手机 19900001234"}
    res = pipeline.handle_turn("conv_free", "看下线索", payload, user_id="u1", iam=iam)
    body = str(res["model_request"]["body"])
    assert "19900001234" not in body
    assert "raw_paste" not in body


def test_context_without_iam_is_dropped(pipeline):
    """No IAM wired -> cannot prove permission -> context dropped (fail-closed)."""
    res = pipeline.handle_turn("conv_noiam", "看下线索", PC_ALLOW)
    body = str(res["model_request"]["body"])
    assert "当前页面：" not in body
    assert "线索摘要" not in body


def test_pipeline_enforces_800_char_summary_limit(pipeline):
    """Review m1: a custom summary_tool returning >800 chars gets truncated by
    the pipeline BEFORE masking, no matter how the tool is implemented."""
    long_summary = "线索摘要：UT-测试（虚构）。" + "补充说明文字。" * 260 + "末尾手机 19900001234。"
    assert len(long_summary) > 800
    iam = IamStub(allowed={("lead", "lead_001")})
    res = pipeline.handle_turn("conv_long", "看下线索", PC_ALLOW, user_id="u1", iam=iam,
                               summary_tool=lambda t, o: long_summary)
    section = res["model_request"]["body"]["system_prompt_context"]
    # 订单原文：不超过 800 字的摘要（含「当前页面：」前缀的整体段落由调用方拼装，
    # 摘要本体 <=800）
    assert len(section) <= len("当前页面：") + 800 + 40  # +40 = placeholder tokens headroom
    assert "19900001234" not in section  # beyond-800 tail never leaks
    assert "线索摘要" in section


def test_summary_phone_straddling_800_boundary_never_leaks(pipeline):
    """Review m1 regression v2: a phone number straddling the 800-char
    boundary must be fully masked BEFORE truncation — the old order
    (truncate -> mask) left a residual '19900' fragment in the request body."""
    from tests.conftest import count_hits
    prefix = "摘要：" + "正常内容。" * 159          # exactly 798 chars
    long_summary = prefix + "联系人手机 19900001234。"   # phone at 798..808
    assert len(prefix) == 798
    iam = IamStub(allowed={("lead", "lead_001")})
    res = pipeline.handle_turn("conv_edge800", "看下线索", PC_ALLOW,
                               user_id="u1", iam=iam,
                               summary_tool=lambda t, o: long_summary)
    section = res["model_request"]["body"]["system_prompt_context"]
    assert count_hits(section) == {"phone_mobile": 0, "email": 0, "id_card": 0}
    assert "19900" not in section, "partial PII fragment leaked at the truncation boundary"
    assert section.count("【") == section.count("】"), "unterminated placeholder in section"

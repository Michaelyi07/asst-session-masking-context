"""Read-only object summary tools (S2 data-side interface stub).

订单原文：有权限时调用对应只读工具取不超过 800 字的对象摘要，作为「当前页面」段注入。

The real read-only tools live in the CRM/visit/opportunity/SOP/event work
orders. This stub returns deterministic fictional object rows keyed by
(object_type, object_id) and truncates to MAX_SUMMARY_CHARS (800) BEFORE any
further processing, so masking never splits a placeholder (truncate -> mask).
"""
from __future__ import annotations

MAX_SUMMARY_CHARS = 800  # 订单原文：不超过 800 字

# fictional fixture rows; keys match the tests' seeded objects
_FIXTURES: dict[tuple[str, str], str] = {
    ("lead", "lead_001"): (
        "线索摘要：UT-星海科技（虚构），联系人张三（虚构），手机 19900001234，"
        "邮箱 zhangsan@utxinghai.example.com，来源：展会扫码，阶段：初步接触，"
        "下次跟进：周五上门演示。"
    ),
    ("lead", "lead_404"): (
        "线索摘要：UT-无权科技（虚构），联系人李四（虚构），手机 19900005678，"
        "邮箱 lisi@utwuguan.example.com，阶段：商机确认。"
    ),
    ("member_company", "company_001"): (
        "会员企业摘要：UT-南山精密（虚构），统一社会信用代码 91110105FAKE0000XX，"
        "会员等级 A，合同金额 1200000 分，站点 site_A。"
    ),
    ("visit", "visit_001"): "拜访记录摘要：拜访 UT-星海科技（虚构），主题：设备清单确认，结论：待报价。",
    ("opportunity", "opp_001"): "商机摘要：UT-星海科技场地改造（虚构），金额 800000 分，赢率 60%。",
    ("sop_instance", "sop_001"): "SOP 实例摘要：入驻流程第 3 步（虚构），责任人：UT_王五。",
    ("event", "event_001"): "活动摘要：会员资源对接会（虚构），时间：下周四 14:00，地点：三层路演厅。",
}


def get_object_summary(object_type: str, object_id: str) -> str | None:
    """Read-only tool: return the object summary (max 800 chars) or None if unknown.

    Truncation to MAX_SUMMARY_CHARS happens here, BEFORE masking, so a
    placeholder can never be cut in half downstream.
    """
    row = _FIXTURES.get((object_type, object_id))
    if row is None:
        return None
    return row[:MAX_SUMMARY_CHARS]

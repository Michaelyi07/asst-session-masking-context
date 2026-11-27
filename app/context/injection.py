"""System-prompt context injection.

订单原文：无权限时丢弃上下文，系统提示中只写「当前页面对象不可见」；有权限时调用
对应只读工具取不超过 800 字的对象摘要，作为「当前页面」段注入。

The deny line is a fixed string, verbatim from the order text.
"""
from __future__ import annotations

from .page_context import ObjectType, PageContext

DENY_LINE = "当前页面对象不可见"  # 订单原文逐字
SECTION_CURRENT_PAGE = "当前页面"


def build_context_section(
    page_context: PageContext | None,
    *, iam_can_view: bool, summary: str | None,
) -> str | None:
    """Return the system-prompt context section, or None when nothing to inject.

    Rules (order text):
      * no page_context / object_type=none  -> None (nothing injected)
      * deny (IAM said no)                  -> fixed DENY_LINE only
      * allow                               -> 当前页面 section with the summary
        (summary must already be masked by the caller — masking runs on every
        text that enters the model request)
    """
    if page_context is None or page_context.object_type is ObjectType.NONE:
        return None
    if not iam_can_view:
        return DENY_LINE
    if summary is None:
        return DENY_LINE
    return f"{SECTION_CURRENT_PAGE}：{summary}"

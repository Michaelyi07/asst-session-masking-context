"""page_context parsing.

订单原文：前端传入 page_context（route、object_type 枚举 member_company、lead、
visit、opportunity、sop_instance、event、none，object_id）……后端只认
object_type 与 object_id。前端不得直接把页面数据拼进提示词。

This parser therefore:
  * accepts route / object_type / object_id and IGNORES every other field the
    front end might send (tested: free-text page data never reaches the prompt);
  * validates object_type against the exact enum from the order text;
  * requires object_id when object_type != "none", rejects otherwise.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class ObjectType(str, Enum):
    # 订单原文枚举，逐字
    MEMBER_COMPANY = "member_company"
    LEAD = "lead"
    VISIT = "visit"
    OPPORTUNITY = "opportunity"
    SOP_INSTANCE = "sop_instance"
    EVENT = "event"
    NONE = "none"


class PageContextError(ValueError):
    """Invalid page_context payload."""


@dataclass(frozen=True)
class PageContext:
    route: str
    object_type: ObjectType
    object_id: str | None


def parse_page_context(payload: dict) -> PageContext:
    """Parse and validate page_context. Raises PageContextError on bad input.

    Only route / object_type / object_id are consumed; any other keys in the
    payload are ignored by design (前端不得直接把页面数据拼进提示词).
    """
    if not isinstance(payload, dict):
        raise PageContextError("page_context must be an object")
    route = payload.get("route")
    if not isinstance(route, str) or not route.strip():
        raise PageContextError("route is required")
    raw_type = payload.get("object_type")
    try:
        object_type = ObjectType(raw_type)
    except ValueError as e:
        raise PageContextError(
            f"object_type must be one of {[m.value for m in ObjectType]}") from e
    object_id = payload.get("object_id")
    if object_type is ObjectType.NONE:
        object_id = None
    else:
        if not isinstance(object_id, str) or not object_id.strip():
            raise PageContextError("object_id is required when object_type != none")
    return PageContext(route=route.strip(), object_type=object_type,
                       object_id=object_id if object_id is None else object_id.strip())

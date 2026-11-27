"""S2-IAM interface stub.

订单原文：后端先用 IAM 校验当前用户对该对象有查看权限。
Connection point: replace with the real S2-IAM client (identity, roles, data
scope). The stub emulates a simple org-scoped visibility matrix driven by
fixtures, so permission tests are deterministic.
"""
from __future__ import annotations


class IamStub:
    """allow: set of (object_type, object_id) the user may view."""

    def __init__(self, allowed: set[tuple[str, str]] | None = None):
        self.allowed = allowed or set()
        self.calls: list[tuple[str, str, str]] = []

    def can_view(self, user_id: str, object_type: str, object_id: str) -> bool:
        # 订单原文：后端先用 IAM 校验……（先于任何装配）
        self.calls.append((user_id, object_type, object_id))
        return (object_type, object_id) in self.allowed

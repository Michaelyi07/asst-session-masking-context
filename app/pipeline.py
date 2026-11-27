"""Assistant turn pipeline: ties masking, context injection and the gateway together.

Order of operations per assistant turn (订单原文两层都要经过):

 1. mask user text + tool results with the session-scoped map (layer 1)
 2. resolve page_context: parse -> IAM check -> summary tool (<=800 chars)
    -> mask the summary -> build the context section (deny line verbatim on deny)
 3. assemble the model request body and send via the S5-GW stub (layer 2)
 4. on display: backfill placeholders in the model answer (and stored title)
"""
from __future__ import annotations

import re

from .context.injection import build_context_section
from .context.page_context import PageContext, parse_page_context
from .context.tools import MAX_SUMMARY_CHARS
from .gateway.stub import ModelGatewayStub
from .masking.service import MaskingService
from .title import make_title


_CONV_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


class ConversationIdError(ValueError):
    """conversation_id must be a UUID-like id (letters/digits/-/_ , <=64 chars).
    Server-side validation BEFORE any Redis key is built — the front end is
    never trusted to supply key-safe identifiers."""


class AssistantPipeline:
    def __init__(self, masking: MaskingService, gateway: ModelGatewayStub | None = None):
        self.masking = masking
        self.gateway = gateway or ModelGatewayStub()

    def handle_turn(
        self,
        conversation_id: str,
        user_text: str,
        page_context_payload: dict | None = None,
        *,
        user_id: str = "u1",
        iam=None,
        summary_tool=None,
        tool_results: list[str] | None = None,
    ) -> dict:
        """Run one assistant turn. Returns the captured model request + metadata.

        iam: object exposing can_view(user_id, object_type, object_id) (S2-IAM stub).
        summary_tool: callable(object_type, object_id) -> str | None (read-only tools).
        """
        if not isinstance(conversation_id, str) or not _CONV_ID.fullmatch(conversation_id):
            raise ConversationIdError(
                "conversation_id must match ^[A-Za-z0-9_-]{1,64}$ (UUID-like)")
        # 1) session masking (layer 1): user text and tool results
        masked_user = self.masking.mask_for_model(user_text, conversation_id)
        masked_tools = [
            self.masking.mask_for_model(tr, conversation_id) for tr in (tool_results or [])
        ]

        # 2) page context: parse -> IAM gate -> masked summary (order: 先校验后取数)
        context_section = None
        denied = False
        if page_context_payload is not None:
            pc: PageContext = parse_page_context(page_context_payload)
            if pc.object_type.value != "none" and iam is not None:
                allowed = iam.can_view(user_id, pc.object_type.value, pc.object_id)
                if not allowed:
                    # 订单原文：无权限时丢弃上下文，系统提示中只写「当前页面对象不可见」
                    denied = True
                    context_section = build_context_section(pc, iam_can_view=False,
                                                            summary=None)
                else:
                    raw_summary = (summary_tool or (lambda *a: None))(
                        pc.object_type.value, pc.object_id)
                    if raw_summary:
                        # 订单原文：不超过 800 字的对象摘要。顺序 = 先脱敏整段、
                        # 再按占位符边界安全截断（review m1：先截后脱会把落在
                        # 截断点的 PII 切成残串，如「19900」）。
                        masked_summary = self.masking.mask_for_model(
                            raw_summary, conversation_id)
                        context_section = build_context_section(
                            pc, iam_can_view=True,
                            summary=self.masking.truncate_masked(
                                masked_summary, MAX_SUMMARY_CHARS))
                    else:
                        context_section = build_context_section(
                            pc, iam_can_view=True, summary=None)

        # 3) assemble model request body (context section included, masked)
        body: dict = {"messages": [{"role": "user", "content": masked_user}]}
        for i, mt in enumerate(masked_tools):
            body[f"tool_result_{i}"] = mt
        if context_section is not None:
            body["system_prompt_context"] = context_section

        result = self.gateway.send(body)

        # 3b) session title: first 30 chars of the first question, masked (订单原文③)
        title_masked = make_title(self.masking, masked_user)

        return {
            "model_request": result,
            "masked_user": masked_user,
            "masked_tool_results": masked_tools,
            "title_masked": title_masked,
            "context_denied": denied,
            "conversation_id": conversation_id,
        }

    def display(self, conversation_id: str, model_answer: str) -> str:
        """Backfill placeholders before showing the answer to the user."""
        return self.masking.backfill_for_display(model_answer, conversation_id)

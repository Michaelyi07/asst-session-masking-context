"""Session title.

订单原文：③会话标题取首问前 30 字，生成前同样先脱敏。

Title semantics: the FIRST 30 CHARACTERS (字, not words) of the first user
question, run through the session masking layer BEFORE being stored; the
display side backfills placeholders back to original values.

Truncation safety (review MAJOR-1): masking can change text length, so a
placeholder may straddle the 30-char boundary. A truncated token like
「【手机号23」 can never be backfilled — the unterminated fragment is dropped
whole, keeping the title <= 30 chars and backfill-consistent.
"""
from __future__ import annotations

from .masking.service import MaskingService  # noqa: F401  (type reference)

TITLE_PREFIX_CHARS = 30  # 订单原文：首问前 30 字


def make_title(masking: MaskingService, first_question_masked: str) -> str:
    """Derive the session title from the ALREADY-masked first question.

    Uses the shared placeholder-safe truncation (a cut-in-half token like
    「【手机号23」 can never be backfilled — review MAJOR-1)."""
    return masking.truncate_masked(first_question_masked, TITLE_PREFIX_CHARS)

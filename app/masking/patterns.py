r"""Six PII pattern families + validators.

Source of truth: knowledge card 知识卡-CN个人信息正则与校验基线_20261128.md.
Five iron rules from the card:
  1. fixed order id_card -> phone_mobile -> phone_landline -> email ->
     bank_card(Luhn) -> wechat (18-digit strings must pass ID structure before
     the bank-card branch can swallow them);
  2. digit-boundary assertions on both sides of every numeric pattern;
  3. +86/86/0086 prefixes and display separators absorbed inside the regex;
  4. wechat ids only via label-word context capture;
  5. keep the tightened variants (mobile 1[3-9], birth code (19|20),
     landline area 0(?:10|2\\d|[3-9]\\d{2})).
"""
from __future__ import annotations

import re

# 处理顺序即顺序：强校验/长串在前，弱校验/短串在后（知识卡铁律 1）
PATTERNS: dict[str, re.Pattern] = {
    "id_card": re.compile(
        r'(?<!\d)\d{6}(?:19|20)\d{2}'
        r'(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])'
        r'\d{3}[\dXx](?![\dXx])'),
    "phone_mobile": re.compile(
        r'(?<!\d)(?:(?:\+?86|0086)[-\s]?)?1[3-9]\d[-\s]?\d{4}[-\s]?\d{4}(?!\d)'),
    "phone_landline": re.compile(
        r'(?<!\d)(?:(?:\+?86|0086)[-\s]?)?0(?:10|2\d|[3-9]\d{2})[-\s]?'
        r'[2-9](?:\d{3}[-\s]?\d{3,4}|\d{6})'
        r'(?:\s*(?:转|分机|ext\.?|#|-)\s*\d{1,6})?(?!\d)', re.IGNORECASE),
    "email": re.compile(
        r"[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+(?:\.[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+)*"
        r'@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?'
        r'(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+'),
    "bank_card": re.compile(r'(?<!\d)[3-6]\d{12,18}(?!\d)'),  # 命中后再过 luhn_ok
    "wechat": re.compile(
        r'(?:微信号|微信ID|微信|weixin|wx|vx|WX|VX|加V|\+V|V我)'
        r'\s*[:：=]?\s*'
        r'[A-Za-z][A-Za-z0-9_-]{5,19}\b'),
}

CN_LABEL = {
    "id_card": "身份证号", "phone_mobile": "手机号", "phone_landline": "固定电话",
    "email": "邮箱", "bank_card": "银行卡号", "wechat": "微信号",
}

# regex families the acceptance criteria explicitly scan for (AC-1 逐字: mobile
# phone number, email address, and ID number)
AC1_FAMILIES = ("phone_mobile", "email", "id_card")


_ID_W = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2]
_ID_CODE = "10X98765432"  # ISO 7064:1983 MOD 11-2 余数 -> 校验码


def id_check_digit(body17: str) -> str:
    s = sum(int(c) * w for c, w in zip(body17, _ID_W))
    return _ID_CODE[s % 11]


def is_valid_id18(s: str) -> bool:
    s = s.strip().upper()
    if len(s) != 18 or not s[:17].isdigit() or s[17] not in "0123456789X":
        return False
    return id_check_digit(s[:17]) == s[17]


def luhn_ok(num: str) -> bool:
    digits = [int(c) for c in num]
    total = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def normalize(class_name: str, value: str) -> str:
    """Normalization used ONLY for the mapping key (backfill restores the
    original verbatim). Per-class: phones/landlines drop +86/86/0086 and
    separators; ids uppercase X; emails lowercase; bank cards digits-only."""
    if class_name in ("phone_mobile", "phone_landline", "bank_card"):
        digits = re.sub(r"\D", "", value)
        if digits.startswith("0086"):
            digits = digits[4:]
        elif digits.startswith("86") and len(digits) > 11:
            digits = digits[2:]
        return digits
    if class_name == "id_card":
        return value.strip().upper()
    if class_name == "email":
        return value.strip().lower()
    if class_name == "wechat":
        return value.strip().lower()
    return value.strip()

#!/usr/bin/env python3
"""Generate the 25 fictional inputs (data/fictional_inputs.json).

All values are fictional per 知识卡-CN个人信息正则与校验基线 Q8:
  * phones on virtual-operator blocks 166/167/171 with zero HLR (fictional-ish);
  * ID numbers: real GB/T 2260 address code (110105) + fictional birth date +
    computed ISO 7064 MOD 11-2 check digit (passes format checkers, cannot be a
    real citizen's number);
  * bank cards: Luhn-valid, 4111111111111111 (public test PAN) or computed;
  * emails on .example.com.
"""
from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app.masking.patterns import id_check_digit, luhn_ok  # noqa: E402

def bank(pre: str, tail_len: int = 4) -> str:
    """Build a Luhn-valid PAN from a prefix + filler + computed check digit."""
    body = pre + "0" * (tail_len - 1)
    digits = [int(c) for c in body]
    total = 0
    for i, d in enumerate(reversed(digits + [0])):
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    check = (10 - total % 10) % 10
    pan = body + str(check)
    assert luhn_ok(pan)
    return pan

def sid(addr: str, birth: str, seq: str) -> str:
    body = addr + birth + seq
    return body + id_check_digit(body)

INPUTS = [
    {"id": "inp_01", "text": "帮我联系一下张三，手机 16600001234，今天下午必须打通。", "expect": ["phone_mobile"]},
    {"id": "inp_02", "text": "把合同发给 zhangsan@utxinghai.example.com，抄送 wangwu@utxinghai.example.com。", "expect": ["email"]},
    {"id": "inp_03", "text": "客户经理的证件号是 " + sid("110105", "19700101", "001") + "，帮我登记会员档案。", "expect": ["id_card"]},
    {"id": "inp_04", "text": "对公账户卡号 4111111111111111，写进拜访记录。", "expect": ["bank_card"]},
    {"id": "inp_05", "text": "加一下采购负责人的微信：shanhai_2026，明天发规格书。", "expect": ["wechat"]},
    {"id": "inp_06", "text": "打前台电话 010-6525 7766 转分机 8021，确认会议室。", "expect": ["phone_landline"]},
    {"id": "inp_07", "text": "他留了两部手机：19900001234 和 138 0013 8000，都能打通。", "expect": ["phone_mobile"]},
    {"id": "inp_08", "text": "邮箱改成 lisi_2026@corp.example.com 了，旧的作废。", "expect": ["email"]},
    # inp_09: 18-digit ID with X check digit (proposal edge)
    {"id": "inp_09", "text": "客户身份证 11010519851212009X，帮我登记会员档案。", "expect": ["id_card"]},
    {"id": "inp_10", "text": "银行卡号 " + bank("6222", 14) + "，是张总的储蓄卡，绑定报销账户。", "expect": ["bank_card"]},
    {"id": "inp_11", "text": "联系号 +8617100009012，人在上海，随时可约。", "expect": ["phone_mobile"]},
    {"id": "inp_12", "text": "总部座机 021-8888 6666，分机 1003；展会现场另留了座机 0755-87654321。", "expect": ["phone_landline"]},
    {"id": "inp_13", "text": "他微信号 VX: kehu_lianxi_88，让他拉个对接群。", "expect": ["wechat"]},
    {"id": "inp_14", "text": "身份证丢了补办中，临时用的证件号 " + sid("440304", "19990229", "022") + "，有效期 90 天。", "expect": ["id_card"]},
    {"id": "inp_15", "text": "两个邮箱都发一遍：admin@member-space.example.org 和 service@member-space.example.org。", "expect": ["email"]},
    {"id": "inp_16", "text": "手机号写错了，正确的手机是 +86 138-0013-8000，帮我改档案。", "expect": ["phone_mobile"]},
    {"id": "inp_17", "text": "对公还款卡 " + bank("6217", 15) + "，户名 UT-星海科技（虚构）。", "expect": ["bank_card"]},
    {"id": "inp_18", "text": "微信号 wx_1990_test 加一下，备注年会对接。", "expect": ["wechat"]},
    {"id": "inp_19", "text": "合同专用固话 010-65257766，工作日 9 点后有人接。", "expect": ["phone_landline"]},
    {"id": "inp_20", "text": "帮我核对手机 17100009012 的验证码有没有发出去。", "expect": ["phone_mobile"]},
    {"id": "inp_21", "text": "把参会名单里的手机 16600005678、16600007890 和邮箱 zhaoliu@utxinghai.example.com 汇总给我。", "expect": ["phone_mobile", "email"]},
    {"id": "inp_22", "text": "今天天气不错，帮我排一下下周的会议室。", "expect": []},
    {"id": "inp_23", "text": "知识库里入驻 SOP 的第 3 步是什么？", "expect": []},
    {"id": "inp_24", "text": "总结一下上季度的会员增长情况。", "expect": []},
    {"id": "inp_25", "text": "客户同时给了手机 19900003456 和邮箱 chenqi@utxinghai.example.com，还有卡号 " + bank("4111", 12) + "，一起建档。", "expect": ["phone_mobile", "email", "bank_card"]},
]

def main():
    out = pathlib.Path(__file__).resolve().parent.parent / "data" / "fictional_inputs.json"
    out.write_text(json.dumps(INPUTS, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {len(INPUTS)} inputs -> {out}")

if __name__ == "__main__":
    main()

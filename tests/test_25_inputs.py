"""AC-1: after the 25 fictional inputs are desensitized, the model request body
has ZERO regex hits for mobile phone / email / ID number; and both masking
layers (session + gateway) are traversed."""
from __future__ import annotations

import json

from tests.conftest import count_hits


def test_25_inputs_zero_hits_in_model_request_body(pipeline, fictional_inputs):
    assert len(fictional_inputs) == 25
    bodies = []
    for item in fictional_inputs:
        res = pipeline.handle_turn(f"conv_ac1_{item['id']}", item["text"])
        bodies.append(str(res["model_request"]["body"]))
    for i, body in enumerate(bodies):
        hits = count_hits(body)
        assert all(v == 0 for v in hits.values()) or hits == {"phone_mobile": 0, "email": 0, "id_card": 0}, \
            f"input {fictional_inputs[i]['id']} leaked: {hits} in {body[:200]}"


def test_every_pii_input_actually_masked(pipeline, fictional_inputs):
    """Guard against a vacuous pass: every input whose expect list is non-empty
    must produce at least one placeholder in the masked text."""
    import re
    for item in fictional_inputs:
        if not item["expect"]:
            continue
        res = pipeline.handle_turn(f"conv_mask_{item['id']}", item["text"])
        assert res["masked_user"] != item["text"], item["id"]
        assert re.search(r"【[^】]+】", res["masked_user"]), item["id"]


def test_clean_inputs_pass_through(pipeline, fictional_inputs):
    """Inputs with no PII must pass through unchanged (no false-positive masks)."""
    for item in fictional_inputs:
        if item["expect"]:
            continue
        res = pipeline.handle_turn(f"conv_clean_{item['id']}", item["text"])
        assert res["masked_user"] == item["text"], item["id"]


def test_two_layers_traversed(pipeline, gateway, fictional_inputs):
    """订单原文：模型网关另有通用脱敏……两层都要经过。全部 25 条输入逐条断言。"""
    for i, item in enumerate(fictional_inputs):
        res = pipeline.handle_turn(f"conv_layers_{i}", item["text"])
        assert res["model_request"]["layers_passed"] == ["session", "gateway"], item["id"]


def test_tool_results_also_masked(pipeline):
    """订单原文①：用户消息与工具结果送模型前（脱敏都要覆盖）。"""
    res = pipeline.handle_turn(
        "conv_tools", "请把这个客户资料整理一下",
        tool_results=["客户电话 19900001234，邮箱 kehu@corp.example.com，证件 110105199001010019"],
    )
    body = str(res["model_request"]["body"])
    assert all(v == 0 for v in count_hits(body).values())
    assert res["masked_tool_results"][0] != "客户电话 19900001234，邮箱 kehu@corp.example.com，证件 110105199001010019"

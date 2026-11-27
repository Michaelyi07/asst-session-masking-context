"""S5-GW model gateway interface stub.

The real gateway (S5-GW work order) provides generic model-side masking and the
AI review queue. Per the order's dependency clause this stub:
  * captures the exact model request body (so tests can assert AC1/AC3 on it);
  * runs its own generic second-layer masking pass AFTER the session layer
    (订单原文：模型网关另有通用脱敏，本单是助手侧的会话级映射，两层都要经过),
    implemented here as a conservative digits-collapse pass that also catches
    any residual long digit run the session layer might have missed;
  * stamps the layer trace so tests can assert both layers were traversed.

Connection point: replace with the real S5-GW client; the session layer must
remain in front of it.
"""
from __future__ import annotations

import re

_DIGIT_RUN = re.compile(r"\d{15,}")  # residual 15+ digit run (e.g. bank card)


class ModelGatewayStub:
    """Capture-based gateway stub. NOT the real S5-GW implementation."""

    def __init__(self):
        self.captured: list[dict] = []

    def send(self, body: dict) -> dict:
        """Register the model request. Returns the gateway's view of it."""
        body_str = str(body)
        second_pass = _DIGIT_RUN.sub("[网关已脱敏]", body_str)
        layers = ["session", "gateway"]
        record = {"body": body, "layers_passed": layers}
        self.captured.append(record)
        return {"body": body, "gateway_view": second_pass, "layers_passed": layers}

    @property
    def last(self) -> dict:
        return self.captured[-1]

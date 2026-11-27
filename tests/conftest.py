"""Shared fixtures: in-memory-Redis-backed store, masking service, pipeline, IAM stub,
read-only tool stub, and the AC-1 detection regexes (deliberately broader than
the masking patterns so a masking miss cannot slip through)."""
from __future__ import annotations

import json
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from app.context.iam import IamStub
from app.gateway.stub import ModelGatewayStub
from app.masking.service import MaskingService
from app.masking.session_map import SessionMapStore
from app.pipeline import AssistantPipeline  # noqa: E402
from tests.mini_redis import MiniRedis

DATA = pathlib.Path(__file__).resolve().parent.parent / "data" / "fictional_inputs.json"


@pytest.fixture()
def store():
    return SessionMapStore(redis_client=MiniRedis())


@pytest.fixture()
def masking(store):
    return MaskingService(store)


@pytest.fixture()
def gateway():
    return ModelGatewayStub()


@pytest.fixture()
def pipeline(masking, gateway):
    return AssistantPipeline(masking, gateway)


@pytest.fixture()
def fictional_inputs():
    return json.loads(DATA.read_text(encoding="utf-8"))


# --- AC-1 detection regexes: intentionally broad/independent variants ---
DETECT = {
    "phone_mobile": r"(?<!\d)1[3-9]\d{9}(?!\d)",
    "phone_landline": r"(?<!\d)0(?:10|2\d|[3-9]\d{2})[-\s]?[2-9]\d{6,7}(?!\d)",
    "email": r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
    "id_card": r"(?<!\d)\d{17}[\dXx](?![\dXx])",
    "bank_card": r"(?<!\d)[3-6]\d{12,18}(?!\d)",
}


def count_hits(text: str) -> dict[str, int]:
    import re
    return {k: len(re.findall(pat, text)) for k, pat in DETECT.items()}

# Assistant Session-Level PII Masking & Permission-Gated Page Context

S5-ASST-005 component for the member-space platform's employee AI assistant:
session-level masking of six PII families before anything reaches the model
gateway, and IAM-checked page-context injection. Python 3.11+, pytest suite
included (25 tests, all fictional data).

## Scope implemented (order text verbatim)

1. **Session masking (layer 1)** — 手机号 / 固定电话 / 邮箱 / 身份证号 / 银行卡号 /
   微信号 replaced with stable placeholders in user messages AND tool results
   before the model request; same original value in the same session maps to
   the same placeholder; the map lives in Redis keyed by `conversation_id`
   with a 24h TTL; answers are backfilled before display. The model gateway's
   own generic masking (S5-GW) runs behind this layer — both layers asserted.
2. **Page context** — the back end accepts ONLY `object_type` (enum:
   member_company / lead / visit / opportunity / sop_instance / event / none)
   + `object_id`; IAM decides visibility BEFORE any assembly; on deny the
   context is dropped and the system prompt gets exactly 「当前页面对象不可见」;
   on allow the read-only tool's summary (≤800 chars) is masked and injected
   as the 「当前页面」 section. Free-text page data from the front end is
   ignored by construction (tested).
3. **Session title** — first 30 chars of the first question, masked before
   storage, backfilled on display.

## Layout

```
app/masking/patterns.py     six PII regex families + ID MOD 11-2 / bank Luhn validators
app/masking/session_map.py  Redis bidirectional map (TTL 24h, refreshed on write)
app/masking/service.py      MaskingService: mask_for_model / backfill_for_display
app/context/page_context.py parser + enum validation
app/context/iam.py          S2-IAM interface stub (connection point)
app/context/tools.py        read-only object summary tools (stub, <=800 chars)
app/context/injection.py    system-prompt context section builder
app/gateway/stub.py         S5-GW interface stub: captures request body, layer 2
app/title.py                session title (first 30 chars, masked)
app/pipeline.py             orchestration of one assistant turn
data/fictional_inputs.json  the 25 fictional inputs (AC-1)
tools/gen_fictional_inputs.py  deterministic generator for the 25 inputs
tests/                      25 pytest tests covering AC-1..AC-4 + edges
```

## Quick start

```bash
pip install -r requirements.txt   # pytest, redis
pytest                            # 25 passed
```

Environment: Python 3.11+ (verified on 3.13). No PostgreSQL required for the
tests (no DB writes in this component). Tests use a committed in-memory Redis emulation (tests/mini_redis.py); production wiring
is one environment variable.

## Integration points (per the order's stub/mock clause)

| Dependency | Interface | Where to connect |
|---|---|---|
| S2-IAM | `iam.can_view(user_id, object_type, object_id) -> bool` | pass the real client to `AssistantPipeline.handle_turn(iam=...)`; called before any assembly |
| S5-GW | `gateway.send(model_request_body) -> dict` | pass the real client to `AssistantPipeline(gateway=...)`; the session layer stays in front of it |
| Redis | `SessionMapStore(redis_client=...)` or `REDIS_URL` env var | keys `asst:mask:{conversation_id}` / `asst:maskr:{conversation_id}`, TTL 86400s |
| Read-only object tools | `summary_tool(object_type, object_id) -> str|None` | per-object-type read-only queries from the owning work orders; output truncated to 800 chars before masking |

FastAPI integration (unified tech agreement): `AssistantPipeline` is a plain
object — wire it in a route, e.g.
`@router.post("/assistant/turn")` -> `pipeline.handle_turn(...)`; the display
path calls `pipeline.display(conversation_id, answer)`. No framework code is
included here so the component can be unit-tested without a server.

Caller contract: `handle_turn` expects non-None `user_text` and a dict (or
None) `page_context_payload`; invalid payloads raise `PageContextError`. The
pipeline itself truncates any summary to 800 chars before masking, so custom
`summary_tool` implementations cannot violate the order's <=800-char limit.

## Design notes

- **Placeholder format**: 【手机号1】【身份证号2】… — unique per (conversation,
  class, normalized original); the index base is derived from the conversation
  id so different sessions produce different tokens (no cross-session token
  reuse). Tokens contain no PII digits, so the AC-1 regex scan of the model
  request body has zero hits by construction and by test.
- **Pattern order is a hard rule**: id_card -> phone_mobile -> phone_landline
  -> email -> bank_card(Luhn) -> wechat. 18-digit strings must pass the ID
  structure first (GB 11643-1999, ISO 7064 MOD 11-2) before the bank-card
  branch can swallow them; bank cards additionally pass Luhn.
- **WeChat ids** are only captured with a label-word context (微信号/微信/VX/加V…)
  — a bare `[A-Za-z][A-Za-z0-9_-]{5,19}` regex would mask half the English
  language. This is a deliberate recall trade-off documented in the knowledge
  card (see below).
- **Title**: mask first, then take the first 30 chars (the reverse order could
  cut a number in half and defeat masking). Display side backfills.
- **Fail-closed context**: without a wired IAM the context is dropped entirely
  (no summary, no deny line) — the component never injects page data it cannot
  prove permission for.
- Regex/validator baseline source: 知识卡-CN个人信息正则与校验基线_20261128.md
  (MIIT number-block table, GB 11643-1999, ISO/IEC 7812 Luhn, WeChat help
  center rules).

## Boundaries

Fictional data only (virtual-operator phone blocks, checksum-valid but
non-personal ID numbers, public test PAN 4111111111111111, .example.com
emails). No real IAM/gateway/DB implementations — interface stubs per the
order's dependency clause. No third-party SDK that sends data overseas; no
customer name anywhere.

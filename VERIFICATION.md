# VERIFICATION — real commands and raw outputs
# (machine-local path prefixes replaced with <repo-root>/<site-packages> for sanitization;
#  outputs are otherwise verbatim)
# generated 2026-11-28T03:11:10
# OS: Windows-10-10.0.19045-SP0 | Python: 3.13.14

$ python -m pip install -q -r requirements.txt fakeredis
# dependency install

[notice] A new release of pip is available: 26.1.2 -> 26.3
[notice] To update, run: python.exe -m pip install --upgrade pip
# exit=0

$ python tools/gen_fictional_inputs.py
# deterministic 25-input generation
wrote 25 inputs -> <repo-root>\data\fictional_inputs.json
# exit=0

$ python -m pytest tests/ -v
# full pytest suite
============================= test session starts =============================
platform win32 -- Python 3.13.14, pytest-9.2.0, pluggy-1.7.0 -- python
cachedir: .pytest_cache
rootdir: <repo-root>
configfile: pytest.ini
plugins: anyio-4.16.0, platformdirs-4.14.5, asyncio-1.5.0
asyncio: mode=Mode.STRICT, debug=False, asyncio_default_fixture_loop_scope=None, asyncio_default_test_loop_scope=function
collecting ... collected 26 items

tests/test_25_inputs.py::test_25_inputs_zero_hits_in_model_request_body PASSED [  3%]
tests/test_25_inputs.py::test_every_pii_input_actually_masked PASSED     [  7%]
tests/test_25_inputs.py::test_clean_inputs_pass_through PASSED           [ 11%]
tests/test_25_inputs.py::test_two_layers_traversed PASSED                [ 15%]
tests/test_25_inputs.py::test_tool_results_also_masked PASSED            [ 19%]
tests/test_context_deny.py::test_deny_no_object_fields_in_model_request PASSED [ 23%]
tests/test_context_deny.py::test_deny_fixed_line_is_exactly_the_order_string PASSED [ 26%]
tests/test_context_deny.py::test_iam_called_before_assembly PASSED       [ 30%]
tests/test_context_deny.py::test_allow_injects_masked_summary_under_800 PASSED [ 34%]
tests/test_context_deny.py::test_enum_rejects_unknown_object_type PASSED [ 38%]
tests/test_context_deny.py::test_none_type_needs_no_object_id PASSED     [ 42%]
tests/test_context_deny.py::test_missing_object_id_rejected PASSED       [ 46%]
tests/test_context_deny.py::test_free_text_page_data_never_reaches_prompt PASSED [ 50%]
tests/test_context_deny.py::test_context_without_iam_is_dropped PASSED   [ 53%]
tests/test_context_deny.py::test_pipeline_enforces_800_char_summary_limit PASSED [ 57%]
tests/test_context_deny.py::test_summary_phone_straddling_800_boundary_never_leaks PASSED [ 61%]
tests/test_stable_map.py::test_same_session_same_token_and_backfill PASSED [ 65%]
tests/test_stable_map.py::test_cross_session_tokens_differ PASSED        [ 69%]
tests/test_stable_map.py::test_backfill_only_within_own_session PASSED   [ 73%]
tests/test_stable_map.py::test_ttl_24h PASSED                            [ 76%]
tests/test_stable_map.py::test_landline_86_prefix_normalizes_to_same_token PASSED [ 80%]
tests/test_stable_map.py::test_conversation_id_strictly_validated PASSED [ 84%]
tests/test_title.py::test_title_has_no_raw_phone_and_keeps_token PASSED  [ 88%]
tests/test_title.py::test_title_is_first_30_chars PASSED                 [ 92%]
tests/test_title.py::test_title_display_backfill PASSED                  [ 96%]
tests/test_title.py::test_title_truncation_never_splits_token PASSED     [100%]

============================= 26 passed in 0.35s ==============================
<site-packages>\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_fixture_loop_scope" is unset.
The event loop scope for asynchronous fixtures will default to the fixture scope. Future versions of pytest-asyncio will default the loop scope for asynchronous fixtures to "function" scope. Set the default fixture loop scope explicitly in order to avoid unexpected behavior in the future. Valid fixture loop scopes are: "function", "class", "module", "package", "session". Set it to "fixture-scope" to keep the current behavior.

  warnings.warn(PytestDeprecationWarning(_DEFAULT_FIXTURE_LOOP_SCOPE_UNSET))
# exit=0

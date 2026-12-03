# Phase 10G — CareAI Response Availability Fix Report

**Status:** Completed
**Scope:** Diagnose and resolve HTTP `429` failures on starter and standard educational CareAI prompts (including `"Explain common health problems."`).

---

## 1. Confirmed Root Cause (Step 1 & Step 2)

1. **Direct Diagnostic Proof (`create_app()` + `app.test_client()` on `"Explain common health problems."`):**
   - HealthBridge's in-app rate limiter (`is_careai_rate_limited("127.0.0.1")`) was `False` before and after the request (`bucket_len = 1` vs `20` requests / `60s`). Duplicate frontend submissions (`isSubmitting` guard) were also not the cause.
   - Because `GEMINI_API_KEY` was configured in `.env`, `process_careai_message()` called `_call_gemini_api()` on `gemini-3.8-flash`.
   - Upstream Gemini returned `429 RESOURCE_EXHAUSTED`, logged as:
     `CareAI Gemini provider error category=quota_exceeded status=429 model=gemini-3.8-flash`
   - Response returned to client before fix: HTTP `429`, `{"status": "error", "error_category": "quota_exceeded", "error_key": "careai.err_rate_limited"}`.
2. **Why Curated Educational Fallback Was Unreachable:**
   - In `services/careai_service.py`, `TOPIC_MATCHERS` only ran *after* `if api_key:` returned. Whenever `GEMINI_API_KEY` was set and `_call_gemini_api()` raised `CareAIProviderError` (`429`/`503`/timeout), the exception propagated out immediately and prevented `TOPIC_MATCHERS` from running.
   - Additionally, `_classify_gemini_exception()` mapped upstream `quota_exceeded` to `careai.err_rate_limited` (`"Too many CareAI requests..."`), conflating upstream Gemini quota exhaustion with HealthBridge's local `20/60s` rate limiter.

---

## 2. Exact Corrections Implemented (Step 3)

1. **Curated Educational Fallback on Provider Errors (`services/careai_service.py`):**
   - Extracted `_match_curated_topic_response(text, lang, provider_configured, history=None)` to match `TOPIC_MATCHERS` on the current message (or recent user turn in `history` for follow-ups).
   - Inside `process_careai_message()`, `except CareAIProviderError:` now:
     - Returns `_build_deterministic_brfss_fallback(brfss_ctx, lang)` when `brfss_ctx` is present.
     - Returns `_match_curated_topic_response(text, lang, provider_configured=True, history=history)` (`200 OK`, `source_mode: "curated_educational_library"`, `provider_configured: True`, `persisted: False`) when `mode == "chat"` and a curated educational topic matches—without disguising the fallback as `"gemini_api"`.
     - Re-raises `CareAIProviderError` for non-curated prompts that genuinely require Gemini.
2. **Distinct Provider Quota Error Key (`services/careai_service.py`, `static/js/care_ai.js`, `static/i18n/{en,ta,te,hi}.json`):**
   - `_classify_gemini_exception()` now returns `("careai.err_quota_exceeded", 429, "quota_exceeded")` for Gemini `429 RESOURCE_EXHAUSTED`.
   - `resolveCareAIErrorMessage()` in `static/js/care_ai.js` distinguishes `careai.err_quota_exceeded` / `quota_exceeded` (provider quota message) from `status === 429` / `careai.err_rate_limited` (HealthBridge's `20/60s` rate limiter).
   - Added `careai.err_quota_exceeded` across `en.json`, `ta.json`, `te.json`, and `hi.json` (`576` leaf keys each, `0` missing, `0` extra, `0` empty).

---

## 3. Verification Results (Step 4)

- **Normal educational responses now work without Gemini:** Yes — when Gemini returns `429`, `503`, or `TimeoutError` (or is unconfigured), `"Explain common health problems."`, `"I have a fever."`, symptom follow-ups, and all `TOPIC_MATCHERS` topics return HTTP `200` with `source_mode: "curated_educational_library"` across `en`, `ta`, `te`, and `hi`.
- **Emergency prompts:** `"I have chest pain."` returns HTTP `200` (`deterministic_safety_layer`, `careai.resp_emergency`) without calling Gemini.
- **Non-curated prompts on Gemini 429:** Return HTTP `429` with `error_key: "careai.err_quota_exceeded"` and `error_category: "quota_exceeded"`.
- **Local `20/60s` rate limiter:** Preserved (`test_gemini_mocked_success_safety_errors_and_rate_limit`).
- **Automated Suites:**
  - `node --check static/js/care_ai.js`: exit `0`.
  - Focused CareAI & PWA (`test_phase10d_careai.py`, `test_phase10e_pwa.py`, `test_phase10f_careai_refinement.py`): **21/21 passed**.
  - Full `.venv` 13-module suite: **86/86 passed**.
  - `.venv_tf` BRFSS inference suite: **13/13 passed**.

### Remaining Limitations
- Arbitrary open-ended questions outside `TOPIC_MATCHERS` and `brfss_context` still require an active Gemini quota and display `careai.err_quota_exceeded` when upstream Gemini returns `429 RESOURCE_EXHAUSTED`.

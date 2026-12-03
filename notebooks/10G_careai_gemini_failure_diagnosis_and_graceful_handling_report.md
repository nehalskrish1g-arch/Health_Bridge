# HealthBridge / CareAI — Gemini API Failure Diagnosis, Root-Cause Fix & Graceful Error Handling Report

**Date:** 2026-12-03
**Project Root:** `C:\Users\nehal\OneDrive\Documents\Colorectal_Cancer_Project`

---

## 1. Actual Root Cause of the Gemini Failure
Direct live diagnosis against the configured `.env` credentials (`GEMINI_API_KEY`, length 53; `GEMINI_MODEL=gemini-3.8-flash`) via the `google-genai` SDK established:
1. **`gemini-3.8-flash` Free-Tier Quota Exhausted:** Calling `client.models.generate_content(model="gemini-3.8-flash", ...)` returned `ClientError: 429 RESOURCE_EXHAUSTED` on metric `generativelanguage.googleapis.com/generate_content_free_tier_requests`. (`gemini-3.7-flash` also returned `429 RESOURCE_EXHAUSTED`; `gemini-3.5-flash` returned `503 UNAVAILABLE`; `gemini-2.5-flash` / `gemini-2.5-flash-lite` returned `404 NOT_FOUND` as retired for new users).
2. **Available Working Model on Same Project/Key:** `gemini-3.5-flash-lite` returned **`OK`** in live `generate_content()` testing.
3. **Application-Side Contributors:**
   - `services/careai_service.py` previously tried only the single configured model (`gemini-3.8-flash`) with no temporary per-model cooldown and no fallback to available compatible Gemini models (`gemini-3.5-flash-lite`, `gemini-3.5-flash`).
   - `process_careai_message()` invoked `interpret_message_with_gemini()` before `_call_gemini_api()` even when local NLU or static curated topics (`doctor_discussion`, everyday greetings, CRC/BRFSS/terminology) already matched, doubling Gemini quota consumption on standard turns.
   - `static/js/care_ai.js` and `static/i18n/{en,ta,te,hi}.json` exposed `"CareAI's AI provider has reached its temporary quota limit..."` inside a red `.careai-error-box`.
   - `translateChecklistMessage()` in `static/js/care_ai.js` depended on `/api/careai/chat` (`checklist_translate`) instead of using the pre-translated `careai.resp_topic_doctor` locale files first.

---

## 2. Exact Files Modified / Created
- `services/careai_service.py`
- `services/careai_gemini_nlu.py`
- `static/js/care_ai.js`
- `static/css/style.css`
- `static/i18n/en.json`, `static/i18n/ta.json`, `static/i18n/te.json`, `static/i18n/hi.json`
- `tests/test_phase10f_careai_refinement.py`
- `tests/test_phase10g_gemini_reliability_and_fallback.py` (created)
- `notebooks/10G_careai_gemini_failure_diagnosis_and_graceful_handling_report.md` (created)

---

## 3. Backend Integration Fixes & Quota / Rate-Limit Handling
- Added `FALLBACK_GEMINI_MODELS = ("gemini-3.5-flash-lite", "gemini-3.5-flash")`, thread-safe per-model cooldowns (`_MODEL_COOLDOWN_UNTIL`), and `reset_gemini_model_cooldowns()` in `services/careai_service.py`.
- On `quota_exceeded` (`429`), the failing model enters a `120s` cooldown and CareAI falls back to the next ready candidate model (`gemini-3.5-flash-lite`) instead of failing immediately or hammering the exhausted model.
- On `model_error` (`404`), the model enters a `600s` cooldown.
- On `authentication_error` (`401`/`403`), CareAI fails fast without retrying fallback models.
- Transient `503`/`timeout_error`/`network_error` falls through to the next candidate model on the same request without poisoning subsequent requests.
- `process_careai_message()` now checks local `detect_everyday_intent()`, `build_conversation_state()`, and `_match_curated_topic_response()` before invoking `interpret_message_with_gemini()`, eliminating unnecessary duplicate Gemini calls, and returns `careai.resp_topic_doctor` directly without consuming Gemini quota.

---

## 4. Local Fallback & Doctor Checklist Independence
- When all Gemini models fail or are unavailable, CareAI continues serving local `careai_multilingual_nlu.py`, `careai_conversation_engine.py`, `careai_medical_terminology.py`, `careai_crc_brfss_knowledge.py`, and deterministic emergency/safety checks (`EMERGENCY_PATTERNS`) across `en`, `ta`, `te`, `hi`.
- `"What should I discuss with my doctor?"` and `translateChecklistMessage()` resolve locally via `/static/i18n/<lang>.json` (`careai.resp_topic_doctor`), keeping **Translate Checklist**, **Copy**, and **Read Aloud** 100% functional without Gemini.

---

## 5. Frontend Error-Handling Changes
- Replaced raw provider/quota strings in `resolveCareAIErrorMessage()` (`static/js/care_ai.js`) and `err_quota_exceeded` / `err_provider_unavailable` (`en.json`, `ta.json`, `te.json`, `hi.json`) with:
  - **English:** `"I'm having a little difficulty processing your request right now. I can still help with available health-awareness information. Please try again in a little while."` (plus natural Tamil, Telugu, and Hindi translations).
- Updated `.careai-error-box` in `static/css/style.css` from red (`rgba(239, 68, 68, 0.12)` / `#fecaca`) to calm neutral dark-theme styling (`#14243a`, muted border, `#e2e8f0` text).

---

## 6. Verification Results (After Final Edit)
- **`.venv` full regression suite:** `142/142` tests passed (`Ran 142 tests in 48.458s — OK`), including `tests/test_phase10g_gemini_reliability_and_fallback.py` (`5/5` passed).
- **`.venv_tf` BRFSS inference suite:** `13/13` tests passed (`Ran 13 tests in 4.588s — OK`).
- **JS syntax & 4-locale JSON parity:** `node --check static/js/care_ai.js` exited `0`; 4-locale JSON parity passed (`617` keys, `PARITY_OK`).
- **Live Chrome Verification (`http://127.0.0.1:5000/care-ai`):**
  - **Scenario A (Live Gemini Request):** Sent `"Why is walking after dinner helpful for general wellness?"` -> CareAI returned a real Gemini educational response (digestion, blood sugar, relaxation, daily activity), `#careai-error` stayed hidden, `0` duplicate requests, `0` JS console errors.
  - **Doctor Checklist Independence:** Clicked `"What should I discuss with my doctor?"`, translated to Tamil (`ta`) instantly, copied to clipboard, and tested Read Aloud (gracefully reported no Tamil voice installed).
  - **Emergency Safety:** Sent `"I have severe chest pain"` -> immediate emergency escalation displayed.
  - **Desktop (`1397px`) & Mobile (`502×844` due to Chrome min window width):** `0` horizontal overflow, `0` JS console errors.

---

## 7. Remaining Google AI Studio Quota Limitations
- The configured Google AI Studio API key's free-tier quota for `gemini-3.8-flash` and `gemini-3.7-flash` remains exhausted (`429 RESOURCE_EXHAUSTED`), and `gemini-3.5-flash` experienced intermittent `503 UNAVAILABLE` high demand during testing. Automatic fallback to `gemini-3.5-flash-lite` restored live Gemini responses, while Google AI Studio billing/plan limits for `gemini-3.8-flash` require manual verification in the user's Google AI Studio console.

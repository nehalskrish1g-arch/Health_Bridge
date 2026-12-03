# Phase 10G — CareAI Everyday Feeling Recognition and Gemini-Independent Conversation Correction Report

**Date:** 2026-12-02
**Project:** HealthBridge (`Colorectal_Cancer_Project`)
**Status:** **Completed & Verified** (`96/96` `.venv` tests, `27/27` focused CareAI tests, `node --check` exit `0`, `590/590` 4-locale parity)

---

## 1. Root Cause of the Quota-Error Failure on `"not that good"`

Reproducing `"i am nehal"` -> `"Nice to meet you, Nehal! How are you feeling today?"` -> `"not that good"` under simulated Gemini HTTP `429` (`quota_exceeded`) and `503` (`temporary_service_error`) confirmed:

- `process_careai_message()` raised `CareAIProviderError('careai.err_quota_exceeded', 429, 'quota_exceeded')` when Gemini failed, causing the UI to display the quota error and Retry button.
- Why: `detect_everyday_intent()` only matched positive feeling phrases (`_FEELING_FINE_RE`) and `detect_symptom_topic()` only matched explicit symptom nouns. Everyday feeling expressions such as `"not that good"`, `"I'm not feeling well"`, `"I don't feel good"`, `"still not okay"`, `"I'm doing better"`, `"I'm not feeling worse"`, and `"feeling worse"` returned `None` from `build_interactive_symptom_response()`, so `_match_curated_topic_response()` returned `None` and re-raised the provider error.
- Additionally, `"I'm tired"` and `"I feel weak"` did not match `_SYMPTOM_TOPIC_PATTERNS["fatigue"]` (which previously only matched `tiredness` / `weakness`), and `_FEELING_FINE_RE` needed an explicit negation guard so `"not feeling good"` could never match `"feeling good"`.

---

## 2. Implementation Summary

Extended the existing [services/careai_conversation_engine.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/services/careai_conversation_engine.py) without duplicating `ConversationState`:

- **Negation-safe feeling classification (`detect_feeling_state()`):**
  - Distinguishes `unwell` (`"not that good"`, `"I'm not feeling well"`, `"I don't feel good"`, `"I feel unwell"`, `"still not okay"`), `improving` (`"I'm doing better"`, `"I'm feeling better now"`, `"a little better"`, `"much better than yesterday"`), `stable` (`"I'm not feeling worse"`, `"about the same"`), `worsening` (`"feeling worse"`, `"getting worse"`), `recovered` (`"I'm fine now"`, `"I'm okay"`, `"I'm feeling normal again"`), and `uncertain` (`"I don't know"`, `"I'm not sure"` when no symptom slot is active).
  - Guarded `_FEELING_FINE_RE` and `_TRAJECTORY_WORSENING_RE` against preceding negation (`not`, `don't`, `do not`).
  - Added `tired` and `weak` to `_SYMPTOM_TOPIC_PATTERNS["fatigue"]`.
- **Single `ConversationState` integration:**
  - Added `feeling_state` to `ConversationState`, `to_dict()`, and `summarize_state_for_prompt()`.
  - Added `_build_feeling_reply(feeling_state, state, lang)` across `en`, `ta`, `te`, and `hi`:
    - When `unwell` with no symptom yet: empathetically acknowledges and asks what symptoms they are experiencing (with a few simple examples) without assuming a symptom or launching a questionnaire.
    - When `improving`: acknowledges improvement and asks briefly about any lingering symptoms without forcing an unnecessary interview.
    - When `worsening`: acknowledges change, recommends prompt medical evaluation, and asks the most relevant unanswered question / checks warning signs.
- **Gemini-independent fallback & Retry preservation:**
  - Under Gemini `429`, `503`, `timeout`, or missing API key, `process_careai_message()` routes recognised everyday feelings, greetings, introductions, symptom flows, negative/uncertain answers, and topic changes through `curated_educational_library` (`HTTP 200`, `source_mode: "curated_educational_library"`), never mislabeling curated responses as `gemini_api`.
  - Genuinely unsupported open-ended questions still raise `CareAIProviderError` so the UI Retry flow remains intact.

---

## 3. Exact Before vs. After Conversation (Simulated Gemini 429 & 503)

- **Before:**
  1. User: `"i am nehal"` -> `"Nice to meet you, Nehal! How are you feeling today?"`
  2. User: `"not that good"` -> **Raised `CareAIProviderError(429, 'quota_exceeded')`** (UI showed quota error + Retry).
- **After (verified under Gemini 429, 503, timeout, and no API key):**
  1. User: `"i am nehal"` -> `"Nice to meet you, Nehal! How are you feeling today?"`
  2. User: `"not that good"` -> `HTTP 200`, `source_mode="curated_educational_library"`, `response_key="careai.everyday_feeling_unwell"`:
     > `"I'm sorry to hear you're not feeling well, Nehal. What kind of symptoms or discomfort are you experiencing (for example, a headache, fever, dizziness, cough, or stomach discomfort)?"`
  3. User: `"i feel a bit dizzy"` -> Transitions cleanly into the dizziness-specific follow-up flow.

---

## 4. Multilingual, Privacy & Automated Test Verification

- **4-Language Support:** Verified `"not that good"` and everyday feeling replies in `en`, `ta`, `te`, and `hi`; 4-locale i18n parity verified (`590` leaf keys in `en`, `ta`, `te`, `hi`, `0` missing/extra).
- **Privacy:** `ConversationState` remains strictly session-only in memory (`persisted: False`); `preferred_name` is excluded from `summarize_state_for_prompt()`.
- **Test Results (after final edit):**
  - `node --check static/js/care_ai.js` — exit `0`
  - Focused CareAI & Phase 10G suite (`tests/test_phase10d_careai.py`, `tests/test_phase10f_careai_refinement.py`, `tests/test_phase10g_context_aware_conversation.py`): **27/27 passed (`OK`)**
  - Full 14-module `.venv` suite: **96/96 passed (`OK`)**
  - `.venv_tf` BRFSS inference suite (`tests/test_brfss_inference_service.py`): **13/13 passed (`OK`)**

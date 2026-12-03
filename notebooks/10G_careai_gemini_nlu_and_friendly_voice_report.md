# CareAI — Gemini-Powered Multilingual Speech Recognition, Flexible Vocabulary Understanding & Friendly UX Report

**Date:** 2026-12-03
**Project Root:** `C:\Users\nehal\OneDrive\Documents\Colorectal_Cancer_Project`

---

## 1. Existing Gemini Integration Reused
- **SDK & Client:** Reused the existing `google-genai` SDK (`from google import genai`, `from google.genai import types`), `get_gemini_api_key()`, `get_gemini_model()`, and `GEMINI_TIMEOUT_MS` already configured in `services/careai_service.py` (no new AI provider, no second API key, no frontend key exposure).

---

## 2. Files Created and Modified
### Created
- `services/careai_gemini_nlu.py` — Structured Gemini NLU interpreter (`interpret_message_with_gemini`, `validate_gemini_nlu_payload`, `build_clarification_message`, `clear_gemini_nlu_cache`) using `response_mime_type="application/json"` and `response_schema`.
- `tests/test_phase10g_gemini_nlu_and_friendly_voice.py` — Automated tests for Gemini structured NLU, flexible colloquial/Romanised/mixed vocabulary, friendly clarification, duplicate/timeout/429/safety handling, SpeechRecognition gentle feedback, and permanent accuracy disclaimer.
- `notebooks/10G_careai_gemini_nlu_and_friendly_voice_report.md` — This report.

### Modified
- `services/careai_conversation_engine.py` — Extended `build_conversation_state(..., gemini_nlu=None)` to merge validated Gemini NLU structured output (primary symptom, duration, severity, frequency, progression, associated symptoms, explicit negation) without inventing absent symptoms or overwriting deterministic facts.
- `services/careai_service.py` — Integrated `interpret_message_with_gemini()` and `build_clarification_message()` into `process_careai_message()` while keeping deterministic safety/emergency checks (`EMERGENCY_PATTERNS`, `UNSAFE_REQUEST_PATTERNS`, `PROMPT_ASSESSMENT_PATTERNS`) primary and preserving local NLU fallbacks.
- `templates/care_ai.html` — Added the permanent subtle `#careai-accuracy-disclaimer` below `#careai-composer-form`.
- `static/js/care_ai.js` — Updated `setVoiceStatus()` and `mapVoiceErrorKey()` so ordinary recognition failure (`no-speech` / `aborted` / empty transcript) shows `"Not recognised. Please speak clearly and try again."` (`careai.voice_not_recognised`) with `.is-gentle` styling (no red error styling/icon) and clears on new recognition, valid transcript, or successful message submission; network failures map to `careai.voice_network_error`.
- `static/css/style.css` — Added `.careai-voice-status.is-gentle` (`#f1f5f9` light background, `#0f172a` dark text, `8px` rounded corners, no red colour) and `.careai-accuracy-disclaimer` (`0.75rem`, `#94a3b8` muted text, no icon/border/alert box).
- `static/i18n/en.json`, `ta.json`, `te.json`, `hi.json` — Added `voice_not_recognised`, `voice_network_error`, `accuracy_disclaimer`, and `clarification_prompt` across all 4 locales (`617` keys each).
- `tests/test_phase10d_careai.py` & `tests/test_phase10f_careai_refinement.py` — Updated locale key parity assertions to `617` and `mapVoiceErrorKey("no-speech")` / `("network")` assertions.

---

## 3. Speech-to-Text & Gemini Multilingual Understanding Workflow
1. **Browser Speech Recognition (`static/js/care_ai.js`):** Uses `SpeechRecognition` / `webkitSpeechRecognition` with `en-IN`, `ta-IN`, `te-IN`, or `hi-IN` matching the active UI language. Converts speech to an editable transcript in `#careai-input` without auto-submitting or sending raw audio to Gemini.
2. **Gemini Structured NLU (`services/careai_gemini_nlu.py`):** Interprets natural, colloquial, Romanised, misspelled, and mixed-language text in full conversational context into validated JSON (`detected_language`, `normalized_meaning`, `primary_symptom`, `body_area`, `duration`, `severity`, `frequency`, `progression`, `associated_symptoms`, `negated_symptoms`, `missing_information`, `uncertainty`, `clarification_required`, `suggested_followup_question`, `possible_emergency`).
3. **Backend Validation & Clarification:** `validate_gemini_nlu_payload()` rejects malformed JSON or unsafe medical claims. When `uncertainty` and `clarification_required` are true without a clear symptom, CareAI asks a polite clarification question in the user's selected language instead of guessing or showing an error.
4. **Safety & Fallbacks:** Deterministic emergency/safety checks run first and cannot be suppressed by Gemini. Transient errors retry once, identical requests hit a 120s in-memory dedup cache, and Gemini `429`/timeout/unavailable errors fall back to local NLU without fabricating medical facts.

---

## 4. Verification Breakdown (Clear Separation)
### A. Verified with Automated Tests (After Final Edit)
- **Full 21-module `.venv` suite:** `137/137` passed (`Ran 137 tests in 66.595s — OK`), including `tests/test_phase10g_gemini_nlu_and_friendly_voice.py` (`7/7` passed with mocked Gemini SDK & Node VM SpeechRecognition tests covering `ta-IN`, `is-gentle` vs `is-error`, editable transcript without auto-submit, colloquial Romanised Tamil/Telugu/Hindi/English, ambiguous clarification, duplicate-request caching, timeout/429 fallback, and emergency bypass prevention).
- **Isolated BRFSS TensorFlow suite (`.venv_tf`):** `13/13` passed (`Ran 13 tests in 4.499s — OK`).
- **JS syntax & 4-locale parity:** `node --check static/js/care_ai.js` exited `0`; 4-locale JSON parity passed (`617` keys across `en`, `ta`, `te`, `hi`).

### B. Verified in Real Chrome Browser (`http://127.0.0.1:5000/care-ai`)
- **Permanent Accuracy Disclaimer (`#careai-accuracy-disclaimer`):** Verified visible below `#careai-composer-form` on Desktop (`1280×800`) and Mobile (`390×844`) with muted slate styling (`rgb(148, 163, 184)`, no red colour, no warning icon/alert box) and live switching across `en`, `ta`, `te`, `hi`.
- **Voice Controls & Gentle Feedback CSS:** Verified `#careai-mic-btn` and `SpeechRecognition` availability, and inspected `.careai-voice-status.is-gentle` computed styles (`#f1f5f9` background, `#0f172a` text, no red border/icon).
- **Typed Multilingual & Emergency Checks:** Verified Tamil symptom `"எனக்கு காய்ச்சல் இருக்கிறது"` and Telugu emergency `"నాకు ఛాతీ నొప్పి ఉంది"` in live Chrome.
- **Layout & Console:** Desktop (`scrollWidth <= innerWidth`) and Mobile (`390 <= 390`) had zero horizontal overflow and `0` JS console errors.

### C. Actual Microphone Testing & Known Limitations
- **Real Microphone Audio Limitation:** In the automated Chrome test environment, no live human speech audio was spoken into a physical microphone, so live acoustic speech-to-text accuracy across English, Tamil, Telugu, and Hindi dialects could not be verified with real voice input (SpeechRecognition handling was verified via mocked Node VM tests).
- **Live Gemini Quota:** Live Gemini API calls may be subject to configured API quota limits; deterministic safety checks and local NLU fallbacks remain active when Gemini returns `429`/`503`.
- **Clinical & Linguistic Review:** Tamil, Telugu, and Hindi translations and medical phrasing remain pending formal professional linguistic and clinical review.

# Phase 10G — CareAI Conversational Gemini Workflow, Voice Input/Output & Multilingual Doctor Communication Report

**Status:** Pending Independent Review
**Scope:** CareAI conversational Gemini workflow, voice input/output, multilingual doctor communication, Doctor Reply Translation removal, Gemini 429/503 investigation, 4-locale parity, automated testing, and browser verification.

---

## 1. Summary of Implemented Changes

1. **Doctor Reply Translation Completely Removed**
   - Removed `#careai-reply-translate-toggle`, `#careai-reply-modal-backdrop`, and `#careai-reply-translate-panel` from `templates/care_ai.html`.
   - Removed `.careai-reply-toggle-btn`, `.careai-modal-backdrop`, and `.careai-reply-*` CSS rules from `static/css/style.css`.
   - Removed modal focus trap, keyboard `Escape` handler, and reply-translation JS handlers from `static/js/care_ai.js`.
   - Removed `doctor_reply_translate` and `ALLOWED_SOURCE_LANGUAGES` from `services/careai_service.py`; `ALLOWED_TRANSLATION_MODES` is now strictly `{"chat", "checklist_translate"}` (invalid/removed modes return HTTP `400`).
   - Removed 14 obsolete `careai.reply_*` and `careai.lang_auto` keys from `static/i18n/{en,ta,te,hi}.json`.
   - **Preserved:** Doctor communication checklist, `checklist_translate` into `en`/`ta`/`te`/`hi`, Original/Translated toggle, Copy Checklist, and Read Aloud.

2. **Voice Input in Main CareAI Chat (`#careai-mic-btn` & `#careai-voice-status`)**
   - Added `mic` and `mic-off` icons to `templates/_icons.html` and `#careai-mic-btn` + `#careai-voice-status` (`role="status"`, `aria-live="polite"`) in `templates/care_ai.html` and `static/css/style.css`.
   - Implemented browser-native `SpeechRecognition` / `webkitSpeechRecognition` in `static/js/care_ai.js` using `SPEECH_LANG_TAGS` (`en-IN`, `ta-IN`, `te-IN`, `hi-IN`).
   - Populates editable transcript into `#careai-input` without auto-submitting; requires explicit user send.
   - Handles unsupported browsers (`careai.voice_unsupported`), denied permissions (`careai.voice_permission_denied`), empty speech (`careai.voice_empty`), and recognition errors (`careai.voice_failed`), plus `isSubmitting` duplicate-submission guard and `stopVoiceInputSafely()` on submit / New Conversation.
   - Zero persistent audio or transcript storage (no SQLite, `localStorage`, `sessionStorage`, cookies, or PWA caches); no audio sent to Gemini. Privacy tooltip (`careai.mic_privacy_title`) informs users that browser speech recognition is used.

3. **Voice Output Controls on CareAI Responses**
   - Added `.careai-msg-audio-bar` on every assistant message bubble in `static/js/care_ai.js` with **Read Aloud / Stop Reading**, **Pause / Resume** (when `speechSynthesis.pause`/`resume` are supported), and live status feedback.
   - Cancels any active speech utterance before starting another (`stopSpeechSafely()`), maps `en`/`ta`/`te`/`hi` to `en-IN`/`ta-IN`/`te-IN`/`hi-IN`, and surfaces missing-voice (`careai.speech_no_voice`) and unsupported-browser (`careai.speech_unsupported`) messages cleanly.

4. **Gemini Conversational Health Workflow & Expanded Safeguards (`services/careai_service.py`)**
   - Added bounded session-only multi-turn `history` validation (`_validate_history()`, max `6` turns, `600` chars/turn) and `_format_gemini_contents()` so CareAI asks 2–4 concise follow-up questions (e.g., duration, measured temperature, accompanying symptoms, warning signs) and continues naturally across turns.
   - Structured doctor checklist guidance (`Assistant-Generated Preparation Suggestions`) using only user-stated symptoms/duration, questions to ask, and warning signs.
   - Expanded curated fallback topics (`TOPIC_MATCHERS` + `static/i18n/{en,ta,te,hi}.json`) with 6 new keys: `resp_topic_throat_mouth`, `resp_topic_skin_insect`, `resp_topic_swelling`, `resp_topic_digestive`, `resp_topic_general_symptoms`, `resp_topic_musculoskeletal`.
   - Expanded deterministic pre-response `EMERGENCY_PATTERNS` (anaphylaxis / swollen tongue or throat, trouble breathing, severe confusion / unresponsive, worst headache / rapidly worsening) and `PROMPT_ASSESSMENT_PATTERNS` (sudden one-sided leg swelling with pain/redness/warmth, difficulty swallowing / dysphagia).

---

## 2. Gemini `429` and `503` Root-Cause Documentation

- **HTTP `429` (`careai.err_rate_limited`):**
  1. *In-app rate limiter* (`app.py`: `is_careai_rate_limited`, `20` requests / `60` seconds per IP) before Gemini is invoked.
  2. *Upstream Gemini quota/rate limit* (`429 RESOURCE_EXHAUSTED` classified by `_classify_gemini_exception()` as `quota_exceeded`, HTTP `429`).
- **HTTP `503`:**
  1. *Transient upstream unavailability* (`503 UNAVAILABLE` high demand -> `temporary_service_error`, mapped to `careai.err_provider_unavailable`).
  2. *Configuration / provider failures* (`sdk_missing`, `authentication_error`, `model_error`, `timeout_error` at `12s` backend / `15s` frontend, `network_error`, `provider_not_configured` -> `careai.err_service_unavailable` or `careai.err_translate_failed`).
- **Mitigations:** `isSubmitting` prevents duplicate concurrent requests in `static/js/care_ai.js`, bounded `12s` backend / `15s` frontend timeouts prevent hanging requests, and both `.env` / `DevelopmentConfig` load keys safely without logging secrets.

---

## 3. Verification Results

- **4-Locale Key Parity:** `575` leaf keys in `en.json`, `ta.json`, `te.json`, and `hi.json` (`0` missing, `0` extra, `0` empty values).
- **JS Syntax Check:** `node --check static/js/care_ai.js` exited `0`.
- **Focused CareAI & PWA Suite:** `.venv\Scripts\python.exe -m unittest tests/test_phase10d_careai.py tests/test_phase10e_pwa.py tests/test_phase10f_careai_refinement.py -v` -> **21/21 passed (`OK`)**, including Node VM tests for voice input, speech pause/resume/stop, clipboard copy, error classification, and Doctor Reply Translation removal.
- **Full `.venv` Test Suite (13 modules):** **86/86 passed (`OK`)**.
- **Isolated TensorFlow `.venv_tf` Suite (`tests/test_brfss_inference_service.py`):** **13/13 passed (`OK`)**.
- **Live Chrome Verification (`http://127.0.0.1:5000`):**
  - Desktop `1280×800` & Tablet `768×1024`: `0` console errors, `0` horizontal overflow (`1266 <= 1281` desktop, `753 <= 768` tablet), all 3 Doctor Reply Translation DOM nodes confirmed absent, `#careai-mic-btn` / `#careai-send-btn` / `#careai-voice-status` present and aligned, `New Conversation` resets cleanly, `/brfss-research` loads `200` with `0` console errors.
  - Mobile `390×844`: Verified clean layout and controls with no horizontal overflow via full viewport screenshot (`evaluate_script` timed out on mobile permission prompt).
  - Note: Live `POST /api/careai/chat` returned `429` during browser check due to upstream Gemini rate-limit/quota, cleanly displaying the rate-limit message without crashes.

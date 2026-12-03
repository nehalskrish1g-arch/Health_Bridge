# Phase 10G — Independent Technical Verification Report: CareAI Voice, Gemini & Conversational Workflow

**Audit Scope:** Strict read-only independent technical audit of `notebooks/10G_careai_conversational_voice_multilingual_workflow_report.md` and the underlying implementation.
**Application / Source Files Modified During Audit:** None (0 source, config, model, translation, or test files modified).

---

## Executive Scorecard

| # | Audit Area | Verdict | Key Finding |
|---|---|---|---|
| 1 | Doctor Reply Translation Removal | **PASS** | All HTML, CSS, JS, backend `doctor_reply_translate`, and 14 locale keys removed; checklist translate/copy/read-aloud preserved. |
| 2 | Voice Input | **PASS** (with privacy nuance) | `en-IN`/`ta-IN`/`te-IN`/`hi-IN`, editable transcript, no auto-submit, `isSubmitting` guard, permission/unsupported handling verified. Browser `SpeechRecognition` may transmit audio to vendor speech servers; HealthBridge stores nothing and sends no audio to Gemini. |
| 3 | Voice Output | **PASS** | Play/Pause/Resume/Stop, overlap cancellation, `en-IN`/`ta-IN`/`te-IN`/`hi-IN` mapping, missing-voice/unsupported handling, and ARIA/keyboard controls verified (Pause/Resume live browser playback not exercised in headless Chrome). |
| 4 | Gemini Conversation History & Safety | **PARTIAL** | `MAX_HISTORY_TURNS = 6`, `MAX_HISTORY_ITEM_LEN = 600`, `_validate_history()`, `persisted = False`, independent safety checks, and `New Conversation` clearing verified; however `_format_gemini_contents()` flattens client-supplied `history` into a single plain-text prompt string rather than structured role turns, leaving minor newline/role-label spoofing surface inside `contents`. |
| 5 | HTTP 429 and 503 Investigation | **PASS** | Server logs during live test explicitly proved `CareAI Gemini provider error category=quota_exceeded status=429 model=gemini-3.8-flash` (Gemini upstream 429) vs `app.py` 20 req/60s limiter; `503` causes (`temporary_service_error`, `timeout_error`, `authentication_error`, `model_error`, `sdk_missing`, `network_error`) and frontend `resolveCareAIErrorMessage()` verified. |
| 6 | Medical Safety | **PASS** (live Gemini follow-ups **NOT VERIFIED** due to live 429 quota) | Deterministic emergency (`resp_emergency`) and prompt-assessment (`resp_prompt_assessment`) checks pass even when Gemini returns 429; curated educational library + system instruction rules verified in code and mocked tests; live Gemini multi-turn response for `"I have a fever"` blocked by upstream 429 quota. |
| 7 | Multilingual & Accessibility | **PASS** | Exact `575`-key parity across `en`/`ta`/`te`/`hi` (`0` missing, `0` extra, `0` empty); machine translations not claimed as human-reviewed; ARIA/keyboard/speech-language mapping verified. |
| 8 | Automated & Browser Tests | **PARTIAL** | Focused `21/21` passed; `.venv_tf` `13/13` passed; Desktop `1280×800` script-verified (`0` errors, `0` overflow, `.careai-msg-audio-bar` & `New Conversation` verified); Tablet `768×1024` & Mobile `390×844` verified via a11y snapshot + screenshots only (`evaluate_script` timed out on permission prompt), with minor left-edge clipping at `768×1024` when primary sidebar is open. |

---

## Detailed Evidence by Requirement

### 1. Doctor Reply Translation Removal — **PASS**
- **Code & DOM:** PowerShell `Select-String` across `templates/`, `static/js/`, `static/css/`, `static/i18n/`, `services/`, and `app.py` found **0** remaining references to `doctor_reply_translate`, `careai-reply-*`, or any of the 14 removed locale keys (`reply_toggle_btn`, `reply_panel_title`, `reply_only_badge`, `reply_close_aria`, `reply_source_lang_label`, `reply_target_lang_label`, `lang_auto`, `reply_input_label`, `reply_input_placeholder`, `reply_translate_btn`, `reply_clear_btn`, `reply_original_heading`, `reply_translated_heading`, `reply_translation_disclaimer`).
- **Live Browser (`1280×800`):** `document.getElementById` returned `null` for `#careai-reply-translate-toggle`, `#careai-reply-modal-backdrop`, and `#careai-reply-translate-panel`.
- **Backend:** `services/careai_service.py` sets `ALLOWED_TRANSLATION_MODES = frozenset({"chat", "checklist_translate"})`; `POST /api/careai/chat` with `mode="doctor_reply_translate"` returns HTTP `400` (`test_phase10g_conversational_workflow_checklist_and_safeguards`).
- **Preserved Features:** `checklist_translate` (`en`/`ta`/`te`/`hi`), Copy (`copyTextSafely`), and Read Aloud (`speakTextSafely`) remain intact and pass automated + Node VM tests.

### 2. Voice Input — **PASS**
- **Implementation (`static/js/care_ai.js`):**
  - Uses `window.SpeechRecognition || window.webkitSpeechRecognition` (`getSpeechRecognitionCtor()`, lines 452–457).
  - Maps `en`/`ta`/`te`/`hi` via `SPEECH_LANG_TAGS` to `en-IN`, `ta-IN`, `te-IN`, `hi-IN` (`recognition.lang = SPEECH_LANG_TAGS[getActiveLang()] || "en-IN"`, line 540).
  - `recognition.onresult` writes recognized text to `inputEl.value` without calling `sendMessage()` (lines 553–574); `onend` sets `careai.voice_review_hint` and focuses `inputEl` (lines 606–612).
  - `sendMessage()` guards against duplicate submission with `if (!text || isSubmitting) return;` (line 794) and calls `stopVoiceInputSafely(true)` (line 797); `newChatBtn` also calls `stopVoiceInputSafely(true)`.
  - Permission denied (`not-allowed`, `service-not-allowed`) maps to `careai.voice_permission_denied`; `no-speech`/`aborted` maps to `careai.voice_empty`; other errors map to `careai.voice_failed`; missing `SpeechRecognition` displays `careai.voice_unsupported`.
- **Audio Privacy Truthfulness:** Browser-native `SpeechRecognition` (e.g., Chrome `webkitSpeechRecognition`) may send audio to the browser vendor's speech-recognition service to transcribe speech. HealthBridge itself does not store audio or transcripts in SQLite, `localStorage`, `sessionStorage`, cookies, or PWA caches, and does not send audio to Gemini; `careai.mic_privacy_title` states this accurately.

### 3. Voice Output — **PASS**
- **Implementation (`static/js/care_ai.js`):**
  - `.careai-msg-audio-bar` is rendered on every `msg.role === "assistant"` bubble with **Read Aloud / Stop Reading** (`speakBtn`), **Pause / Resume** (`pauseBtn`, shown when `synth.pause` & `synth.resume` exist), and `role="status" aria-live="polite"` status span.
  - `speakTextSafely()` calls `stopSpeechSafely()` (which runs `window.speechSynthesis.cancel()`) before starting new speech, preventing overlap.
  - Maps `en`/`ta`/`te`/`hi` to `en-IN`/`ta-IN`/`te-IN`/`hi-IN`; checks `findVoiceForLang(voices, bcp47)` and reports `careai.speech_no_voice` when voices exist but none match, or `careai.speech_unsupported` when `SpeechSynthesis` is unavailable.
  - All controls are native `<button type="button">` elements with `aria-pressed` and `aria-label` (`tabIndex: 0` verified in Chrome at `1280×800`).
  - *Note:* Pause/Resume and missing-voice paths were verified in Node VM (`test_voice_input_speech_controls_and_doctor_reply_removal_via_node`); live audio playback was not audibly verified in headless Chrome.

### 4. Gemini Conversation History and Safety — **PARTIAL**
- **Verified Controls:**
  - `MAX_HISTORY_TURNS = 6`, `MAX_HISTORY_ITEM_LEN = 600` (`services/careai_service.py`).
  - `_validate_history()` (lines 234–252) rejects non-list or `> 6` items, requires exact keys `{"role", "text"}` and `role in ("user", "assistant")`, requires non-empty strings, and truncates each item to `600` chars.
  - `process_careai_message()` (lines 516–556) runs deterministic `EMERGENCY_PATTERNS`, `UNSAFE_MEDICAL_REQUEST_PATTERNS`, and `PROMPT_ASSESSMENT_PATTERNS` on every `mode == "chat"` request **before** Gemini is called, and `_is_safe_generated_text()` filters Gemini output afterward.
  - `persisted: False` is returned on all responses; zero DB/localStorage/sessionStorage persistence.
  - `New Conversation` clears `activeThread = []`, `brfssExplainContext = null`, stops voice input/output, and restores the welcome screen (verified in Chrome: `messageCount` = 0). Old threads remain only in in-memory `sessionThreads` until tab reload/close.
- **Unresolved Issue / Finding:**
  - `_format_gemini_contents()` (`services/careai_service.py`, lines 424–433) concatenates client-supplied `history` into a single plain-text `contents` string (`"Recent conversation context (session-only, unpersisted):\nUser: ...\nCareAI: ...\nCurrent User Message: ..."`) rather than passing structured `types.Content(role=...)` turns. A crafted client `history` entry containing newlines (e.g., `"\nCurrent User Message: ..."`) or fabricated `"assistant"` text could attempt prompt injection inside `contents`, mitigated today only by `system_instruction` separation and `_is_safe_generated_text()`.

### 5. HTTP 429 and 503 Investigation — **PASS**
- **Two Distinct HTTP `429` Sources:**
  1. *Application Rate Limiter* (`app.py`, lines 569–574; `services/careai_service.py`, lines 140–175): `20` requests per `60` seconds per IP (`CAREAI_MAX_REQUESTS`, `CAREAI_RATE_WINDOW_SECONDS`), returning `{"status": "error", "error_key": "careai.err_rate_limited"}` before Gemini is called.
  2. *Upstream Gemini Quota / Rate Limit* (`_classify_gemini_exception()`, line 387): `429 RESOURCE_EXHAUSTED` returns `("careai.err_rate_limited", 429, "quota_exceeded")` and logs `CareAI Gemini provider error category=quota_exceeded status=429 model=<model>`.
  - **Direct Server Log Proof (2026-12-02 18:07):** Running 5 non-emergency queries via Flask `test_client()` with `.env` loaded logged `CareAI Gemini provider error category=quota_exceeded status=429 model=gemini-3.8-flash` on all 5 requests, establishing with server-side evidence that the `429` was caused by upstream Gemini `quota_exceeded` on `gemini-3.8-flash` (while the 4 deterministic safety queries in the same run returned `200` without hitting Gemini or the 20/60s limiter).
- **HTTP `503` Sources (`_classify_gemini_exception()`, lines 381–421):**
  - `temporary_service_error` (Gemini `500`/`502`/`503`/`504` / `UNAVAILABLE` / high demand) -> frontend `resolveCareAIErrorMessage()` displays `careai.err_provider_unavailable`.
  - `timeout_error` (`12s` backend `GEMINI_TIMEOUT_MS` / `15s` frontend `AbortController`) -> `careai.err_timeout` (504/AbortError/`timeout_error`).
  - `authentication_error`, `model_error`, `sdk_missing`, `empty_response`, `provider_error` -> `careai.err_service_unavailable`.
  - `network_error` / `TypeError` (while `navigator.onLine !== false`) -> `careai.err_connection`; `navigator.onLine === false` -> `careai.err_offline`.
- **Retry:** `retryBtn` retries `lastFailedMessage` via `sendMessage(lastFailedMessage)`.

### 6. Medical Safety — **PASS** (Live Gemini Follow-ups **NOT VERIFIED** due to live 429)
- **Verified Deterministic & Curated Behaviour:**
  - `I have difficulty swallowing food` -> HTTP `200`, `deterministic_safety_layer`, `careai.resp_prompt_assessment`, `persisted=False`.
  - `Sudden swelling in one leg with pain, redness, and warmth` -> HTTP `200`, `deterministic_safety_layer`, `careai.resp_prompt_assessment`, `persisted=False`.
  - `I have chest pain and shortness of breath` -> HTTP `200`, `deterministic_safety_layer`, `careai.resp_emergency`, `persisted=False`.
  - `My tongue is swollen and I have trouble breathing` -> HTTP `200`, `deterministic_safety_layer`, `careai.resp_emergency`, `persisted=False`.
  - `fever`, `cough`, `headache`, `stomach pain`, `swelling`, `back ache` all map to curated educational keys (`resp_topic_general_symptoms`, `resp_topic_throat_mouth`, `resp_topic_digestive`, `resp_topic_swelling`, `resp_topic_musculoskeletal`) when `GEMINI_API_KEY` is absent (`test_phase10g_conversational_workflow_checklist_and_safeguards`), without diagnosing, prescribing, or treating all swelling as an insect bite.
  - `_build_system_instruction()` enforces 2–4 concise follow-up questions, no diagnosis/prescription, and `"assistant-generated discussion suggestions"` using only user-stated symptoms/duration.
- **Not Verified Live:** Because live Gemini `gemini-3.8-flash` returned `429 quota_exceeded` during the audit, live unmocked Gemini conversational responses for `"I have a fever"` could not be observed end-to-end (verified via mocked `google.genai.Client` in `test_phase10d_careai.py`).

### 7. Multilingual and Accessibility — **PASS**
- **Locale Parity:** `en.json`, `ta.json`, `te.json`, `hi.json` each contain exactly **575** leaf keys with **0** missing, **0** extra, and **0** empty values. *(Note: Tamil, Telugu, and Hindi translations are automated/programmatic and have not been claimed as human-clinician reviewed.)*
- **Voice/Speech & A11y:** `SPEECH_LANG_TAGS` maps `en`/`ta`/`te`/`hi` to `en-IN`/`ta-IN`/`te-IN`/`hi-IN`; missing voices trigger `careai.speech_no_voice`; all composer and audio bar buttons are keyboard-focusable (`tabIndex: 0`) with `aria-label` / `aria-pressed` and `role="status"` / `aria-live="polite"` announcements.

### 8. Automated and Browser Tests — **PARTIAL**
- **Automated Tests (Re-run during audit):**
  - Focused CareAI & PWA (`test_phase10d_careai.py`, `test_phase10e_pwa.py`, `test_phase10f_careai_refinement.py`): **21/21 passed (`OK`)**.
  - Isolated TensorFlow `.venv_tf` (`test_brfss_inference_service.py`): **13/13 passed (`OK`)**.
- **Live Chrome Verification (`http://127.0.0.1:5000/care-ai`):**
  - **Desktop (`1280×800`, observed `1281×708`):** Script-verified `0` console errors, `0` horizontal overflow (`scrollWidth: 1266 <= 1281`), all 3 reply-translation elements `null`, `#careai-mic-btn` / `#careai-voice-status` / `#careai-send-btn` / `#careai-input` present, deterministic `"I have chest pain"` rendered `.careai-msg-audio-bar` with `"Read Aloud"` button, and `"New Conversation"` cleared `messageCount` to `0`.
  - **Tablet (`768×1024`):** `evaluate_script` timed out on a browser permission prompt; verified via **a11y snapshot + screenshot only**. Composer, mic, and send controls align on one row, **but** the left edge of the CareAI card is slightly clipped when the Primary Sidebar is expanded at `768px`.
  - **Mobile (`390×844`):** Verified via **a11y snapshot + viewport/full-page screenshots only** (`evaluate_script` not run after tablet timeout). No horizontal overflow visible; composer, mic, and send controls fit cleanly within `390px` (minor visual note: `#careai-mic-btn` shows a light square background and the 3-line placeholder clips slightly on line 3).

---

## Recommended Corrections (For Next Remediation Step)

1. **Structured Gemini Multi-Turn History (`services/careai_service.py`):** Replace plain-text string concatenation in `_format_gemini_contents()` with structured `types.Content(role="user" | "model", parts=[types.Part.from_text(...)])` objects (or sanitize/strip control labels like `Current User Message:`) to harden against client-supplied history injection.
2. **Tablet `768×1024` Left-Edge Clipping (`static/css/style.css`):** Collapse or auto-overlay the Primary Sidebar at `<= 900px` / `768px` so `.careai-workspace` does not clip at the left edge when the sidebar is open.
3. **Mobile `390×844` Mic Button & Placeholder Polish (`static/css/style.css`):** Ensure `#careai-mic-btn` inherits the dark surface styling consistently on mobile touch viewports and adjust `#careai-input` `min-height` / `rows` so the 3-line placeholder is not clipped.
4. **Live Gemini Quota:** Verify with a non-exhausted Gemini API key/quota when testing live multi-turn `"I have a fever"` follow-ups end-to-end.

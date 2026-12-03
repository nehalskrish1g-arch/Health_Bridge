# Phase 10F — CareAI Compact Interface, Doctor Checklist Translation & Focused Pharmacy Discovery Report

**Project:** Multilingual Deep Learning-Based Multi-Cancer Health Awareness and Colorectal Guidance System
**Main Website Brand:** HealthBridge (provisional)
**AI Assistant Brand:** CareAI
**Phase:** Phase 10F — CareAI UI Refinement
**Report Status:** Pending Independent Review

---

## 1. Implementation Summary

### 1.1 Compact CareAI Workspace & Preserved Layout
- Preserved the approved CareAI layout in [templates/care_ai.html](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/templates/care_ai.html) and [static/css/style.css](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/static/css/style.css) (HealthBridge main navigation sidebar, CareAI conversation sidebar, CareAI header and safety banner, main chat panel, welcome message, starter suggestions, error/retry placement, and bottom chat composer).
- Updated [static/css/style.css](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/static/css/style.css):
  - On desktop/laptop (`@media (min-width: 901px)`), `.careai-workspace` uses `height: clamp(480px, calc(100vh - 155px), 760px)` with `.careai-sidebar` (`height: 100%; overflow-y: auto;`), `.careai-main` flex-column (`min-height: 0`), independent scrollable `.careai-chat-scroll` (`flex: 1 1 auto; min-height: 0; overflow-y: auto;`), and pinned `.careai-composer` (`flex-shrink: 0`).
  - Added `.careai-state-box[hidden], .careai-error-box[hidden] { display: none; }` so `#careai-error` stays hidden on initial load.
  - Compacted `.careai-safety-banner` (`padding: 0.45rem 0.85rem; font-size: 0.82rem;`) so the disclaimer stays visible without consuming excessive vertical space.
  - On mobile/tablet (`<= 900px`), `.careai-workspace` allows natural vertical height, `.hb-topbar-inner` wraps cleanly, and `.hb-topbar .lang-select` is constrained (`max-width: 130px`) with `overflow-x: hidden` on the shell to prevent horizontal overflow.
- Bumped Service Worker cache version to `hb-pwa-v2` in [static/sw.js](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/static/sw.js) and asset query strings to `?v=20261202` in [templates/base.html](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/templates/base.html) and [templates/care_ai.html](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/templates/care_ai.html).

### 1.2 Three Simplified Starter Suggestions & Inside-Bubble Doctor Checklist Translation
- Updated [templates/care_ai.html](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/templates/care_ai.html), [templates/_icons.html](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/templates/_icons.html) (`languages`, `stethoscope`, `leaf` icons), and [static/js/care_ai.js](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/static/js/care_ai.js):
  - Replaced the 5 starter cards with **3** rounded chat-style suggestion bubbles under `"SUGGESTED QUESTIONS"`:
    1. `"Explain common health problems."` (`careai.prompt_1`)
    2. `"What should I discuss with my doctor?"` (`careai.prompt_2`)
    3. `"What healthy habits can improve my overall health?"` (`careai.prompt_3`)
  - Placed `#careai-doctor-translate-trigger` (`languages` icon) **inside** the second suggestion bubble (`div.careai-prompt-card.careai-prompt-card-composite`) on the right with `background: transparent;`, `border: none;`, `border-radius: 9999px;`, `color: #7dd3fc;`, and subtle hover/focus highlight (`rgba(56, 189, 248, 0.14)`).
  - Selecting the second suggestion (or its inside-bubble translate button) marks the assistant checklist message with `isDoctorChecklist: true`, preserving `msg.originalText`, rendering a target-language selector (`en`, `ta`, `te`, `hi`, defaulting to the active website language), **Translate Checklist** button, **Show Original / Show Translated** toggle, and inline error display inside the same assistant message bubble.

### 1.3 Focused Pharmacy Discovery Experience
- Updated [templates/care_ai.html](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/templates/care_ai.html), [static/js/care_ai.js](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/static/js/care_ai.js), and [static/css/style.css](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/static/css/style.css):
  - Opening Pharmacy Discovery toggles `.careai-pharmacy-mode`, hiding the full CareAI sidebar, welcome screen, starter cards, full chat scroll, and bottom composer.
  - Displays manual area/PIN search, explicit **"Find pharmacies near me"** button (`#careai-location-btn`, requesting geolocation only on click), external OpenStreetMap search link from `/api/careai/pharmacy-discovery`, and a separate **Official Online Pharmacies** section (`Jan Aushadhi`, `Apollo Pharmacy`, `Tata 1mg`, `PharmEasy`) with explicit disclaimers (no invented pharmacies, ratings, addresses, or live stock claims).
  - Added floating compact CareAI chat icon (`#careai-pharmacy-chat-fab`) and non-obstructive quick-chat popover (`#careai-pharmacy-chat-popover`) that opens/closes without leaving Pharmacy Discovery.

---

## 2. Multilingual Parity

- Updated `static/i18n/en.json`, `static/i18n/ta.json`, `static/i18n/te.json`, and `static/i18n/hi.json` with all `careai.*` and `brfss_explorer.explain_score_tooltip` keys (`suggested_questions_heading`, `prompt_1`–`prompt_3`, `err_offline`, `err_timeout`, `err_connection`, `err_service_unavailable`, updated `err_provider_unavailable`, `brfss_explain_intro`, `brfss_explain_body`, translation bar, focused pharmacy, and quick-chat popover).
- Verified **544** leaf keys across all four locales (`en`, `ta`, `te`, `hi`) with **0** missing, **0** extra, and **0** empty values (draft translations pending qualified human review).

---

## 3. Regression Test Results

- **Focused BRFSS, CareAI & PWA Suites** ([tests/test_brfss_explorer_frontend.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/tests/test_brfss_explorer_frontend.py), [tests/test_brfss_research_explorer_integration.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/tests/test_brfss_research_explorer_integration.py), [tests/test_phase10d_careai.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/tests/test_phase10d_careai.py), [tests/test_phase10e_pwa.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/tests/test_phase10e_pwa.py), [tests/test_phase10f_careai_refinement.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/tests/test_phase10f_careai_refinement.py)): **37/37 passed in 8.804s** (`0` failures, `0` skipped).
- **Full `.venv` Regression Suite** (13 modules): **84/84 passed in 20.408s** (`0` failures, `0` skipped).
- **`.venv_tf` BRFSS Inference Suite** ([tests/test_brfss_inference_service.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/tests/test_brfss_inference_service.py)): **13/13 passed in 4.690s** (`0` failures, `0` skipped).

---

## 4. Live Chrome Browser Verification

Verified in Google Chrome on `http://127.0.0.1:5000/care-ai` after unregistering the prior `hb-pwa-v1` Service Worker and clearing stale caches (`hb-static-hb-pwa-v1`, `hb-pages-hb-pwa-v1`):

- **Desktop (`1280×800`):**
  - Initial load: `0` console errors; `#careai-error` hidden (`hidden: true`, `display: none`).
  - Layout preserved: HealthBridge main sidebar, CareAI conversation sidebar, CareAI header and safety banner, main chat panel, `#careai-welcome` with `"SUGGESTED QUESTIONS"` and the 3 rounded suggestion bubbles, and bottom composer visible.
  - `#careai-doctor-translate-trigger` verified inside Card 2 on the right (`backgroundColor: rgba(0, 0, 0, 0)`, `border: 0px none rgb(125, 211, 252)`).
  - Independent click verification: clicking `#careai-doctor-translate-trigger` and clicking Card 2's main text button (`button.careai-prompt-card-main[data-prompt-key="careai.prompt_2"]`) each independently dispatched `POST /api/careai/chat` (returning live HTTP `503` `careai.err_provider_unavailable` and displaying `#careai-error` + `Retry`).
  - Screenshot: [desktop_careai_1280x800.png](file:///C:/Users/nehal/.gemini/antigravity/brain/752a2ef8-5cff-474b-b22c-7b90ea53b3e4/.system_generated/steps/36/media_0.png)
- **Mobile (`390×844`):**
  - `0` console errors; zero horizontal overflow (`scrollWidth: 390`, `innerWidth: 390`).
  - Topbar wrapped cleanly and welcome cards + composer fit within the viewport width.
  - Screenshot: [mobile_careai_390x844.png](file:///C:/Users/nehal/.gemini/antigravity/brain/752a2ef8-5cff-474b-b22c-7b90ea53b3e4/.system_generated/steps/101/media_0.png)

---

## 5. Live Gemini Recovery, Error Classification & Safety Verification

| Check | Status | Observed Evidence |
| :--- | :--- | :--- |
| **`.env` & `GEMINI_API_KEY` / `GEMINI_MODEL` Loading** | **PASS** | `DevelopmentConfig` (`config.py`) loads `.env` via `load_local_dotenv()`; `launch_dev.py` also loads `.env` into `child_env` via `_load_dotenv_into_env()` without overwriting explicit env vars or logging secrets. Verified `GEMINI_API_KEY` present (`len: 53`) and `GEMINI_MODEL=gemini-3.8-flash`. |
| **Account & SDK Model Support** | **PASS** | `google-genai` `3.6.1` `client.models.list()` returned `28` models including `models/gemini-3.8-flash` (confirming valid key and supported model). |
| **Provider Error Classification & Sanitisation** | **PASS** | Added `_classify_gemini_exception()` in [services/careai_service.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/services/careai_service.py) and `error_category` in [app.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/app.py), distinguishing `quota_exceeded` (`429`), `authentication_error` (`503`), `model_error` (`503`), `network_error` (`503`), and `temporary_service_error` (`503`) without leaking secrets or prompts. |
| **Deterministic Pre- & Post-Response Safety** | **PASS** | Verified in `tests/test_phase10d_careai.py` (`test_careai_csrf_and_safety_architecture`, `test_expanded_paraphrased_negated_ambiguous_and_multilingual_safety`, `test_gemini_mocked_success_safety_errors_and_rate_limit`): emergency prompts (`en`/`ta`/`te`/`hi`), prompt-assessment symptoms, diagnosis/prescription/dosage/medication-change requests bypass Gemini; negated wording and ambiguous non-emergency symptoms do not false-trigger; post-response filter blocks unsafe LLM outputs. |
| **CareAI UX & 4-Locale Parity** | **PASS** | Verified 3 suggested questions, inside-bubble doctor checklist translation controls, original/translated preservation, loading/error/retry states, and `544` locale keys across `en`/`ta`/`te`/`hi`. |
| **Live Gemini Smoke & Browser Checks (`POST /api/careai/chat`)** | **INTERMITTENT (200 & 503)** | Live requests with `gemini-3.8-flash` returned HTTP `200` (`source_mode="gemini_api"`) on one live browser request and HTTP `503` (`error_key="careai.err_provider_unavailable"`, `error_category="temporary_service_error"`) on separate requests due to upstream demand spikes. No responses were fabricated and the configured model was not silently switched. |

---

---

## 6. Offline vs Provider-503 Error State Separation Verification

- **Root Cause Identified:**
  1. When `/care-ai` navigation failed (e.g., during server stop/restart or genuine offline mode), [static/sw.js](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/static/sw.js) (`network_only` navigation fallback) served `/offline` (`"You Are Currently Offline"`).
  2. In [static/js/care_ai.js](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/static/js/care_ai.js), `fetch("/api/careai/chat")` lacked `navigator.onLine` checks, `AbortController` timeout handling, non-JSON HTTP error handling, and `error_category` routing, so network/timeout/provider failures were not cleanly separated from genuine offline state.
- **Files Changed:**
  - [static/js/care_ai.js](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/static/js/care_ai.js): Added `isBrowserOffline()`, `resolveCareAIErrorMessage()`, and `postCareAIJson()` (`15000ms` `AbortController` timeout) across main chat, checklist translation, and pharmacy quick chat.
  - [static/i18n/en.json](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/static/i18n/en.json), [ta.json](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/static/i18n/ta.json), [te.json](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/static/i18n/te.json), [hi.json](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/static/i18n/hi.json): Added `careai.err_offline`, `careai.err_timeout`, `careai.err_service_unavailable`, and updated `careai.err_provider_unavailable` (`"CareAI is temporarily unavailable. Please try again shortly."`).
  - Preserved `hb-pwa-v2`, `NetworkOnly` for `/care-ai` and `/api/careai/chat`, and `Cache-Control: no-store, private` protections in [static/sw.js](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/static/sw.js) and [static/js/pwa.js](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/static/js/pwa.js).
- **Live Browser & Node Verification:**
  - **Online + Gemini HTTP `200`:** `"Explain common health problems."` returned HTTP `200` (`model: "gemini-3.8-flash"`, `source_mode: "gemini_api"`), `#careai-error` and `#hb-offline-indicator` remained hidden.
  - **Online + Gemini HTTP `503`:** `"What is colorectal cancer?"` returned HTTP `503` (`error_category: "temporary_service_error"`), `#careai-error-text` displayed `"CareAI is temporarily unavailable. Please try again shortly."`, and `#hb-offline-indicator` remained hidden.
  - **Online + Timeout / Rate Limit / Other Provider Failures:** Verified via Node (`test_careai_error_state_separation_and_pwa_reconnection_via_node`).
  - **Genuine Offline + Reconnection:** Enabling Chrome `Offline` emulation revealed `#hb-offline-indicator` and displayed `"You are offline. Please check your internet connection and try again."` in `#careai-error-text`; restoring online hid `#hb-offline-indicator`.
  - **Pharmacy Discovery (`POST /api/careai/pharmacy-discovery` -> `200`) & Homepage (`/`, `200`):** Verified working cleanly.

---

## 7. Final Error Classification & BRFSS Score Explanation Through CareAI

### 7.1 Final Network vs Timeout Error Classification
- Updated `_classify_gemini_exception()` in [services/careai_service.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/services/careai_service.py) to separate `timeout_error` from `network_error`.
- Updated `resolveCareAIErrorMessage()` in [static/js/care_ai.js](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/static/js/care_ai.js) so all states are cleanly separated:
  - `navigator.onLine === false` → `careai.err_offline` (genuine offline).
  - `AbortError` / HTTP `504` / `timeout_error` → `careai.err_timeout` (request timeout).
  - Browser online + `TypeError` / connection failure / `network_error` → `careai.err_connection` (network/connection error, not timeout).
  - HTTP `503` (`temporary_service_error`) → `careai.err_provider_unavailable`.
  - HTTP `429` (`quota_exceeded`) → `careai.err_rate_limited`.
  - Other provider errors (`authentication_error`, `model_error`, `provider_error`, `empty_response`, `sdk_missing`) → `careai.err_service_unavailable`.

### 7.2 BRFSS Score Information Icon & CareAI Explanation
- **Model Semantics Source of Truth:** Based on [notebooks/05_brfss_preprocessing_report.md](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/notebooks/05_brfss_preprocessing_report.md), [notebooks/07F_brfss_deep_learning_training_report.md](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/notebooks/07F_brfss_deep_learning_training_report.md), [services/brfss_inference_service.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/services/brfss_inference_service.py), and [services/brfss_research_explorer_service.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/services/brfss_research_explorer_service.py):
  - Raw BRFSS variable: CDC calculated variable **`_CRCREC3`** (adults aged 45–75).
  - Target mapping (`CRC_SCREENING_UPTODATE`): `_CRCREC3 == 1.0` → **Class `1` (`Up-to-Date`)** (met USPSTF colorectal cancer screening recommendations); `_CRCREC3 in {2.0, 3.0}` → **Class `0` (`Not Up-to-Date` / Non-Adherent)** (outdated or never screened).
  - Deployed inference output (`research_score`): raw, **uncalibrated** sigmoid scalar `[0.0, 1.0]` for **Class 1** from `selected_mlp_model.keras` evaluated at frozen threshold **`0.50`** (`>= 0.50` → `pattern_up_to_date_aligned`, `< 0.50` → `pattern_not_up_to_date_aligned`).
  - Scientific audit correction: Corrected an earlier `_CRCREC2` typo to **`_CRCREC3`** in [services/careai_service.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/services/careai_service.py), [static/js/care_ai.js](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/static/js/care_ai.js), and all 4 locale files (`en`/`ta`/`te`/`hi`), and ensured explicit statements on cross-sectional causality, non-attribution of individual feature contributions, and non-confirmation of individual screening status.
- **UI & Hand-off:** Added `#brfss-score-explain-btn` (`ⓘ`, `"What does this score mean?"`) beside `#brfss-explorer-score-value` in [templates/brfss_research.html](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/templates/brfss_research.html) and [static/js/main.js](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/static/js/main.js) (`brfss-score-info-btn` in [static/css/style.css](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/static/css/style.css)).
- **Privacy & Safeguards:** Clicking `#brfss-score-explain-btn` passes only minimal `{ score, threshold, pattern }` to `/care-ai` (never the 6-field input profile), strips query params via `history.replaceState` with zero `localStorage`/`sessionStorage` persistence, clears context on `New Conversation`, enforces strict `brfss_context` validation + system-instruction + post-response safeguards in [services/careai_service.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/services/careai_service.py), and renders a deterministic BRFSS explanation fallback if Gemini is unavailable (`503`).
- **Live Chrome Verification:**
  - Submitted BRFSS profile → score `0.5612`, `#brfss-score-explain-btn` visible on desktop (`1280×800`) and mobile (`390×844`) with zero overflow.
  - Clicking `#brfss-score-explain-btn` opened `/care-ai` (query string stripped, zero storage persistence) and immediately displayed the uncalibrated sigmoid explanation.
  - Follow-up `"Does this mean I have colorectal cancer?"` sent `brfss_context` without any 6-field input profile; when Gemini returned `503` (`temporary_service_error`), CareAI displayed the safe fallback explanation.
  - Clicking `#careai-new-chat` cleared the BRFSS context and restored the clean welcome screen.

---

## 8. Outstanding Limitations

1. **Live Gemini Intermittent Capacity:** `gemini-3.8-flash` succeeded (`200`) on one live browser request and returned `503 UNAVAILABLE` (`temporary_service_error`) on other requests due to upstream demand spikes.
2. **External Pharmacy Provider:** `/api/careai/pharmacy-discovery` continues to return `external_map_provider_not_configured` with an external OpenStreetMap search URL rather than inline live physical pharmacy listings or live medicine stock.
3. **Human Translation Review:** All `en`/`ta`/`te`/`hi` UI strings (including the `544` draft keys) require native-speaker clinical/editorial review before public release.

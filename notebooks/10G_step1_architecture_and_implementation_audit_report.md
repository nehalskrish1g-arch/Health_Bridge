# Phase 10G — Step 1: Read-Only Architecture & Implementation Audit Report

**Project:** HealthBridge — Multilingual Deep Learning-Based Multi-Cancer Health Awareness and Colorectal Guidance System
**AI Assistant Brand:** CareAI
**Phase:** Phase 10G — Step 1 (Read-Only Architecture & Implementation Audit)
**Status:** Audit Complete — Awaiting Review Before Step 2 Implementation

> [!NOTE]
> **Read-Only Audit Confirmation:** No existing project source files, templates, stylesheets, scripts, locale files, model artifacts, database schemas, dependencies, or environment configurations were modified, created, deleted, or overwritten during this audit. Only this report file (`notebooks/10G_step1_architecture_and_implementation_audit_report.md`) was created.

---

## 1. Executive Summary

This read-only audit inspects the completed Phase 10F implementation and defines an evidence-based, phased implementation plan for Phase 10G across four areas while preserving HealthBridge's existing light-themed shell, CareAI's full-width dark workspace, dual Python environments (`.venv` and `.venv_tf`), TensorFlow inference isolation, PWA privacy protections (`hb-pwa-v2`, `NetworkOnly` for `/care-ai` and `/api/`), and deterministic medical-safety layers:

1. **Doctor Communication & Translation:** Checklist translation (`en`/`ta`/`te`/`hi`), original/translated toggling, and `#careai-doctor-translate-trigger` already exist in [static/js/care_ai.js](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/static/js/care_ai.js) and [templates/care_ai.html](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/templates/care_ai.html); **Copy**, **Read-Aloud (`speechSynthesis`)**, and **Doctor Reply Translation** (paste/enter clinician reply with strict meaning-preserving translation and zero persistence) remain to be implemented.
2. **BRFSS Research Score Explanation:** The verified inference chain (`_CRCREC3` → `CRC_SCREENING_UPTODATE` → `selected_mlp_model.keras` sigmoid Class 1 → `DECISION_THRESHOLD = 0.50` → `#brfss-score-explain-btn` → `/care-ai`) is operational and scientifically accurate; Phase 10G will add an inline score/threshold/class breakdown card on `/brfss-research` and an **explicit opt-in** concise non-identifying input summary (e.g., age band, diabetes status, physical activity status) plus guided follow-up chips in CareAI.
3. **Expanded Common Health Problems:** `TOPIC_MATCHERS` in [services/careai_service.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/services/careai_service.py) currently covers 6 broad topics; Phase 10G will expand curated educational guidance across 6 structured symptom categories (Throat & Mouth, Skin & Insect-Related, Swelling, Digestive, General, Musculoskeletal) with explicit deterministic `PROMPT_ASSESSMENT_PATTERNS` for sudden one-sided leg swelling and difficulty swallowing, plus qualified clinical review flags.
4. **Pharmacy Discovery & Map Integration:** Phase 10F provides manual area/PIN search, explicit-consent geolocation, external OpenStreetMap search URLs, and 4 Official Online Pharmacies (`stock_verified: false`). **Option A (OpenStreetMap-based free/low-cost approach)** is recommended as the initial implementation over **Option B (Google Maps Platform)** to avoid billing activation and API cost exposure.

---

## 2. Existing Phase 10F Implementation Inventory

### 2.1 Backend & Configuration
- **[app.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/app.py):**
  - `_SanitizedFlask.log_exception()` (L55–69), `create_app()` (L72+), `@app.after_request` setting `Cache-Control: no-store, private` on authenticated/sensitive routes (L142, L161), `no-cache` on `/sw.js` and `/manifest.webmanifest` (L180, L190).
  - Research & CareAI APIs: `POST /api/brfss-research-explorer` (L495–536), `POST /api/careai/chat` (L541–588, returning `error_key` and `error_category`), `POST /api/careai/pharmacy-discovery` (L590–617), and sanitized error handlers (L622+).
- **[launch_dev.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/launch_dev.py):** Trusted dual-process launcher generating per-launch `BRFSS_INFERENCE_TOKEN`, loading `.env` via `_load_dotenv_into_env()` without overwriting or logging secrets, starting `.venv_tf` (`services.brfss_inference_service` on `127.0.0.1:5051`) and `.venv` Flask (`127.0.0.1:5000`, reloader disabled).
- **[services/careai_service.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/services/careai_service.py):**
  - `ALLOWED_LANGUAGES = {"en", "ta", "te", "hi"}`, `DEFAULT_GEMINI_MODEL = "gemini-3.8-flash"`, `GEMINI_TIMEOUT_MS = 12_000`, `MAX_MESSAGE_LEN = 1000`, `CAREAI_MAX_REQUESTS = 20` per `60s`.
  - Pre-response deterministic checks: `EMERGENCY_PATTERNS`, `UNSAFE_MEDICAL_REQUEST_PATTERNS`, `PROMPT_ASSESSMENT_PATTERNS`, `_strip_negated_clauses()`.
  - Post-response filter: `_is_safe_generated_text()` (`UNSAFE_GENERATED_PATTERNS`, `UNSAFE_BRFSS_GENERATED_PATTERNS`).
  - Provider classification: `_classify_gemini_exception()` distinguishing `quota_exceeded` (`429`), `authentication_error` (`503`), `model_error` (`503`), `timeout_error` (`503`), `network_error` (`503`), and `temporary_service_error` (`503`).
  - `brfss_context` validation: `_validate_brfss_context()` accepts only `{score, threshold, pattern}` and rejects unexpected keys.
  - Pharmacy discovery: `validate_pharmacy_discovery_payload()`, `build_pharmacy_discovery_response()`.
- **[services/brfss_inference_service.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/services/brfss_inference_service.py)** & **[services/brfss_research_explorer_service.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/services/brfss_research_explorer_service.py):**
  - Frozen Keras MLP (`model/BRFSS_DL/selected_mlp_model.keras`) trained on `CRC_SCREENING_UPTODATE` derived from CDC `_CRCREC3` (`1.0 -> Class 1 Up-to-Date`, `{2.0, 3.0} -> Class 0 Not Up-to-Date`), outputting uncalibrated sigmoid Class 1 score evaluated at `DECISION_THRESHOLD = 0.50`.
- **[services/auth_service.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/services/auth_service.py)**, **[services/csrf_service.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/services/csrf_service.py)**, **[services/screening_guidance_service.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/services/screening_guidance_service.py):** SQLite auth/appearance persistence, session-bound HMAC CSRF tokens, deterministic screening-guidance logic.

### 2.2 Frontend, Locales & PWA
- **Templates (`templates/`):** 18 templates including `base.html`, `care_ai.html`, `brfss_research.html`, `nhis_research.html`, `screening_guidance.html`, `health_awareness.html`, `offline.html`, `_icons.html` (macros including `info`, `languages`, `stethoscope`, `leaf`, `external-link`, `map-pin`).
- **JavaScript (`static/js/`):** `care_ai.js`, `main.js`, `pwa.js`, `appearance.js`, `password_toggle.js`, `profile_menu.js`.
  - **Browser Storage Audit:** `localStorage` is used **only** in `appearance.js` (`hb_appearance_prefs`) and `main.js` (`preferred_language`). `sessionStorage` is unused across all JS files.
  - **Clipboard & Speech APIs:** Neither `navigator.clipboard` nor `window.speechSynthesis` is currently implemented anywhere in `static/js/`.
- **Stylesheet (`static/css/style.css`):** Includes responsive breakpoints (`@media (max-width: 900px)`), `.brfss-score-info-btn`, CareAI dark workspace styling, and 5 `@media (prefers-reduced-motion: reduce)` blocks (L1208, L2105, L2189, L2332, L2754).
- **Locales (`static/i18n/` — note: stored in `static/i18n/`, not `static/locales/`):** `en.json`, `ta.json`, `te.json`, `hi.json` — verified **544** leaf keys in each locale, **0** missing, **0** extra, **0** empty values.
- **PWA:** [static/manifest.webmanifest](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/static/manifest.webmanifest) (`standalone`, `#0b3b66`, `icon-192.png`, `icon-512.png`), [static/sw.js](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/static/sw.js) (`CACHE_VERSION = "hb-pwa-v2"`, `NetworkOnly` for `/api/` and `/care-ai`, strict `isCacheableResponse()` checks).
- **Configuration & Dependencies:** [requirements.txt](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/requirements.txt) lists `pandas>=3.1.1`, `numpy>=2.5.5`, `matplotlib>=3.11.2`, `seaborn>=0.13.2`, `scikit-learn>=1.9.1`, `Flask>=3.1.3`, `google-genai==3.6.1`. `.env.example` is **not** currently present in the repository root.

---

## 3. Reusable Components and Existing Functionality

| Area | Existing Reusable Assets |
| :--- | :--- |
| **Doctor Communication** | `careai.prompt_2`, `#careai-doctor-translate-trigger`, `renderMessages()` checklist bar (`<select>` for `en`/`ta`/`te`/`hi`, `Translate Checklist` button, `Show Original / Show Translated` toggle), `msg.originalText` & `msg.translatedText` preservation. |
| **BRFSS Explanation** | `validate_brfss_explorer_payload()`, `_validate_internal_response()`, `showExplorerResult()`, `#brfss-score-explain-btn`, `parseBrfssContextFromUrl()`, `buildBrfssExplanationText()`, `_validate_brfss_context()`, `_build_system_instruction()`. |
| **Health Awareness** | `EMERGENCY_PATTERNS`, `UNSAFE_MEDICAL_REQUEST_PATTERNS`, `PROMPT_ASSESSMENT_PATTERNS`, `_strip_negated_clauses()`, `TOPIC_MATCHERS`, `_is_safe_generated_text()`. |
| **Pharmacy Discovery** | `#careai-pharmacy-panel`, `.careai-pharmacy-mode`, `#careai-location-btn`, `validate_pharmacy_discovery_payload()`, `build_pharmacy_discovery_response()`, 4 Official Online Pharmacy links, `#careai-pharmacy-chat-fab` & quick-chat popover. |
| **UI & Security** | `hb_icon()` SVG macro, `postCareAIJson()` + `resolveCareAIErrorMessage()`, CSRF meta token + `csrf_service.py`, `is_careai_rate_limited()`, `hb-pwa-v2` SW rules. |

---

## 4. Missing Features and Identified Gaps

### 4.1 Doctor Communication & Translation Gaps
- **Missing Copy & Read-Aloud:** No clipboard copy button or `window.speechSynthesis` read-aloud control exists on doctor checklist bubbles (nor graceful fallback when `speechSynthesis` or locale voices are unavailable).
- **Missing Doctor Reply Translation:** No UI input/modal/panel or dedicated translation boundary exists for a patient to paste/enter a doctor's reply and translate it into their preferred language without adding medical interpretation or persisting the reply.
- **Checklist Length Truncation:** `translateChecklistMessage()` in `care_ai.js` (L392) currently slices `origText.slice(0, 750)` to fit inside `MAX_MESSAGE_LEN = 1000` alongside the prompt wrapper; a dedicated `translation_mode` or structured backend translation helper would avoid truncating longer checklists while keeping strict length bounds.

### 4.2 BRFSS Research Score Explanation Gaps
- **Explorer Inline Explanation:** `#brfss-explorer-result` in `templates/brfss_research.html` displays the score, `0.50` threshold, pattern label, and 1-sentence disclaimer, but does **not** display an inline breakdown of Class 1 (`Up-to-Date`), Class 0 (`Not Up-to-Date`), threshold `0.50` semantics, or a clear `"Ask CareAI about this result"` action label beside/below the score.
- **Opt-In Concise Input Summary & Follow-Up Chips:** Users cannot yet optionally share a concise, validated, non-identifying summary (e.g., age band `45–54` / `55–64` / `65–75`, diabetes status, physical activity status) via a separate explicit opt-in action, nor are there quick follow-up prompt chips in CareAI for the documented BRFSS questions.

### 4.3 Expanded Common Health Problems Gaps
- `TOPIC_MATCHERS` in `services/careai_service.py` covers only 6 general topics and lacks structured 6-part educational guidance (meaning, possible non-diagnostic causes, safe self-care/prevention, what to avoid, when to consult a clinician, urgent/emergency warning signs) across:
  - **Throat & Mouth** (throat pain/irritation, mouth ulcers/sores, difficulty swallowing)
  - **Skin & Insect-Related** (insect bites, itching, rashes, redness & local swelling)
  - **Swelling** (ankle, leg, localised swelling)
  - **Digestive** (stomach pain, acidity/heartburn, bloating, constipation, diarrhoea)
  - **General** (fever, cough, headache, dizziness, fatigue)
  - **Musculoskeletal** (joint, muscle, back pain)
- `PROMPT_ASSESSMENT_PATTERNS` lacks deterministic matches for **sudden one-sided leg swelling** (especially with pain, redness, or warmth) and **difficulty swallowing** (dysphagia).

### 4.4 Pharmacy Discovery & Map Gaps
- No embedded interactive map or nearby pharmacy list is implemented yet; `/api/careai/pharmacy-discovery` returns `external_map_provider_not_configured` with a link to `openstreetmap.org/search`.

---

## 5. File-by-File Implementation Plan (Proposed for Steps 2–7)

| Step | Target Files | Planned Changes |
| :--- | :--- | :--- |
| **Step 2 (Doctor Comms)** | `templates/care_ai.html`, `static/js/care_ai.js`, `static/css/style.css`, `services/careai_service.py`, `static/i18n/*.json` | Add **Copy** & **Read-Aloud** (`speechSynthesis` with locale BCP-47 tags `en-IN`/`ta-IN`/`te-IN`/`hi-IN` and unsupported-voice fallback) on checklist bubbles; add **Translate Doctor's Reply** sub-panel/action with `mode: "doctor_reply_translate"` (strict meaning preservation, zero medical interpretation, zero storage). |
| **Step 3 (BRFSS Explanation)** | `templates/brfss_research.html`, `static/js/main.js`, `static/js/care_ai.js`, `services/careai_service.py`, `static/css/style.css`, `static/i18n/*.json` | Add inline Class 1 / Class 0 / `0.50` threshold / research-boundary breakdown in `#brfss-explorer-result`; add explicit opt-in `"Share concise summary"` action passing only minimal validated fields (`age_band`, `diabetes_status`, `activity_status`) into `brfss_context` (no raw 6-field profile, no persistence, cleared on New Conversation); add BRFSS follow-up prompt chips in CareAI. |
| **Step 4 (Health Topics)** | `services/careai_service.py`, `static/i18n/*.json` | Expand `TOPIC_MATCHERS` & structured curated educational responses across all 6 symptom categories; add deterministic `PROMPT_ASSESSMENT_PATTERNS` for sudden one-sided leg swelling and difficulty swallowing; flag all new clinical copy as draft pending qualified medical review. |
| **Step 5 (Pharmacy Map)** | `services/careai_service.py`, `templates/care_ai.html`, `static/js/care_ai.js`, `static/css/style.css`, `static/i18n/*.json` | Implement **Option A** (OSM-based approach: optional Overpass/Nominatim server-side or explicit-attribution map links/embedded Leaflet/OSM view if permitted by CSP/policy, strict rate limits, manual fallback, never claiming live stock). |
| **Step 6 (i18n, A11y & Privacy)** | `static/i18n/*.json`, `templates/*.html`, `static/css/style.css`, `static/sw.js` | Verify 4-locale key parity, `aria-label`s, keyboard focus order, `prefers-reduced-motion`, zero health-data persistence, and `hb-pwa-v2` cache isolation. |
| **Step 7 (Verification)** | `tests/*.py`, `notebooks/10G_*_report.md` | Expand unit, Node, `.venv`, `.venv_tf`, and live Chrome verification across desktop/tablet/mobile and publish release-readiness audit. |

---

## 6. API and Data-Flow Plan

- **`POST /api/careai/chat`:**
  - Preserve CSRF, rate limiting (`20` req/`60s`), `MAX_MESSAGE_LEN = 1000`, `GEMINI_TIMEOUT_MS = 12_000`, and `Cache-Control: no-store, private`.
  - Extend `validate_careai_chat_payload()` with optional `mode` (`"chat"`, `"checklist_translate"`, `"doctor_reply_translate"`) and optional `brfss_summary` (strictly allowlisted `{age_band, diabetes_status, activity_status}` only when explicitly opted in by the user; reject unexpected fields with `400`).
- **`POST /api/careai/pharmacy-discovery`:**
  - Preserve `mode: "manual" | "location"` with `location_consent === True`, rounded coordinates (`4` decimals), `stock_verified: false`, `ordering_supported: false`, and `persisted: false`.
  - Never transmit user coordinates to Gemini.

---

## 7. Privacy and Medical Safety Considerations

- **Zero Persistence:** CareAI messages, doctor replies, BRFSS scores, and concise input summaries remain strictly in-memory (`activeThread` / `brfssExplainContext`) and are cleared on `New Conversation` or page reload. Neither `localStorage` nor `sessionStorage` stores health inputs or scores.
- **Deterministic Safety First:** `EMERGENCY_PATTERNS` (including swelling + chest pain / breathing difficulty) and `PROMPT_ASSESSMENT_PATTERNS` (including sudden one-sided leg swelling with pain/redness/warmth, and difficulty swallowing) execute **before** Gemini and **never** rely solely on the LLM.
- **BRFSS Safeguards:** `_CRCREC3` (`CRC_SCREENING_UPTODATE`) semantics are enforced in system instructions and post-filters; CareAI never claims feature causality, real-world cancer probability, diagnosis, or confirmed screening completion.
- **Translation Integrity:** Doctor reply translation must preserve the clinician's stated meaning without adding diagnoses, dosages, or unstated advice, and must be clearly labeled as a translation rather than medical interpretation.

---

## 8. Google Maps vs. Free-Map Cost Comparison

| Dimension | Option A — OpenStreetMap / Free-Low-Cost (Recommended Initial) | Option B — Google Maps Platform (Optional Future) |
| :--- | :--- | :--- |
| **Required APIs** | OpenStreetMap search URLs / Overpass / Nominatim (subject to strict usage policy & `User-Agent` / rate limits). | Maps JavaScript API + Places API (Nearby Search / Place Details) + Geocoding API. |
| **Billing & Cost** | **\$0** (no billing account required; must respect public OSM tile/Overpass/Nominatim rate limits and attribution). | **Billing account required.** Google Maps Platform provides a monthly recurring credit/free tier subject to current Google pricing; overages incur per-request charges. |
| **API Key & Security** | No paid API key required. | Requires HTTP referrer restriction (JS key) + IP/API restriction (server key), quota caps, and budget alerts. |
| **Data & Privacy** | Coordinates rounded (`4` decimals) only on explicit click; manual area/PIN fallback always available. | Sends search query/coordinates to Google Maps Platform; requires privacy notice update and explicit consent. |
| **Recommendation** | **Recommended for Phase 10G initial implementation** (zero billing risk, honors strict cost rule). | Defer unless a billing-enabled project and quota budget are explicitly approved. |

---

## 9. Dependencies and Configuration Requirements

- **Python Environments:** Keep `.venv` (`Flask`, `google-genai==3.6.1`, `scikit-learn`, `pandas`, `numpy`) and `.venv_tf` (`TensorFlow 2.21.0`, `Keras 3.15.1`) strictly isolated.
- **New Dependencies:** None required for Steps 2–4 or Option A Step 5 (browser `navigator.clipboard` and `window.speechSynthesis` are native Web APIs; server-side OSM/HTTP requests use Python stdlib `urllib` or existing dependencies).
- **Configuration:** Add a sanitized `.env.example` (variable names only, no secrets) during implementation if desired; continue loading `.env` only in `DevelopmentConfig` and `launch_dev.py`.

---

## 10. Testing and Regression Matrix

| Test Category | Planned Verification |
| :--- | :--- |
| **Doctor Comms** | Checklist translation (`en`/`ta`/`te`/`hi`), original/translated preservation, Copy button, Read-Aloud (`speechSynthesis` + fallback), Doctor Reply translation without medical extrapolation or storage. |
| **BRFSS Explanation** | Inline score/Class 1/Class 0/`0.50` breakdown, `ⓘ` hand-off, minimal `{score, threshold, pattern}` + opt-in summary validation, rejection of raw 6-field profile, New Conversation clearing, `503` deterministic fallback. |
| **Health Topics & Safety** | All 6 symptom categories, sudden one-sided leg swelling prompt assessment, swelling + chest pain/breathing emergency escalation, negated symptoms, prompt-injection & boundary refusals, post-response filter. |
| **Pharmacy Discovery** | Manual area/PIN search, geolocation consent granted/denied, OSM attribution/rate-limit handling, online pharmacy links, `stock_verified: false`. |
| **Error States & PWA** | Genuine offline (`err_offline`), online connection failure (`err_connection`), timeout (`err_timeout`), `503` (`err_provider_unavailable`), `429` (`err_rate_limited`), `hb-pwa-v2`, `NetworkOnly` `/care-ai` & `/api/`, `Cache-Control: no-store, private`. |
| **i18n, A11y & Regression** | 4-locale key parity (`0` missing/extra/empty), keyboard & screen-reader labels, desktop/tablet/mobile responsiveness, auth & guest access, NHIS & BRFSS regression, `.venv` + `.venv_tf` suites. |

---

## 11. Recommended Implementation Order

1. **Step 2:** Doctor communication and translation improvements (Copy, Read-Aloud, Doctor Reply translation).
2. **Step 3:** BRFSS score explanation enhancement and opt-in concise input summary.
3. **Step 4:** Expanded common health problems and deterministic safety patterns.
4. **Step 5:** Pharmacy discovery and map integration (**Option A** OSM-based approach).
5. **Step 6:** Multilingual, safety, privacy, and accessibility integration & parity verification.
6. **Step 7:** Full regression (`.venv` & `.venv_tf`), live browser verification, and release-readiness audit.

---

## 12. Risks, Limitations, and External Dependencies

1. **Upstream Gemini Intermittent Capacity:** `gemini-3.8-flash` has exhibited intermittent HTTP `200` and `503` (`temporary_service_error`) responses; deterministic fallbacks must remain first-class.
2. **Clinical & Linguistic Review:** All expanded health-awareness topics and `ta`/`te`/`hi` translations are drafts requiring qualified medical and native-speaker human review before public release.
3. **Public Map Provider Limits (Option A):** Public OSM/Nominatim/Overpass endpoints enforce strict rate limits and usage policies; production scale would require self-hosting or a licensed provider.
4. **Browser Speech Synthesis Variance:** `window.speechSynthesis` voice availability for Tamil (`ta-IN`), Telugu (`te-IN`), and Hindi (`hi-IN`) varies by OS/browser, requiring graceful fallback messaging.

---

## 13. Non-Modification Statement

This audit was conducted strictly in **READ-ONLY** mode. Zero existing project files, templates, scripts, styles, locales, tests, model artifacts, or environment configurations were modified. Only this audit report (`notebooks/10G_step1_architecture_and_implementation_audit_report.md`) was created.

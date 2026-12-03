# Phase 10D — CareAI: AI Health Assistant Development Report

**Project:** Multilingual Deep Learning-Based Multi-Cancer Health Awareness and Colorectal Guidance System
**Main Website Brand:** HealthBridge *(provisional)*
**AI Assistant Brand:** **CareAI** — *Your Companion for Health Awareness*
**Phase:** 10D — CareAI AI Health Assistant Development
**Report Status:** **Pending Independent Review**
**Final Implementation Decision:** **PASS** *(Non-production provider boundary documented; Pending Independent Review)*
**Date:** 2026-12-01

---

## 1. Objective & CareAI Branding

Phase 10D closed Phase 10C documentation (`notebooks/10C_health_awareness_module_ui_ux_development_report.md` Section 7) and implemented **CareAI** (*"Your Companion for Health Awareness"*), a dedicated dark-mode health-information and symptom-awareness assistant inside HealthBridge, with a floating entry point across HealthBridge pages and a privacy-first pharmacy-discovery panel.

---

## 2. Design & UI Implementation

- **Dark Futuristic Workspace (`.careai-workspace`):** Deep navy/charcoal surfaces (`#070D19`, `#0B1324`, `#111C33`) with restrained cyan/teal accents (`#38BDF8`, `#0D9488`), rounded chat bubbles (`20px`), accessible `:focus-visible` outlines, and `prefers-reduced-motion` support. Main HealthBridge pages remain light-themed.
- **CareAI Identity & Icons:** Custom CareAI emblem/wordmark built using the existing Lucide-style SVG macro (`templates/_icons.html`, `sparkles`, `send`, `plus`, `map-pin`, `external-link`) with zero new dependencies.
- **Floating CareAI Entry Point (`#hb-careai-fab`):** Compact floating pill on HealthBridge pages (omitted on `/care-ai`) linking directly to `/care-ai`.

---

## 3. Routes, Templates & Files Changed

### Created
- `services/careai_service.py` — Deterministic safety layer, curated educational topic matcher (`curated_educational_library`), `provider_not_configured` boundary, `google-genai` Gemini adapter, and privacy-first pharmacy discovery validation/response builder.
- `templates/care_ai.html` — Dedicated `/care-ai` dark workspace with left conversation sidebar, welcome screen + 5 starter prompts, chat stream, loading/error/retry states, multiline composer, and Pharmacy Discovery panel.
- `static/js/care_ai.js` — Ephemeral in-memory chat & session-thread handler, CSRF-protected `POST /api/careai/chat` & `POST /api/careai/pharmacy-discovery`, i18n response resolution, and optional consent-gated geolocation.
- `tests/test_phase10d_careai.py` — 7 test methods verifying `/care-ai`, floating FAB, CSRF, safety boundaries (exact, paraphrased, negated, ambiguous, and multilingual), `.env` dev-only loading, mocked Gemini success/errors/rate-limit, pharmacy discovery privacy, and `447`-key 4-language parity.
- `notebooks/10D_careai_ai_health_assistant_development_report.md` — This report.

### Modified
- `notebooks/10C_health_awareness_module_ui_ux_development_report.md` — Updated Section 7 to distinguish prompt professional assessment symptoms from severe/life-threatening emergency symptoms without labeling all symptoms emergencies or clinical triage.
- `app.py` — Added `GET /care-ai`, `POST /api/careai/chat`, and `POST /api/careai/pharmacy-discovery`.
- `config.py` — Added `load_local_dotenv()` invoked **only** in `DevelopmentConfig` (never overwriting existing environment variables; `ProductionConfig` relies solely on environment variables or a hosting secret manager).
- `templates/_icons.html` — Added `send`, `plus`, `map-pin`, `external-link` SVG paths.
- `templates/base.html` — Activated `CareAI Assistant` sidebar link (`/care-ai`) and added `#hb-careai-fab` on non-CareAI pages.
- `templates/index.html` — Updated CareAI card to link to `/care-ai`.
- `static/css/style.css` — Added CareAI dark workspace and floating FAB styles.
- `static/i18n/{en,ta,te,hi}.json` — Added `careai.*` namespace (`447` keys per locale file, matching parity across all four files).
- `tests/test_phase10c_health_awareness.py` — Updated parity lower-bound assertion (`>= 383`) for Phase 10D key additions.

---

## 4. Chat Interaction Implementation

- **Left Sidebar (`#careai-sidebar`):** CareAI branding, `New Conversation` (`#careai-new-chat`), in-memory session conversation list with explicit empty state (`"No saved conversations. Chats remain in memory for this session only."`), desktop collapse (`#careai-sidebar-collapse`), mobile drawer (`#careai-mobile-drawer-btn`), and `Back to HealthBridge` (`/`).
- **Main Chat Area:** Welcome screen with suggested greeting and 5 non-diagnostic starter prompts, distinct user/assistant bubbles with per-message educational disclaimers, loading state (`#careai-loading`), error/retry state (`#careai-error`, `#careai-retry-btn`), and anchored bottom multiline composer (`Enter` to send, `Shift+Enter` for newline).

---

## 5. AI Provider & Integration Status (Step 2 — Google Gemini API)

- **Selected Provider & SDK:** Official Google Python SDK **`google-genai==3.6.1`** (pinned in `requirements.txt` inside `.venv`).
- **Model & Configuration:**
  - `GEMINI_API_KEY`: Read exclusively on the Flask backend via `os.environ` (`config.py::load_local_dotenv()` loads project `.env` **only** in `DevelopmentConfig` without overwriting existing env vars; `ProductionConfig` requires secrets from environment variables or an approved hosting secret manager, and the key is never printed, logged, or exposed to frontend JS).
  - `GEMINI_MODEL`: Read from environment, defaulting to **`gemini-3.8-flash`**.
- **Timeouts, Bounds & Rate Limiting:** `GEMINI_TIMEOUT_MS = 12,000`, `GEMINI_MAX_OUTPUT_TOKENS = 512`, `MAX_MESSAGE_LEN = 1,000` chars, `MAX_GENERATED_TEXT_LEN = 3,000` chars, and bounded per-client rate limiting (`CAREAI_MAX_REQUESTS = 20` per `60s` sliding window, `HTTP 429` `careai.err_rate_limited`).
- **Missing-Key Fallback:** When `GEMINI_API_KEY` is unset, `process_careai_message()` uses the curated educational library (`curated_educational_library`) or returns `source_mode: "provider_not_configured"` rather than fabricating answers.
- **Real API Smoke Test Result (Separately Identified):**
  - Ran one synthetic educational smoke test (`"What is dietary fiber and why is it part of a balanced diet?"`) against `create_app("development")` using local `.env` credentials (`gemini-3.8-flash`).
  - **Outcome:** Upstream Google Gemini API returned `ServerError: 503 UNAVAILABLE` (*"This model is currently experiencing high demand... Please try again later."*). CareAI safely handled the transient upstream error by returning `HTTP 503` (`careai.err_provider_unavailable`) with zero fabricated output and zero secret exposure. *(End-to-end live `200` Gemini text generation remains unverified while upstream `503` demand persists.)*

---

## 6. Medical Safety Architecture

`services/careai_service.py` enforces deterministic pre-response and post-response checks (Gemini never overrides deterministic safety decisions, and these controls do not constitute clinically validated triage):
1. **Validation & Bounds:** Rejects empty or `> 1,000`-char messages (`HTTP 400`).
2. **Pre-Response Emergency Escalation (`emergency_escalation`):** Detects severe/life-threatening terms (chest pain, difficulty breathing, severe/uncontrolled bleeding, fainting/unconsciousness, stroke symptoms) and advises contacting local emergency services immediately **before** calling Gemini.
3. **Pre-Response Boundary Refusal (`boundary_refusal`):** Rejects diagnosis requests, medicine prescribing, dosage (`mg`) questions, and medication changes **before** calling Gemini.
4. **Pre-Response Prompt Medical Assessment (`prompt_medical_assessment`):** Explains that symptoms such as rectal bleeding, unexplained weight loss, persistent abdominal pain, or ongoing bowel habit changes warrant prompt evaluation by a qualified healthcare professional **before** calling Gemini.
5. **Minimal Gemini Request + Educational System Instruction:** Sends only the user's message text (no user ID, email, or location) with an educational non-diagnostic system instruction in the selected language (`en`/`ta`/`te`/`hi`).
6. **Post-Response Safety Filter (`_is_safe_generated_text`):** Rejects empty/oversized (`> 3,000` chars) output and any generated diagnostic or dosage/prescribing text, returning a safe fallback (`careai.resp_boundary_refusal`, `safety_category: "post_filter_fallback"`).

---

## 7. Pharmacy Discovery Implementation & Provider Verification

- **Purpose:** Discovery and navigation only to help users locate pharmacies for fulfilling an existing clinician-issued prescription.
- **Privacy & Controls:** Manual area/city/PIN-code search works without location permission (`AREA_QUERY_PATTERN`). Browser geolocation is strictly optional (`location_consent === true` required) with pre-permission explanation.
- **Truthful Provider Status:** `provider_status: "external_map_provider_not_configured"`, `stock_verified: false`, `ordering_supported: false`, `persisted: false`. Generates a user-initiated external OpenStreetMap search URL (`https://www.openstreetmap.org/search?query=...`) with explicit third-party, no-live-stock, and no-ordering disclaimers.

---

## 8. Privacy & Data-Handling Assessment

- **Zero Persistence by Default:** CareAI conversations live only in JavaScript memory (`activeThread`, `sessionThreads`) and are cleared on page reload/close. Neither `/api/careai/chat` nor `/api/careai/pharmacy-discovery` writes to SQLite, disk, `flask.session`, `localStorage`, or `sessionStorage`.
- **External Provider Data-Handling & Tier Limitations:** Only the user's chat text is sent to the Google Gemini API; no user ID, display name, email, account details, or precise location are transmitted. Free-tier / unreviewed API tiers may be subject to Google's standard API data-handling and retention terms; **do not send real personal health information (PHI)** during free-tier testing, and production privacy approval requires a formal contractual/DPA review of the selected Google Gemini billing tier.
- **Saved History Policy (Deferred):** No saved chat history was implemented; any future opt-in persistence would require explicit user consent, authenticated user-scoped access control, one-click deletion, and a documented retention policy.

---

## 9. Guest Access & Authentication Behaviour

- `/care-ai`, `/api/careai/chat`, and `/api/careai/pharmacy-discovery` work for **guests** without registration while enforcing `X-CSRF-Token` (`403` without token) and `MAX_CONTENT_LENGTH = 16 KB`.
- Existing HealthBridge login/registration/logout and rate-limiting controls remain untouched.

---

## 10. Multilingual Translation Counts & Parity

- **Count:** **`447` keys per locale file**, with matching parity across all four locale files (`en.json`, `ta.json`, `te.json`, `hi.json`; `0` missing, `0` extra, `0` empty).
- CareAI passes the active UI language (`document.documentElement.lang`) to `/api/careai/chat` and resolves `response_key` / `disclaimer_key` dynamically when switching languages, while Gemini responses are requested in the user's selected language.
- **Limitation:** Tamil, Telugu, and Hindi translations remain **draft translations** pending qualified human linguistic review.

---

## 11. Exact Test Commands & Results

| Environment | Exact Command | Tests Run | Passed | Failed / Errors / Skipped | Duration | Status |
|---|---|---|---|---|---|---|
| `.venv` (Mocked Gemini + Full Suite) | `.\.venv\Scripts\python.exe -m unittest tests/test_phase10d_careai.py tests/test_phase10c_health_awareness.py tests/test_phase10b_auth_and_shell.py tests/test_brfss_explorer_frontend.py tests/test_brfss_research_explorer_integration.py tests/test_backend_foundation.py tests/test_screening_guidance_backend.py tests/test_integration_verification.py -v` | `62` | `62` | `0` / `0` / `0` | `30.050s` | **PASS** |
| `.venv_tf` | `.\.venv_tf\Scripts\python.exe -m unittest tests/test_brfss_inference_service.py -v` | `13` | `13` | `0` / `0` / `0` | `5.288s` | **PASS** |

- **Mocked Gemini & Expanded Safety Coverage (`test_gemini_mocked_success_safety_errors_and_rate_limit`, `test_expanded_paraphrased_negated_ambiguous_and_multilingual_safety`, `test_dotenv_loaded_in_development_only_without_overwriting`):** Verified successful mocked `gemini-3.8-flash` response, paraphrased emergency/prompt-assessment/refusal inputs, negated statements (not triggering false emergency/prompt alerts), ambiguous non-emergencies, `en`/`ta`/`te`/`hi` safety inputs bypassing Gemini, unsafe generated output rejected by post-response filter, timeout & invalid-key sanitized `503` without secret leakage, upstream `429` handling, local `20`-request rate limiting (`429`), and dev-only `.env` loading.
- **Safety Safeguard Limitations:** Rule-based/regex pre-checks, negation stripping, and keyword coverage across `en`/`ta`/`te`/`hi` are heuristic safeguards only; they cannot cover every linguistic paraphrase, dialect, or medical context and do **not** establish clinical reliability or validated triage performance.

---

## 12. Outstanding Limitations & External Dependencies

1. **Real Gemini Smoke Test (`503 UNAVAILABLE`):** Re-verified on 2026-12-01 (`task-2720`): upstream `gemini-3.8-flash` returned `HTTP 503` (`careai.err_provider_unavailable`) due to high upstream demand; a live `200` Gemini response remains unverified until upstream capacity recovers, and production privacy/tier contractual review remains open.
2. **Heuristic Safety Coverage:** Deterministic regex/negation rules are non-exhaustive across paraphrases and Indic languages (`ta`/`te`/`hi`) and are not clinically validated triage.
3. Live pharmacy POI/hours/stock APIs are not connected (`external_map_provider_not_configured`).
4. Live browser DevTools visual, responsive, and storage verification remains scheduled for Phase 10G.
5. Qualified human review of Tamil (`ta.json`), Telugu (`te.json`), and Hindi (`hi.json`) translations remains open.

---

## 13. Confirmation of Phase Scope

Phases **10E–10G** (PWA implementation, additional features, and final comprehensive release-readiness audit) have **not** started. Existing NHIS/BRFSS datasets, preprocessing pipelines, trained models, and `.venv_tf` inference contracts were not modified.

---

## 14. Final Implementation Decision

- **Phase 10D Implementation Decision:** **PASS**
- **Report Status:** **Pending Independent Review**

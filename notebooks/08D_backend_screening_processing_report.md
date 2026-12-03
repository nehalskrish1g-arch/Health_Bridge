# Phase 8D — Step 2: Backend Screening-Guidance Processing Foundation Report

**Project Title:** Multilingual Deep Learning-Based Multi-Cancer Health Awareness and Colorectal Guidance System
**Phase:** Phase 8D — Step 2: Backend Screening-Guidance Processing Foundation
**Document:** `notebooks/08D_backend_screening_processing_report.md`
**Status:** Approved — Phase 8D Step 2 Backend Screening-Guidance Processing Foundation
**Date:** November 2026

---

## 1. Objective & Scope

Phase 8D Step 2 implements the secure, stateless, in-memory backend processing foundation for the existing colorectal screening-awareness questionnaire (`templates/screening_guidance.html`), integrating server-side schema validation, session-nonce-bound CSRF protection, sanitized error handling, and multilingual response/error keys.

Clinical guideline decision rules, screening intervals, NHIS/BRFSS ML model integration, and database storage are strictly excluded from this step.

---

## 2. Existing Questionnaire Fields Inspected

Inspected directly from `templates/screening_guidance.html`:
- `age_range` (`<select>`, options: `"under_45"`, `"45_75"`, `"over_75"`, `"prefer_not"`)
- `prior_screening` (`<input type="radio">`, options: `"yes"`, `"no"`, `"unsure"`)
- `test_type` (`<select>`, options: `""`, `"stool_fit_gfobt"`, `"stool_dna"`, `"colonoscopy"`, `"sigmoidoscopy"`, `"ct_colonography"`, `"unsure"`)
- `last_test_year` (`<input type="number">`, optional year `1980`–`2026`)
- `risk_context` (`<input type="checkbox">`, 0 or more of: `"prior_crc"`, `"prior_polyps"`, `"ibd"`, `"family_history"`, `"symptoms"`)

---

## 3. Backend Architecture & Request Flow

1. Visitor loads `GET /screening-guidance`, which renders `base.html` with `<meta name="csrf-token" content="{{ csrf_token() }}" />` (bound to `session["_csrf_nonce"]`).
2. When the user clicks `#prototype-preview-btn`, `static/js/main.js` reads the 5 form controls transiently in memory and sends `POST /api/screening-guidance` with `Content-Type: application/json` and `X-CSRF-Token`.
3. `app.before_request` (`enforce_csrf_on_state_change`) validates the CSRF token's signature, expiration, and constant-time session-nonce match, returning HTTP `403` JSON on failure.
4. `api_screening_guidance()` verifies `request.is_json` (HTTP `415` otherwise), parses JSON safely (HTTP `400` on malformed JSON), calls `validate_screening_payload()` (HTTP `400` on schema/type/range/unexpected-field errors), and calls `process_screening_guidance()` in memory (HTTP `200` JSON).
5. `static/js/main.js` maps the returned `guidance_key` or `error_key` through the active language dictionary (`en`, `ta`, `te`, `hi`) and displays it in `#prototype-submit-notice`.

---

## 4. New Files Created & Existing Files Modified

### Files Created (3 files)
1. `services/screening_guidance_service.py` — Strict input validator (`validate_screening_payload`) and deferred-rule processing foundation (`process_screening_guidance`).
2. `tests/test_screening_guidance_backend.py` — Automated `unittest` suite (12 tests).
3. `notebooks/08D_backend_screening_processing_report.md` — This report.

### Files Modified (7 files)
1. `app.py` — Added `POST /api/screening-guidance` and JSON `403` handling for `/api/*` paths.
2. `templates/base.html` — Added conditional `<meta name="csrf-token" content="{{ csrf_token() }}" />` in `<head>`.
3. `static/js/main.js` — Updated `#prototype-preview-btn` click handler to submit transient JSON to `/api/screening-guidance` with `X-CSRF-Token` and display localized `guidance_key`/`error_key` messages.
4. `static/i18n/en.json` — Added 7 `guidance.*` backend response/error keys.
5. `static/i18n/ta.json` — Added matching 7 `guidance.*` keys in Tamil.
6. `static/i18n/te.json` — Added matching 7 `guidance.*` keys in Telugu.
7. `static/i18n/hi.json` — Added matching 7 `guidance.*` keys in Hindi.

---

## 5. Endpoint & Accepted HTTP Methods

- **Endpoint:** `/api/screening-guidance`
- **Accepted Method:** `POST` only (`GET`, `PUT`, `PATCH`, `DELETE` return HTTP `405` or `403` if missing CSRF).
- **Status Codes:**
  - `200 OK`: Valid payload processed in memory (`{"status": "ok", "pathway": ..., "guidance_key": ..., "rules_implemented": false}`).
  - `400 Bad Request`: Malformed JSON, non-dict JSON, missing required fields, invalid types/values, out-of-range year, or unexpected fields.
  - `403 Forbidden`: Missing, invalid, expired, or mismatched-session CSRF token.
  - `405 Method Not Allowed`: Unsupported HTTP method (e.g., `GET` or `PUT` with valid CSRF).
  - `415 Unsupported Media Type`: Non-JSON `Content-Type`.

---

## 6. Input Validation Rules (`services/screening_guidance_service.py`)

- **Allowed Fields Only:** `{"age_range", "prior_screening", "test_type", "last_test_year", "risk_context"}`; any extra key is rejected as `unexpected_field`.
- **Required Fields:** `age_range` in `{"under_45", "45_75", "over_75", "prefer_not"}` and `prior_screening` in `{"yes", "no", "unsure"}`.
- **Optional `test_type`:** `""` or one of `{"stool_fit_gfobt", "stool_dna", "colonoscopy", "sigmoidoscopy", "ct_colonography", "unsure"}`.
- **Optional `last_test_year`:** Empty/null or integer/digit-string (explicitly rejecting `bool`) in `[1980, 2026]`.
- **Optional `risk_context`:** List of strings, each in `{"prior_crc", "prior_polyps", "ibd", "family_history", "symptoms"}`, deduplicated.
- **Sanitized Errors:** Validation errors return only `field` and `code`, never echoing submitted user values.

---

## 7. CSRF Integration

Reuses `services/csrf_service.py` (`URLSafeTimedSerializer` bound to `session["_csrf_nonce"]` with `CSRF_TOKEN_MAX_AGE = 3600` and `secrets.compare_digest`). `templates/base.html` emits the token in `<meta name="csrf-token">`, `static/js/main.js` sends it in `X-CSRF-Token`, and `app.before_request` enforces validation on all `POST` requests.

---

## 8. Privacy & Logging Safeguards

- Questionnaire inputs are processed strictly in memory and discarded after the HTTP response.
- No database, file write, `session` health storage, or browser `localStorage`/`sessionStorage`/`cookie` storage of questionnaire answers is used.
- `app.after_request` logs only `method`, `path`, and `status`—verified by `test_no_health_answers_in_logs_or_session` that submitted values and CSRF tokens do not appear in logs or `session`.

---

## 9. Multilingual Integration

Added 7 `guidance.*` keys (`backend_clinician_directed`, `backend_deferred_notice`, `err_validation`, `err_malformed_json`, `err_unsupported_media`, `err_csrf`, `err_request_failed`) identically across `en.json`, `ta.json`, `te.json`, and `hi.json`. Verified 100% key parity across all 4 files (234 leaf keys each).

---

## 10. Automated Tests & Exact Results

Command executed:
`.\.venv\Scripts\python.exe -m unittest tests/test_backend_foundation.py tests/test_screening_guidance_backend.py -v`

Result: **Ran 21 tests in 2.722s — OK** (`Command exited with code 0`; 21 passed, 0 failed, 0 skipped).
- All 8 existing tests in `tests/test_backend_foundation.py` passed.
- All 13 tests in `tests/test_screening_guidance_backend.py` passed, covering valid general/clinician payloads, missing required fields, invalid types/values without echoing, out-of-range year/risk items, unexpected fields, malformed/non-dict JSON, HTTP 413 oversized payload handling, HTTP 415, missing/invalid/expired CSRF (HTTP 403), unsupported methods (HTTP 405), absence of health answers in logs and `session`, and 4-language JSON parity.

---

## 11. Clinical Rules Intentionally Deferred to Phase 8G

- Authoritative test-specific screening intervals (e.g., FIT/gFOBT, sDNA-FIT, colonoscopy, flexible sigmoidoscopy, CT colonography).
- Age-boundary clinical recommendations (`under_45`, `45_75`, `over_75`).
- Individualized screening-adherence determination.
- Any `risk_context` item (`prior_crc`, `prior_polyps`, `ibd`, `family_history`, `symptoms`) routes strictly to `clinician_directed_context` (`rules_implemented: false`).

---

## 12. Known Limitations

- Live browser click-and-submit testing against a running Flask server was not executed in this headless `unittest` pass.
- Newly added Tamil, Telugu, and Hindi strings in `static/i18n/{ta,te,hi}.json` require fluent human review prior to final release.

---

## 13. Asset Integrity Confirmation

- All datasets, train/validation/test splits, held-out test files, `.joblib` model artifacts, `brfss_preprocessor.joblib`, preprocessing/training scripts, Phase 7E metrics, and prior Phase 1–8D Step 1 reports remain completely untouched.
- Phases 8E, 8F, 8G, and 8H have not been started.

---

## 14. Final Implementation Status

**Approved — Phase 8D Step 2 Backend Screening-Guidance Processing Foundation**

---

## 15. Final Independent Source Verification

- **Exact Source Files Inspected:** `app.py`, `config.py`, `services/csrf_service.py`, `services/screening_guidance_service.py`, `templates/base.html`, `templates/screening_guidance.html`, `static/js/main.js`, `static/i18n/{en,ta,te,hi}.json`, `tests/test_backend_foundation.py`, `tests/test_screening_guidance_backend.py`, and `notebooks/08D_backend_screening_processing_report.md`.
- **Exact Files Modified During Verification:**
  1. `config.py` — Added `MAX_CONTENT_LENGTH = 16 * 1024` (16 KB) to `BaseConfig` to cap transient JSON request payloads.
  2. `app.py` — Added `@app.errorhandler(413)` returning sanitized JSON (`guidance.err_request_failed`) for `/api/*` paths and HTML (`error.html`) otherwise.
  3. `static/js/main.js` — Added `previewBtn.disabled` in-flight guard and restoration after both `.then` and `.catch` so rapid clicks submit only once and restore the button on success or failure.
  4. `tests/test_screening_guidance_backend.py` — Added `test_oversized_payload_returns_413`.
  5. `notebooks/08D_backend_screening_processing_report.md` — Added this verification section and updated status.
- **CSRF Findings:** Verified end-to-end token flow from `templates/base.html` (`<meta name="csrf-token">`) $\rightarrow$ `static/js/main.js` (`X-CSRF-Token` header) $\rightarrow$ `app.py` (`enforce_csrf_on_state_change` for `POST`/`PUT`/`PATCH`/`DELETE`) $\rightarrow$ `services/csrf_service.py` (`URLSafeTimedSerializer`, `session["_csrf_nonce"]`, `CSRF_TOKEN_MAX_AGE = 3600`, `secrets.compare_digest`). Confirmed `GET`, `HEAD`, and `OPTIONS` remain unaffected and unsupported state-changing methods cannot bypass CSRF.
- **Validation Findings:** Verified `validate_screening_payload()` accepts only the 5 documented fields, checks `isinstance(raw_year, bool)` before `int`, rejects invalid types/values/unexpected keys/out-of-range years, and never echoes submitted values. `MAX_TEST_YEAR = 2026` is explicitly documented as a project-time upper bound matching `templates/screening_guidance.html` (`max="2026"`).
- **Privacy Findings:** Verified questionnaire answers are never stored in Flask `session`, files, databases, `localStorage`, `sessionStorage`, URLs/query strings, application logs, or error responses; enforced a 16 KB `MAX_CONTENT_LENGTH` request-size cap.
- **Translation Findings:** Verified all 7 backend/error keys and all response keys exist identically across `en.json`, `ta.json`, `te.json`, and `hi.json` (234 leaf keys each).
- **Test Results:** `.\.venv\Scripts\python.exe -m unittest tests/test_backend_foundation.py tests/test_screening_guidance_backend.py -v` — **21 passed, 0 failed, 0 skipped** (`2.722s`).
- **Browser Verification Status:** **Not executed in a live browser** (Chrome DevTools remote debugging is inactive in this environment); interactive click-and-submit behavior in a live browser remains unverified and is documented as a limitation.
- **Remaining Limitations & Scope:** Live browser verification of `POST /api/screening-guidance` and fluent human review of the 7 new Tamil/Telugu/Hindi strings remain pending. Phases 8E, 8F, 8G, 8H, and 9 have not started.

# Phase 9 — Step 2A: Independent Privacy and Content Accuracy Verification Report

**Project:** Multilingual Deep Learning-Based Multi-Cancer Health Awareness and Colorectal Guidance System
**Phase / Step:** Phase 9 — Step 2A: Independent Privacy and Content Accuracy Verification
**Status:** Pending Independent Review
**Verification Mode:** Read-Only Independent Audit
**Date:** 2026-12-01

---

## 1. Executive Summary & Recommendation

An independent, read-only verification was conducted against the Phase 9 Step 2 remediation (`notebooks/09B_content_accuracy_privacy_remediation_report.md`, preserved unmodified) covering backend privacy/cookie/logging behaviour, rendered HTML content on `/privacy`, `/disclaimer`, and `/screening-guidance`, and four-language JSON translation consistency.

- **Step 2A Verification Recommendation:** **PASS** (for Phase 9 Step 2 code-to-content accuracy, rendered disclaimers/guidance, and multilingual key parity).
- **Carried-Forward Pre-Deployment Gates (Unchanged):**
  1. Live browser DevTools storage inspection (`localStorage` / `sessionStorage` / cookies in a running browser session) remains `NOT VERIFIED`.
  2. Fluent human linguistic validation of Tamil (`ta.json`), Telugu (`te.json`), and Hindi (`hi.json`) translations remains open.
- **Document Status:** `Pending Independent Review` (until these findings are independently reviewed).

---

## 2. Exact Files, Functions & Code Locations Inspected

| File | Functions / Symbols / Line Ranges Inspected |
|---|---|
| `app.py` | `create_app` (`L26-L302`), `enforce_csrf_on_state_change` (`L54-L59`), `log_operational_status` (`L61-L69`), `api_screening_guidance` (`L101-L141`), `api_brfss_research_explorer` (`L146-L197`), `forbidden` (`L214-L244`), `payload_too_large` (`L258-L278`), `internal_server_error` (`L280-L300`) |
| `config.py` | `BaseConfig` (`L11-L20`), `DevelopmentConfig` (`L23-L30`), `TestingConfig` (`L33-L40`), `ProductionConfig` (`L43-L62`) |
| `services/csrf_service.py` | `SESSION_NONCE_KEY` (`L14`), `get_or_create_session_nonce` (`L22-L28`), `generate_csrf_token` (`L31-L34`), `validate_csrf_token` (`L37-L67`) |
| `services/screening_guidance_service.py` | `validate_screening_payload` (`L36-L122`), `process_screening_guidance` (`L125-L148`) |
| `services/brfss_research_explorer_service.py` | `validate_brfss_explorer_payload` (`L109-L153`), `transform_brfss_features` (`L156-L182`), `_validate_internal_response` (`L190-L216`), `_resolve_inference_config` (`L219-L238`), `call_inference_service` (`L277-L362`), `run_brfss_research_explorer` (`L365-L378`) |
| `services/brfss_inference_service.py` | `DEFAULT_HOST` / `DEFAULT_PORT` (`L29-L30`), `verify_internal_auth` (`L80-L86`), `validate_feature_payload` (`L103-L131`), `predict_research_score` (`L139-L151`), `InferenceRequestHandler.log_message` (`L169-L171`), `_send_json` (`L173-L181`), `do_POST` (`L212-L264`), `create_inference_server` (`L269-L282`) |
| `static/js/main.js` | Screening Guidance `fetch("/api/screening-guidance")` (`L95-L99`), BRFSS Explorer `fetch("/api/brfss-research-explorer")` (`L250-L254`), `STORAGE_KEY = "preferred_language"` (`L304`), `localStorage.getItem` (`L327`), `localStorage.setItem` (`L339`), `fetch("/static/i18n/" + lang + ".json")` (`L398`) |
| `static/i18n/{en,ta,te,hi}.json` | Full JSON parse, recursive leaf-key parity (`270` keys each), and inspection of all 14 updated keys |
| Rendered Flask Pages (`TestingConfig`) | `GET /privacy`, `GET /disclaimer`, `GET /screening-guidance` via `create_app("testing").test_client()` |

---

## 3. Privacy Implementation Findings (10 Independent Checks)

1. **Database or file persistence of questionnaire payloads:** **None found.** Neither `app.py::api_screening_guidance` / `services/screening_guidance_service.py` (`L36-L148`) nor `app.py::api_brfss_research_explorer` / `services/brfss_research_explorer_service.py` (`L109-L378`) / `services/brfss_inference_service.py` (`L139-L264`) writes to any database or file.
2. **Flask `session` storage of questionnaire payloads:** **None found.** `services/csrf_service.py` (`L14`, `L22-L28`, `L45`) reads and writes only `session["_csrf_nonce"]`.
3. **Browser `localStorage` or `sessionStorage` for answers or scores:** **None found in `static/js/main.js`.** Zero references to `sessionStorage` exist; neither questionnaire inputs nor research scores are written to `localStorage`. *(Live browser DevTools verification remains unperformed.)*
4. **`preferred_language` as the sole application-controlled `localStorage` key:** **Confirmed.** `static/js/main.js` accesses only `STORAGE_KEY = "preferred_language"` (`L304`, `L327`, `L339`).
5. **Application logs containing request payloads:** **None found.** `app.py::log_operational_status` (`L61-L69`) logs only `method=%s path=%s status=%s`. `services/brfss_inference_service.py::InferenceRequestHandler.log_message` (`L169-L171`) suppresses default HTTP server logs, and `_send_json` (`L181`) logs only `method=%s path=%s status=%s`. Validation errors return only `field` and `code` (`services/screening_guidance_service.py::L40-L113`, `services/brfss_research_explorer_service.py::L112-L152`).
6. **Unhandled exception tracebacks & submitted values:** **Sanitized in public responses; server-side caveat noted.** `@app.errorhandler(500)` (`app.py`, `L280-L300`) returns generic JSON/HTML error messages without tracebacks or user values, and `InferenceRequestHandler.do_POST` (`services/brfss_inference_service.py`, `L262-L264`) catches `Exception` and returns `500` `"Inference request failed."`. However, unhandled exceptions in Flask can emit server-side tracebacks to stderr/logs, and infrastructure/proxy access logs are outside application control and have not been audited.
7. **BRFSS inference forwarding target:** **Loopback by default and enforced on server bind.** `config.py::BaseConfig.BRFSS_INFERENCE_URL` (`L18-L20`) defaults to `http://127.0.0.1:5051/internal/predict`, and `services/brfss_inference_service.py::create_inference_server` (`L275-L276`) raises `ValueError` if `host != "127.0.0.1"`. *(Note: `BRFSS_INFERENCE_URL` is configurable via environment variable on the Flask side.)*
8. **Internal auth token exposure in logs or public responses:** **None found.** `X-Internal-Auth` is sent only in `services/brfss_research_explorer_service.py::call_inference_service` (`L290-L293`), never logged or surfaced in `BrfssServiceUnavailableError` or `app.py` `503` responses (`L188-L197`). `verify_internal_auth` (`services/brfss_inference_service.py`, `L80-L86`) uses `hmac.compare_digest`.
9. **Signed Flask session cookie contents & flags:** `config.py::BaseConfig` (`L14-L16`) sets `SESSION_COOKIE_HTTPONLY = True` and `SESSION_COOKIE_SAMESITE = "Lax"` (`SESSION_COOKIE_SECURE = True` in `ProductionConfig`, `False` in `DevelopmentConfig`/`TestingConfig`). The cookie stores only `_csrf_nonce` (`services/csrf_service.py`, `L22-L28`) and is **HMAC-signed** by Flask/`itsdangerous` (tamper-evident, not encrypted).
10. **Third-party requests during questionnaire submission:** **None found.** `static/js/main.js` calls only same-origin relative paths (`/api/screening-guidance`, `/api/brfss-research-explorer`, `/static/i18n/<lang>.json`), and backend code makes no external network calls.

---

## 4. Rendered Content Findings

### 4.1 Privacy Notice (`/privacy`, `200`)
- Accurately describes both `POST /api/screening-guidance` and `POST /api/brfss-research-explorer` (`privacy.s1_body`, `privacy.s2_body`).
- Distinguishes temporary in-memory processing from persistent storage (no database, no disk persistence of submitted answers).
- Does **not** claim no information is transmitted.
- Describes the session cookie accurately as *"a signed HttpOnly CSRF security nonce in a session cookie"* without implying `HttpOnly` means encrypted.
- Explicitly distinguishes application logs from hosting-provider/reverse-proxy access logs (`Section 3`), states it does not claim IP addresses are never retained, and notes live browser-side storage remains subject to final deployment verification.

### 4.2 Medical Disclaimer (`/disclaimer`, `200`)
- Correctly describes **NHIS Research** (classical tabular ML: `Balanced Logistic Regression` primary, `Balanced Random Forest` feature-importance, self-reported `CANCER_HISTORY`) and **BRFSS Research** (TensorFlow/Keras deep-learning model on `CRC_SCREENING_UPTODATE`).
- Explicitly characterizes BRFSS output as *"an uncalibrated survey-pattern research score rather than a clinical probability"* and states *"no individual cancer-risk prediction"*.
- Clearly states observational, cross-sectional survey limitations and non-diagnostic boundaries.
- Clearly describes Screening Guidance as an early preview with backend input validation, without clinical screening-guideline rules or personalized screening recommendations (`disclaimer.s2_li1`).

### 4.3 Screening Guidance (`/screening-guidance`, `200`)
- Uses plain-language preview framing (`Preview Notice — Screening Rules Not Yet Available`, `Check Entries (Preview)`, `Preview Response — No Medical Assessment Performed`).
- Clearly states no medical assessment or personalized recommendation is performed.
- Preserves the high-risk and symptomatic warning (`Important: High-Risk & Symptomatic Situations Require Clinician-Directed Guidance`, including rectal bleeding, unexplained weight loss, persistent bowel habit changes, IBD, polyps, personal/family history).
- Remains completely independent of the NHIS and BRFSS models (`Preview Feature — Independent of Research Models`).

---

## 5. Translation Consistency Findings

- **Valid JSON:** All four files (`en.json`, `ta.json`, `te.json`, `hi.json`) parsed cleanly.
- **Identical Key Structure:** All four files contain exactly `270` leaf keys (`missing = []`, `extra = []`, `empty = []` across `ta`, `te`, and `hi`).
- **14 Updated Keys:** All 14 updated keys (`privacy.s1_body`, `privacy.s2_heading`, `privacy.s2_body`, `disclaimer.s1_heading`, `disclaimer.s1_li1`, `disclaimer.s1_li2`, `disclaimer.s1_li3`, `disclaimer.s2_li1`, `guidance.kicker`, `guidance.proto_title`, `guidance.proto_body`, `guidance.preview_btn`, `guidance.submit_notice_title`, `guidance.submit_notice_body`) are present, non-empty, and localized in all four languages.
- **Identical-to-English Keys Check:** The only keys in `ta`, `te`, and `hi` identical to `en` are 13 metric/dataset/model identifier strings (`brfss.row_*`, `nhis.row_*`, `nhis.m_model_val`, `home.brfss_dataset_name`, `home.nhis_dataset_name`). No accidental English-only prose was found in the translated content.
- **Linguistic Validation Boundary:** No professional/native human translation validation is claimed; `ta`, `te`, and `hi` remain unreviewed drafts pending human linguistic review.

---

## 6. Discrepancies or Unsupported Claims

- **None identified** in the updated Privacy Notice, Medical Disclaimer, Screening Guidance page, or Step 2 report (`notebooks/09B_content_accuracy_privacy_remediation_report.md`).
- **Non-blocking architectural observation:** `config.py::BaseConfig.BRFSS_INFERENCE_URL` can be overridden by environment variable, whereas `services/brfss_inference_service.py::create_inference_server` enforces `127.0.0.1`. In default configuration, forwarding is strictly loopback.

# Phase 8E — Step 2: Flask-to-TensorFlow BRFSS Research Explorer Integration Report

**Project:** Multilingual Deep Learning-Based Multi-Cancer Health Awareness and Colorectal Guidance System
**Phase:** Phase 8E — Step 2 (Flask-to-TensorFlow Integration and Research Explorer Backend)
**Status:** **Pending Independent Review**

---

## 1. Exact Files Created and Modified

- **Created (4 files):**
  1. `services/brfss_research_explorer_service.py` — Strict 6-field raw BRFSS validation, frozen `brfss_preprocessor.joblib` transform, `(1, 13)` finite-value verification, authenticated loopback HTTP client (`1.0s` connect, `2.0s` read, `3.5s` overall deadline, bounded transient reset retry), and sanitized public response builder.
  2. `launch_dev.py` — Trusted development launcher generating one `secrets.token_urlsafe(32)` `BRFSS_INFERENCE_TOKEN` per launch, passing it to both `.venv_tf` (`services/brfss_inference_service.py`) and `.venv` (`app.py`) without printing it, checking startup health, and terminating both processes cleanly on exit.
  3. `tests/test_brfss_research_explorer_integration.py` — 12 automated test methods covering Flask validation, preprocessor integration, `X-Internal-Auth` header/non-leakage, multi-chunk `3.5s` deadline enforcement, launcher `--no-reload` lifecycle, and sanitized `503` handling.
  4. `notebooks/08E_step2_flask_tensorflow_integration_report.md` — This report.
- **Modified (3 files):**
  1. `config.py` — Added `BRFSS_INFERENCE_URL` (`BaseConfig`), `BRFSS_INFERENCE_TOKEN` (`DevelopmentConfig`, `TestingConfig`, `ProductionConfig`), and fail-fast `RuntimeError` in `ProductionConfig.__init__` when `BRFSS_INFERENCE_TOKEN` is missing or whitespace.
  2. `app.py` — Added `POST /api/brfss-research-explorer` and `brfss_explorer.err_csrf` `403` JSON handling for that route, keeping all existing routes and `/api/screening-guidance` unchanged.
  3. `tests/test_backend_foundation.py` — Extended `test_production_config_requires_flask_secret_key` to verify missing, whitespace-only, and valid `BRFSS_INFERENCE_TOKEN` in `ProductionConfig`.

---

## 2. Flask-to-Inference Architecture

- **Flask Tier (`.venv`, `127.0.0.1:5000`):** Handles CSRF protection, `16 KB` `MAX_CONTENT_LENGTH`, strict 6-field validation, frozen `brfss_preprocessor.joblib` transformation, and sanitized public JSON responses.
- **Inference Tier (`.venv_tf`, `127.0.0.1:5051`):** `services/brfss_inference_service.py` holds `model/BRFSS_DL/selected_mlp_model.keras` loaded once at startup and serves `POST /internal/predict`. TensorFlow remains strictly isolated in `.venv_tf`.

---

## 3. Raw Six-Field Validation Rules (`POST /api/brfss-research-explorer`)

All 6 fields are required as strict Python `int` values (booleans, floats, strings, nulls, `NaN`, `Infinity`, missing/extra fields, and malformed JSON are rejected with HTTP `400` and `brfss_explorer.err_validation`, without echoing submitted values):

| Field | Allowed Values / Rule | Notes |
| :--- | :--- | :--- |
| `_AGE80` | `int`, `45 <= v <= 75` | Scaled by frozen `StandardScaler` |
| `_SEX` | `int` in `{1, 2}` | `1 = Male`, `2 = Female` |
| `_BMI5CAT` | `int` in `{1, 2, 3, 4}` | `1 = Underweight` .. `4 = Obese` |
| `_SMOKER3` | `int` in `{1, 2, 3, 4}` | `1 = Everyday` .. `4 = Never` |
| `DIABETES` | `int` in `{0, 1}` | BRFSS research binary encoding (`1` = BRFSS-reported diagnosed diabetes; `0` = other included responses mapped to zero; not a complete clinical classification) |
| `EXERCISE` | `int` in `{0, 1}` | `1 = Active`, `0 = Inactive` |

---

## 4. Preprocessor Integration & Verified 13-Feature Order

- Uses frozen `datasets/BRFSS/processed/brfss_preprocessor.joblib` (`ColumnTransformer`) loaded once via `joblib.load()` with zero refitting.
- Output verified to shape `(1, 13)` and all-finite `float32` values in exact order:
  `AGE_SCALED`, `SEX_MALE`, `SEX_FEMALE`, `BMI_UNDERWEIGHT`, `BMI_NORMAL`, `BMI_OVERWEIGHT`, `BMI_OBESE`, `SMK_EVERYDAY`, `SMK_SOMEDAY`, `SMK_FORMER`, `SMK_NEVER`, `DIABETES`, `EXERCISE`.

---

## 5. Authentication & Trusted Launcher Design

- `launch_dev.py` generates one `secrets.token_urlsafe(32)` token per launch and passes the same `BRFSS_INFERENCE_TOKEN` to both `.venv_tf` and `.venv` via process environment variables without printing or logging it.
- Standalone `app.py` startup remains unbroken; if `/api/brfss-research-explorer` is called when `BRFSS_INFERENCE_TOKEN` is unset, it fails closed with sanitized HTTP `503`.
- The `.venv_tf` inference service remains bound strictly to `127.0.0.1:5051` and fails fast at startup if `BRFSS_INFERENCE_TOKEN` is missing or blank.

---

## 6. Timeout, Deadline & Retry Implementation

- `CONNECT_TIMEOUT_SECONDS = 1.0`, `READ_TIMEOUT_SECONDS = 2.0`, `OVERALL_DEADLINE_SECONDS = 3.5` (enforced via `time.monotonic()` across connection, request, and response read).
- At most `1` retry is permitted **only** on `ConnectionResetError` / `http.client.RemoteDisconnected` when `(deadline_at - time.monotonic()) > 0.05`.
- Permanent errors (`4xx`/`5xx` internal responses, `TimeoutError`, `ConnectionRefusedError`, malformed JSON, invalid score/threshold) are never retried and return sanitized HTTP `503` (`{"status": "error", "error_key": "brfss_explorer.err_service_unavailable"}`).

---

## 7. Public API Response Contract (HTTP `200`)

```json
{
  "status": "ok",
  "score_label_key": "brfss_explorer.score_label",
  "research_score": 0.6425,
  "threshold": 0.5,
  "pattern_key": "brfss_explorer.pattern_up_to_date_aligned",
  "disclaimer_key": "brfss_explorer.result_disclaimer",
  "clinical_guidance_independent": true,
  "rules_implemented": false
}
```
- `research_score >= 0.50` → `brfss_explorer.pattern_up_to_date_aligned`; `< 0.50` → `brfss_explorer.pattern_not_up_to_date_aligned`.
- Internal responses with non-finite/out-of-range scores or mismatched threshold/pattern are rejected with `503`.

---

## 8. Privacy & Security Protections

- Zero persistence of raw inputs or scores (no files, DB, URLs, `localStorage`, `sessionStorage`, or cookies).
- Operational logs record only `method`, `path`, and `status`.
- Existing CSRF protection (`403` with `brfss_explorer.err_csrf`) and `16 KB` `MAX_CONTENT_LENGTH` (`413`) apply to `/api/brfss-research-explorer`.
- `/screening-guidance` remains completely independent.

---

## 9. Automated & Regression Test Results

### A. `.venv` Suite (Step 2 Integration + Phase 8D Regression)
Command executed:
`.\.venv\Scripts\python.exe -m unittest tests/test_brfss_research_explorer_integration.py tests/test_backend_foundation.py tests/test_screening_guidance_backend.py tests/test_integration_verification.py -v`

Observed Result:
- **Ran 39 tests in 8.589s — OK** (**39 passed, 0 failed, 0 skipped**):
  - `tests/test_brfss_research_explorer_integration.py`: **13 passed, 0 failed, 0 skipped** (including `X-Internal-Auth` header/log-non-leakage, mocked slow multi-chunk deadline, real local HTTP `ThreadingHTTPServer` slow multi-chunk `read1()` deadline + sanitized `503` + zero-retry check, and `launch_dev` `--no-reload` lifecycle checks).
  - Existing Phase 8D regression suite (`test_backend_foundation.py`, `test_screening_guidance_backend.py`, `test_integration_verification.py`): **26 passed, 0 failed, 0 skipped** (including `ProductionConfig` fail-fast checks for `BRFSS_INFERENCE_TOKEN`).

### B. `.venv_tf` Suite (Phase 8E Step 1 Inference Service)
Command executed:
`.\.venv_tf\Scripts\python.exe -m unittest tests/test_brfss_inference_service.py -v`

Observed Result:
- **Ran 13 tests in 4.490s — OK** (**13 passed, 0 failed, 0 skipped**).

### C. Real Windows Launcher Process Smoke Test
Executed real OS processes via `.\.venv\Scripts\python.exe launch_dev.py`:
1. **Live End-to-End Request:** Both `.venv_tf` (`127.0.0.1:5051`) and `.venv` (`127.0.0.1:5000`) started and served `POST /api/brfss-research-explorer` with HTTP `200` (`research_score = 0.60624`, `pattern_key = brfss_explorer.pattern_up_to_date_aligned`), proving both processes received the same `BRFSS_INFERENCE_TOKEN` without printing it.
2. **Graceful Shutdown & Port Release:** Sending `CTRL_BREAK_EVENT` exited `launch_dev.py` with code `0`, terminated both child processes, and released both ports (`PORT_5000_OPEN: False`, `PORT_5051_OPEN: False`).
3. **Inference Startup Failure Cleanup:** With port `5051` pre-occupied, `launch_dev.py` exited with code `1` and left no Flask process listening on port `5000` (`PORT_5000_OPEN_AFTER_FAIL: False`).

---

## 10. Targeted Corrections Applied (Post-Review)

1. **Production Token Fail-Fast (`config.py`, `tests/test_backend_foundation.py`):** `ProductionConfig.__init__` now raises `RuntimeError` if `BRFSS_INFERENCE_TOKEN` is missing or whitespace, without exposing the token or affecting development startup.
2. **Single-Read Chunked Wall-Clock Deadline (`services/brfss_research_explorer_service.py`):** `_read_response_within_deadline()` (`RESPONSE_CHUNK_BYTES = 4096`, `MAX_INTERNAL_RESPONSE_BYTES = 16 * 1024`) now uses `resp.read1(...)` (falling back to `resp.read` only on mocks without `read1`), updating `sock.settimeout(min(read_timeout, remaining))` before every read and aborting with `BrfssServiceUnavailableError` (`503`) if `overall_deadline` expires. Verified with a real local HTTP server (`test_real_http_slow_multi_chunk_response_enforces_deadline_and_returns_503`).
3. **Werkzeug Reloader Prevention & Signal Cleanup (`launch_dev.py`):** Launches Flask via `-m flask --app app run --host 127.0.0.1 --port 5000 --no-reload` and handles `SIGBREAK` alongside `SIGINT`/`SIGTERM` on Windows.
4. **Explicit `X-Internal-Auth` & Non-Leakage Test (`tests/test_brfss_research_explorer_integration.py`):** Asserts exact `X-Internal-Auth` header and confirms the token does not appear in public responses or operational logs.

---

## 11. Preservation Confirmation & Next Step

- **Preserved Unchanged:** `model/BRFSS_DL/`, BRFSS/NHIS datasets, `brfss_preprocessor.joblib`, NHIS workflows, `/screening-guidance` logic, templates, `static/js/main.js`, i18n JSON files, and approved Phase 7F/7G/8A–8D reports.
- **Known Limitations & Next Step:** Frontend Research Explorer UI (`templates/brfss_research.html`), browser JS (`static/js/main.js`), and the 19 `brfss_explorer.*` i18n JSON keys are intentionally deferred to **Phase 8E Step 3**.

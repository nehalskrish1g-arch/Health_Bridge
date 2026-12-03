# Phase 8E — Step 1: Isolated BRFSS TensorFlow/Keras Inference Service Report

**Project:** Multilingual Deep Learning-Based Multi-Cancer Health Awareness and Colorectal Guidance System
**Phase:** Phase 8E — Step 1 (Isolated TensorFlow/Keras Inference Service Foundation)
**Status:** **Pending Review**

---

## 1. Exact Files Created or Modified

- **Created:**
  - `services/brfss_inference_service.py` — Isolated `.venv_tf` HTTP inference service (`ThreadingHTTPServer` bound strictly to `127.0.0.1:5051`), startup model loader, constant-time `X-Internal-Auth` verification, strict 13-feature validation, threshold `0.50` pattern mapping, and sanitized error handling.
  - `tests/test_brfss_inference_service.py` — Automated `unittest` suite (13 tests) run inside `.venv_tf`.
  - `notebooks/08E_step1_inference_service_report.md` — This report.
- **Modified:** None.

---

## 2. Model Loading, Input Schema & Feature Order

- **Model Path:** `model/BRFSS_DL/selected_mlp_model.keras` (`mlp_class_weighted`, `3,521` trainable parameters, `(None, 13)` input shape).
- **Model-Loading Behavior:** Loaded once during `create_inference_server()` startup via `tf.keras.models.load_model(..., compile=False)` and held in `BrfssInferenceRuntime`; never reloaded per request.
- **Internal Endpoint:** `POST /internal/predict`
- **Accepted Input Schema:** JSON object `{"features": [<13 finite numbers>]}` in exact order:
  1. `AGE_SCALED`
  2. `SEX_MALE`
  3. `SEX_FEMALE`
  4. `BMI_UNDERWEIGHT`
  5. `BMI_NORMAL`
  6. `BMI_OVERWEIGHT`
  7. `BMI_OBESE`
  8. `SMK_EVERYDAY`
  9. `SMK_SOMEDAY`
  10. `SMK_FORMER`
  11. `SMK_NEVER`
  12. `DIABETES`
  13. `EXERCISE`
- **Output Schema (HTTP `200`):** `{"status": "ok", "research_score": <float>, "threshold": 0.50, "pattern_key": "<brfss_explorer.pattern_up_to_date_aligned | brfss_explorer.pattern_not_up_to_date_aligned>"}`. Raw sigmoid score is returned without clinical/probability claims.

---

## 3. Service Host, Port & Authentication

- **Host & Port:** `127.0.0.1:5051` (explicitly rejects non-`127.0.0.1` hosts such as `0.0.0.0`).
- **Authentication:** `get_required_inference_token()` reads `BRFSS_INFERENCE_TOKEN` from the environment and fails fast with `RuntimeError` if missing or blank (never generates an independent token). Requests must supply `X-Internal-Auth`, verified with `hmac.compare_digest`.

---

## 4. Input Validation, Security & Error Handling

- Rejects missing/invalid `X-Internal-Auth` (`401`), non-JSON `Content-Type` (`415`), oversized payloads `> 16 KB` (`413`), unsupported methods (`405`), unknown paths (`404`), and malformed JSON (`400`).
- Rejects missing `"features"`, extra top-level keys (including raw BRFSS fields), wrong dimensions (`!= 13`, 2D nested lists, scalars), booleans/strings/`None`, and `NaN`/`+Inf`/`-Inf` (`400`).
- Unhandled exceptions return generic `500` JSON (`{"status": "error", "error": "Inference request failed."}`) with zero stack traces, paths, payloads, scores, or secrets; operational logs record only `method`, `path`, and `status`.

---

## 5. Automated Test Results (`.venv_tf`)

Command executed:
`.\.venv_tf\Scripts\python.exe -m unittest tests/test_brfss_inference_service.py -v`

Observed Result:
- **Ran 13 tests in 4.563s — OK** (`13` passed, `0` failed, `0` skipped):
  1. `test_successful_model_loading`
  2. `test_valid_authenticated_inference_request`
  3. `test_missing_authentication_header_returns_401`
  4. `test_incorrect_authentication_token_returns_401`
  5. `test_missing_input_returns_400`
  6. `test_extra_features_and_extra_keys_return_400`
  7. `test_wrong_input_dimensions_return_400`
  8. `test_non_numeric_values_return_400`
  9. `test_nan_and_infinity_rejected`
  10. `test_threshold_to_pattern_key_mapping`
  11. `test_sanitized_error_response_on_internal_exception`
  12. `test_model_loaded_once_across_multiple_requests`
  13. `test_fail_fast_missing_token_and_non_loopback_host`

---

## 6. Preservation Confirmation & Next Integration Dependency

- **Model & Phase 7F Artifacts Untouched:** `model/BRFSS_DL/`, BRFSS datasets, `brfss_preprocessor.joblib`, NHIS artifacts, and Phase 7F reports were not modified.
- **Flask & Frontend Untouched:** `.venv`, `app.py`, templates, `static/js/main.js`, i18n JSON files, and Phase 8A–8D work were not modified or integrated in this step.
- **Known Limitations & Next Dependency:** This standalone internal service cannot be called by end users directly. Phase 8E Step 2 must implement the Flask (`.venv`) client, 6-raw-input validation + `brfss_preprocessor.joblib` transform, `1.0s`/`2.0s`/`3.5s` timeout/deadline handling, and trusted shared-token launch orchestration.

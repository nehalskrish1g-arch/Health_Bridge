# Phase 8D — Step 1: Backend Foundation & Public Routes Report

**Project Title:** Multilingual Deep Learning-Based Multi-Cancer Health Awareness and Colorectal Guidance System
**Phase:** Phase 8D — Step 1: Backend Development (Flask Foundation & Public Page Routes)
**Document:** `notebooks/08D_backend_foundation_report.md`
**Status:** **Approved — Phase 8D Step 1 Backend Foundation & Public Routes**
**Date:** November 2026

---

## 1. Objective & Scope

Phase 8D Step 1 establishes the Flask backend foundation, environment-based configuration, session-nonce-bound CSRF security foundation, sanitized operational logging, error handling, and the six public read-only GET routes serving the approved Phase 8B/8C frontend.

In strict accordance with Phase 8D Step 1 boundaries:
- No NHIS or BRFSS model integration or individual ML inference was implemented.
- No screening-guideline rules or questionnaire POST submission handlers were implemented.
- No datasets, splits, `.joblib` models, translation files, or prior phase reports were modified.

---

## 2. Backend Architecture

The backend uses the already-installed **Flask 3.1.3**, **Jinja2 3.1.6**, **Werkzeug 3.1.9**, and **itsdangerous 2.2.0** stack in `.venv` (no new packages installed):
- **Application Factory (`app.py` -> `create_app()`):** Loads environment-selected configuration from `config.py`, attaches sanitized operational logging, registers the `csrf_token` context processor and `before_request` state-changing CSRF guard, mounts the 6 public GET routes, and registers custom error handlers (`400`, `403`, `404`, `500`).
- **Configuration (`config.py`):** Separates `DevelopmentConfig`, `TestingConfig`, and `ProductionConfig` inheriting from `BaseConfig`.
- **CSRF Security (`services/csrf_service.py`):** Implements session-nonce-bound token generation and validation using `itsdangerous.URLSafeTimedSerializer`.

---

## 3. Exact Files Created & Modified

### Files Created (6 files)
1. `config.py` — Environment-based configuration (`DevelopmentConfig`, `TestingConfig`, `ProductionConfig`) with fail-fast `FLASK_SECRET_KEY` check in production.
2. `services/__init__.py` — Service package initializer.
3. `services/csrf_service.py` — Session-nonce-bound `URLSafeTimedSerializer` CSRF helper (`get_or_create_session_nonce`, `generate_csrf_token`, `validate_csrf_token`).
4. `templates/error.html` — Sanitized error page extending `base.html` for HTTP `400`, `403`, `404`, and `500`.
5. `tests/test_backend_foundation.py` — Automated `unittest` suite (8 tests).
6. `notebooks/08D_backend_foundation_report.md` — This report.

### Files Modified (1 file)
1. `app.py` — Populated from empty placeholder with `create_app()`, the 6 public GET routes, CSRF guard, sanitized logging, and error handlers.

---

## 4. Implemented Public Routes

| Route | HTTP Methods | Template Rendered | Purpose |
| :--- | :---: | :--- | :--- |
| `/` | `GET` | `index.html` | Home landing page |
| `/nhis-research` | `GET` | `nhis_research.html` | Read-only NHIS 2024 aggregate research findings |
| `/brfss-research` | `GET` | `brfss_research.html` | Read-only BRFSS 2024 aggregate research findings |
| `/screening-guidance` | `GET` | `screening_guidance.html` | Non-submitting screening-awareness frontend prototype |
| `/privacy` | `GET` | `privacy.html` | Privacy notice |
| `/disclaimer` | `GET` | `disclaimer.html` | Medical limitation and safety disclaimer |

*(All routes are read-only `GET` endpoints. No public health-data submission or ML inference endpoint exists.)*

---

## 5. Configuration & Secret Handling

- **Environment Variable:** `FLASK_SECRET_KEY`
- **Production Behavior (`ProductionConfig`):** Reads `FLASK_SECRET_KEY` from `os.environ` and raises `RuntimeError` at startup if missing or whitespace—never falling back to a hardcoded or predictable secret. Enforces `SESSION_COOKIE_SECURE=True`, `SESSION_COOKIE_HTTPONLY=True`, and `SESSION_COOKIE_SAMESITE="Lax"`.
- **Local Development Behavior (`DevelopmentConfig`):** Uses `FLASK_SECRET_KEY` if set, or generates an ephemeral `secrets.token_hex(32)` per process strictly for local development.
- **Secret Protection:** Secrets are never rendered in templates, committed to source control, or written to logs.

---

## 6. CSRF Implementation & Test Results

- **Mechanism (`services/csrf_service.py`):**
  1. Generates a random 32-byte URL-safe nonce (`secrets.token_urlsafe(32)`) and stores it in `session["_csrf_nonce"]`.
  2. Signs `{"nonce": nonce}` with `URLSafeTimedSerializer(SECRET_KEY, salt="csrf-token-salt")`.
  3. Validates signature, expiration (`CSRF_TOKEN_MAX_AGE = 3600` seconds), and constant-time nonce equality (`secrets.compare_digest`).
  4. `before_request` rejects any `POST`/`PUT`/`PATCH`/`DELETE` request lacking a valid session-bound CSRF token with HTTP `403`.

---

## 7. Privacy & Logging Safeguards

- **Zero Health-Data Collection or Database:** No database is configured; `/screening-guidance` remains non-submitting.
- **Sanitized Application Logging:** `@app.after_request` logs only `method`, `path`, and `status`—explicitly excluding form values, query strings, CSRF tokens, session cookies, and secrets.
- **Infrastructure Logging Distinction:** Hosting-provider and reverse-proxy HTTP access logs are distinct from application logs and are not claimed to omit IP addresses unless configured and verified in deployment.
- **Sanitized Error Responses:** `templates/error.html` renders generic messages without stack traces or filesystem paths.

---

## 8. Automated Test Results (`tests/test_backend_foundation.py`)

Executed `.\.venv\Scripts\python.exe -m unittest tests/test_backend_foundation.py -v` — **8/8 tests passed** (`Command exited with code 0`):
1. `test_public_routes_return_200`: Confirmed `/`, `/nhis-research`, `/brfss-research`, `/screening-guidance`, `/privacy`, `/disclaimer` all return HTTP `200` and render without Jinja errors.
2. `test_unknown_route_returns_404`: Confirmed `/does-not-exist` returns HTTP `404` with `Page Not Found` and no `Traceback`.
3. `test_static_assets_and_i18n_json_load_200`: Confirmed `/static/css/style.css`, `/static/js/main.js`, and `/static/i18n/{en,ta,te,hi}.json` all return HTTP `200`.
4. `test_production_config_requires_flask_secret_key`: Confirmed `create_app("production")` raises `RuntimeError` when `FLASK_SECRET_KEY` is missing or whitespace, and configures `SESSION_COOKIE_SECURE=True` & `SESSION_COOKIE_HTTPONLY=True` when set.
5. `test_csrf_token_valid_invalid_expired_and_mismatched_session`: Confirmed valid tokens pass, tampered/empty/missing tokens fail, expired tokens (`sleep(1.1)` with `max_age=0`) fail, and tokens from another session fail.
6. `test_post_without_csrf_returns_403`: Confirmed `POST /screening-guidance` without a CSRF token returns HTTP `403`.
7. `test_post_with_valid_csrf_rejected_by_get_only_routes`: Confirmed `POST /screening-guidance` with a valid CSRF token returns HTTP `405` (no submission handler).
8. `test_research_pages_preserve_metrics_and_no_ml_inference_forms`: Confirmed Phase 7E NHIS/BRFSS metrics remain intact and zero `<form>` elements exist on `/nhis-research`, `/brfss-research`, or `/screening-guidance`.

---

## 9. Multilingual & Scientific-Integrity Verification

- **Multilingual:** Flask serves all four static JSON files (`/static/i18n/{en,ta,te,hi}.json`) with HTTP `200` and `main.js` with HTTP `200`. *(Live browser interactive switching via Flask was not re-executed in this headless `unittest` pass.)*
- **Scientific Integrity:** `/nhis-research` and `/brfss-research` remain strictly read-only aggregate research views with all Phase 7E metrics unchanged.

---

## 10. Known Limitations & Asset Integrity Confirmation

- **Limitations:** Screening-guidance backend processing, NHIS/BRFSS internal verification wrappers, and live browser testing of the Flask server are deferred to subsequent steps/phases per roadmap.
- **Unchanged Assets:** `requirements.txt`, all datasets, train/validation/test splits, `.joblib` model artifacts, `brfss_preprocessor.joblib`, preprocessing/training scripts, static i18n JSON files, and all prior Phase 1–8C reports remain completely unmodified.
- **Final Status:** **Approved — Phase 8D Step 1 Backend Foundation & Public Routes**

---

## 11. Final Independent Verification Findings

- **Source Files Inspected:** `app.py`, `config.py`, `services/__init__.py`, `services/csrf_service.py`, `templates/error.html`, `tests/test_backend_foundation.py`, and `notebooks/08D_backend_foundation_report.md`.
- **Files Modified During This Verification:** Only `notebooks/08D_backend_foundation_report.md` (corrected created-file count from 5 to 6 and recorded verification results).
- **CSRF Verification:** Confirmed `URLSafeTimedSerializer` signing (`CSRF_SALT`), session-nonce binding (`_csrf_nonce`), expiration enforcement (`CSRF_TOKEN_MAX_AGE = 3600`), constant-time nonce comparison (`secrets.compare_digest`), rejection of missing/tampered/expired/mismatched-session tokens (HTTP `403` on state-changing methods), non-blocking of safe HTTP methods (`GET`, `HEAD`, and `OPTIONS` are excluded from `STATE_CHANGING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}` in `app.py` and are not blocked by `enforce_csrf_on_state_change`), exclusion of tokens/cookies/secrets from logs, and sanitized error templates (`error.html`).
- **Expired-Token Test Review:** `test_csrf_token_valid_invalid_expired_and_mismatched_session` uses `time.sleep(1.1)` with `max_age=0`, which reliably exceeds the 1-second integer timestamp resolution of `URLSafeTimedSerializer` and triggers `SignatureExpired`.
- **Configuration Verification:** Confirmed `ProductionConfig` inherits `BaseConfig` (never `DevelopmentConfig`), raises `RuntimeError` if `FLASK_SECRET_KEY` is missing or whitespace, and sets `SESSION_COOKIE_SECURE=True`, `SESSION_COOKIE_HTTPONLY=True`, and `SESSION_COOKIE_SAMESITE="Lax"`.
- **Final Test Re-Run:** `.\.venv\Scripts\python.exe -m unittest tests/test_backend_foundation.py -v` passed **8/8 tests in 1.356s (`OK`)**.
- **Scope:** Phase 8D Step 2 has not been started.

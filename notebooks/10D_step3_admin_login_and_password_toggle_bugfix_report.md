# HealthBridge — Admin Login HTTP 500 & Password Visibility Toggle Bugfix Report

**Project:** Multilingual Deep Learning-Based Multi-Cancer Health Awareness and Colorectal Guidance System
**Main Website Brand:** HealthBridge (provisional)
**Phase:** Phase 10D Step 3 — Bug Investigation & Correction
**Report Status:** Pending Independent Review

---

## 1. Investigation Summary & Root Causes

### Issue 1 — Admin Login HTTP 500
- **Investigation:** Checked active processes on port `5000` (`netstat -ano` / `Win32_Process`), inspected `app.py` (`/admin/login`, `@app.errorhandler(500)`), `templates/admin_login.html`, `services/auth_service.py`, and `instance/healthbridge_auth.db`.
- **Root Causes Identified:**
  1. **Stale Running Server / Process Mismatch:** An existing `python.exe -m flask --app app run` process (outside the updated `.venv` / code state) was holding `127.0.0.1:5000`, serving stale routes/templates before or across edits.
  2. **Silent `@app.errorhandler(500)`:** `app.py`'s `@app.errorhandler(500)` returned `error.html` (or JSON) without calling `app.logger.exception(...)`, concealing server-side tracebacks in the Flask terminal when `Debug mode: off` (`launch_dev.py`).
- **Verification:** Reproducing `GET /admin/login` in `DevelopmentConfig` and against the restarted `launch_dev.py` server returns HTTP `200` with the Admin Login form (even with zero administrator accounts in `instance/healthbridge_auth.db`), and `POST /admin/login` with invalid/non-admin credentials returns HTTP `401` with `"Invalid administrator credentials."`.

### Issue 2 — Password Visibility Toggle Not Visible
- **Investigation:** Inspected rendered HTML on `/login`, `/register`, `/admin/login`, `/reset-password/<token>`, `templates/base.html`, `static/css/style.css`, `static/js/password_toggle.js`, and `config.py`.
- **Root Causes Identified:**
  1. **12-Hour Static Asset Caching (`SEND_FILE_MAX_AGE_DEFAULT`):** `DevelopmentConfig` in `config.py` inherited Flask's default 12-hour static cache lifetime (`43200s`), and `templates/base.html` referenced `/static/css/style.css` and `/static/js/password_toggle.js` without a cache-busting query parameter. Browsers that had loaded the site earlier continued serving the pre-toggle cached `style.css` and scripts.
  2. **CSS Layering & `[hidden]` Guard:** Added explicit `z-index: 2` on `.hb-password-toggle` and `.hb-password-toggle [hidden] { display: none; }` in `static/css/style.css` so no input background or rule can cover or simultaneously show both `eye` and `eye-off` SVGs.

---

## 2. Exact Corrections & Files Modified

- [config.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/config.py): Added `SEND_FILE_MAX_AGE_DEFAULT = 0` to `DevelopmentConfig`.
- [app.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/app.py): Added `app.logger.exception("Unhandled 500 error on %s", request.path)` inside `@app.errorhandler(500)` while preserving sanitized HTTP 500 responses.
- [templates/base.html](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/templates/base.html): Added `?v=20261201` cache-busting query strings to `style.css`, `appearance.js`, `password_toggle.js`, and `main.js`.
- [static/css/style.css](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/static/css/style.css): Added `z-index: 2` on `.hb-password-toggle` and `.hb-password-toggle [hidden] { display: none; }`.

---

## 3. Live Server & Browser Verification Status

- **Restarted Server:** Stopped the stale port `5000` process and started `.\.venv\Scripts\python.exe launch_dev.py`.
- **Live HTTP Verification (`http://127.0.0.1:5000`):**
  - `GET /admin/login` -> `200` (`hb-password-toggle` present)
  - `POST /admin/login` (invalid credentials + valid CSRF) -> `401` (`"Invalid administrator credentials."`)
  - `GET /login` -> `200` (`hb-password-toggle` present)
  - `GET /register` -> `200` (`hb-password-toggle` present)
  - `GET /static/css/style.css?v=20261201` -> `200` (`Cache-Control: no-cache, max-age=0`, `.hb-password-toggle` present)
  - `GET /static/js/password_toggle.js?v=20261201` -> `200` (`Cache-Control: no-cache, max-age=0`)
- **Interactive Browser Verification (`chrome_devtools`):** Previously blocked on this machine because Chrome remote debugging is not active (`Could not find DevToolsActivePort for chrome at C:\Users\nehal\AppData\Local\Google\Chrome\User Data\DevToolsActivePort` — ENOENT). Manual browser verification steps are provided in the final response.

---

## 4. Regression Test Results

- **Focused Admin Login & Password Visibility Suites** (`tests/test_phase10d_step3.py`, `tests/test_phase10d_password_visibility.py`): **9/9 passed in 3.843s**.
- **Full `.venv` Regression Suite** (10 modules): **71/71 passed in 16.893s**.
- **`.venv_tf` BRFSS Inference Suite** (`tests/test_brfss_inference_service.py`): **13/13 passed in 4.606s**.

---

## 5. Outstanding Limitations

1. Live Chrome screenshot capture and in-Chrome interactive click verification remain unexecuted due to `DevToolsActivePort` (ENOENT) when connecting `chrome_devtools`.

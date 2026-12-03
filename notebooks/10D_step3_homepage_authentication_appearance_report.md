# Phase 10D Step 3 — Homepage Simplification, Authentication Enhancements, Resend Email Integration and Appearance Customisation Report

**Project:** Multilingual Deep Learning-Based Multi-Cancer Health Awareness and Colorectal Guidance System
**Main Website Brand:** HealthBridge (provisional)
**AI Assistant Brand:** CareAI
**Phase:** Phase 10D Step 3
**Report Status:** Pending Independent Review

---

## 1. Objective

Implement a focused, security-hardened improvement to HealthBridge before Phase 10E covering:
1. Homepage research-section simplification (`Research Explorer` card).
2. Secure Forgot Password and single-use password reset flow.
3. Resend transactional email API integration (`services/email_service.py`).
4. Separate Administrator Login (`/admin/login`) and server-side RBAC (`/admin`).
5. Website colour-theme and text-appearance customisation (`/appearance`, `/api/appearance`).
6. Guest (`localStorage`) and authenticated (SQLite) preference persistence.
7. Multilingual parity across English (`en`), Tamil (`ta`), Telugu (`te`), and Hindi (`hi`).
8. Automated security and regression testing.

---

## 2. Homepage Simplification Summary

- Simplified [index.html](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/templates/index.html):
  - Removed `.hb-hero-stats` summary metric tiles (`31,260 / 4,689`, `211,169 / 31,676`) from the hero banner.
  - Replaced the separate NHIS and BRFSS homepage cards with a single **Research Explorer** card linking to `/brfss-research` and `/nhis-research`.
  - Removed the `#datasets-heading` **Dataset Overview** table from the homepage.
- Preserved `/nhis-research`, `/brfss-research`, `/screening-guidance`, `/health-awareness`, `/care-ai`, and all underlying models and preprocessing pipelines without modification.

---

## 3. Authentication & Password Reset Architecture

- **Database Schema (`services/auth_service.py`):**
  - Additive SQLite migration on `users` adding `role` (`'user'` default), `session_version` (`1` default), and `appearance_theme`, `appearance_text_size`, `appearance_font_style`, `appearance_line_spacing`, `appearance_text_spacing`.
  - Created `password_reset_tokens` table with `token_hash` (64-character SHA-256 hex digest) indexed via `idx_reset_token_hash`, `expires_at`, and `used_at`. Raw reset tokens are never stored in SQLite.
- **Forgot Password & Reset Routes (`app.py`, `templates/forgot_password.html`, `templates/reset_password.html`):**
  - `GET/POST /forgot-password` enforces CSRF, per-client rate limiting, and enumeration protection (identical generic confirmation message regardless of whether the email exists).
  - `GET/POST /reset-password/<token>` sets `Referrer-Policy: no-referrer`, redacts `/reset-password/<token>` in operational logs, enforces 30-minute expiry and atomic single-use consumption (`used_at IS NULL`), updates password using Werkzeug's default `scrypt` hashing, and increments `session_version` to invalidate active sessions.
  - Updated [login.html](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/templates/login.html) with links to `/forgot-password` and `/admin/login`.

---

## 4. Resend Transactional Email Integration

- Created [email_service.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/services/email_service.py):
  - `get_resend_config()` reads `RESEND_API_KEY` and `MAIL_FROM` (with fallback to `RESEND_FROM_EMAIL`) exclusively from environment variables (`.env` is gitignored).
  - `send_password_reset_email()` sends HTTPS POST requests to `https://api.resend.com/emails` with `RESEND_TIMEOUT_SECONDS = 10.0`, returning an `EmailDeliveryResult(sent, provider_status, message_id)` dataclass without logging API keys, reset URLs, or raw provider errors.
  - Automated tests mock `services.email_service.requests.post` and `app.send_password_reset_email` so no live emails are sent during CI/local test runs.

---

## 5. Separate Admin Login & Role-Based Access Control (RBAC)

- **Registration Lock:** `register_user()` always assigns `role='user'` regardless of input.
- **Controlled Provisioning:** Added `create_admin_user()`, `promote_user_to_admin()`, and CLI subcommands (`python -m services.auth_service promote-admin|create-admin --confirm`) in [auth_service.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/services/auth_service.py).
- **Routes & Enforcement (`app.py`, `templates/admin_login.html`, `templates/admin_panel.html`):**
  - `GET/POST /admin/login` calls `authenticate_user(..., required_role="admin")`, rejecting standard user accounts with `401`.
  - `GET /admin` is protected by `admin_required`, returning `401` when unauthenticated and `403` when authenticated as a standard `user`.

---

## 6. Appearance Customisation & Persistence

- Created [appearance.html](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/templates/appearance.html) and [appearance.js](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/static/js/appearance.js):
  - Controls for **Colour Theme** (`light`, `dark`, `system`), **Text Size** (`small`, `medium`, `large`), **Font Style** (`default`, `readable`), **Line Spacing** (`compact`, `normal`, `relaxed`), **Letter & Word Spacing** (`normal`, `increased`), plus **Live Preview** and **Reset to Default**.
  - Validated server-side and client-side against `APPEARANCE_ALLOWLISTS`.
  - Guest preferences persist in browser `localStorage` (`hb_appearance_prefs`). Authenticated preferences persist in SQLite via `POST /api/appearance` (CSRF-protected) and are injected pre-paint in [base.html](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/templates/base.html) to prevent flash of unstyled content.
  - CareAI's `.careai-workspace` preserves its dark theme across global theme changes while honoring typography and spacing preferences.

---

## 7. Multilingual Parity

- Updated `static/i18n/en.json`, `static/i18n/ta.json`, `static/i18n/te.json`, and `static/i18n/hi.json` with all Step 3 keys (`hb_nav.appearance`, `hb_home.research_explorer_*`, `auth.*`, `appearance.*`).
- Verified **511** leaf keys per locale file across all four languages with **0** missing, **0** extra, and **0** empty values.

---

## 8. Automated Testing & Regression Results

- Created [test_phase10d_step3.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/tests/test_phase10d_step3.py) covering:
  - Homepage simplification and Research Explorer links.
  - Forgot password CSRF, rate limiting, and enumeration protection.
  - SHA-256 token storage, `Referrer-Policy: no-referrer`, single-use enforcement, and `session_version` invalidation.
  - Mocked Resend email delivery and missing-config handling.
  - Admin RBAC isolation (`401`/`403`) and admin provisioning.
  - Appearance page, allowlist sanitization, and SQLite preference persistence.
- Updated [test_phase10b_auth_and_shell.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/tests/test_phase10b_auth_and_shell.py) (`test_guest_access_to_all_public_pages_and_homepage_metrics`) and [test_phase10d_careai.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/tests/test_phase10d_careai.py) (511-key parity check).
- **BRFSS TensorFlow Inference Suite (`.venv_tf`):** `tests/test_brfss_inference_service.py` — **13/13 passed in 4.440s**.
- **Full Flask & Step 3 Regression Suite (`.venv`):** 9 test modules (`test_backend_foundation.py`, `test_brfss_explorer_frontend.py`, `test_brfss_research_explorer_integration.py`, `test_integration_verification.py`, `test_phase10b_auth_and_shell.py`, `test_phase10c_health_awareness.py`, `test_phase10d_careai.py`, `test_phase10d_step3.py`, `test_screening_guidance_backend.py`) — **68/68 passed in 17.039s**.

---

## 9. Files Created & Modified

- **Created:** `services/email_service.py`, `templates/forgot_password.html`, `templates/reset_password.html`, `templates/admin_login.html`, `templates/admin_panel.html`, `templates/appearance.html`, `static/js/appearance.js`, `tests/test_phase10d_step3.py`, `notebooks/10D_step3_homepage_authentication_appearance_report.md`.
- **Modified:** `services/auth_service.py`, `app.py`, `templates/base.html`, `templates/index.html`, `templates/login.html`, `static/css/style.css`, `static/i18n/{en,ta,te,hi}.json`, `tests/test_phase10b_auth_and_shell.py`, `tests/test_phase10d_careai.py`.

# Phase 10B — Design System, Navigation, Homepage Redesign & Guest-First Authentication Report

**Project:** Multilingual Deep Learning-Based Multi-Cancer Health Awareness and Colorectal Guidance System
**Provisional Website Brand:** HealthBridge
**Phase:** 10B — Design System, Navigation, Homepage Redesign & Guest-First Authentication
**Report Status:** **Pending Independent Review**
**Date:** 2026-12-01

---

## 1. Implementation Summary

Phase 10B implemented the light medical design system, responsive three-zone website shell, redesigned HealthBridge homepage, and optional SQLite-backed guest-first authentication (`scrypt` password hashing via Werkzeug's default), while preserving all Phase 8A–8E ML/DL models, preprocessing pipelines, API contracts, CSRF/internal-auth protections, and Phase 9 content-accuracy updates.

Phases 10C–10G have **not** been started.

---

## 2. Files Created, Modified & Untouched

### 2.1 Created
- `services/auth_service.py` — Minimal SQLite user schema, parameterized queries, Werkzeug default `scrypt` hashing/verification, and input validation.
- `templates/_icons.html` — Self-hosted Lucide-style rounded-line SVG icon macro (`stroke-width="1.75"`).
- `templates/login.html` — Guest-first sign-in page with CSRF protection and "Continue as Guest" entry point.
- `templates/register.html` — Optional registration page with password confirmation and language preference.
- `tests/test_phase10b_auth_and_shell.py` — `9` unit/integration test methods covering Phase 10B shell, homepage metrics, auth, CSRF, permanent sessions, session fixation protection, rate limiting, concurrency, and 4-language parity.
- `notebooks/10B_design_system_navigation_homepage_authentication_report.md` — This report.

### 2.2 Modified
- `config.py` — Added `AUTH_DB_PATH` (`instance/healthbridge_auth.db`) and `PERMANENT_SESSION_LIFETIME = timedelta(hours=8)`.
- `app.py` — Initialized SQLite auth DB in `create_app()`, injected `current_user`, and added `GET/POST /login`, `GET/POST /register`, and `POST /logout` (with CSRF enforcement and `_csrf_nonce` rotation).
- `templates/base.html` — Upgraded to responsive 3-zone shell (`260px`/`76px` collapsible left sidebar, top utility bar, optional right contextual panel slot, mobile/tablet drawer, and Lucide SVG icons).
- `templates/index.html` — Redesigned HealthBridge homepage with hero, explicit denominator-labeled NHIS & BRFSS metrics, guest/login entry points, and upcoming module previews.
- `static/css/style.css` — Added `--hb-*` design tokens (light surfaces, radii `10px`–`24px` + pills, shadows, `150ms`–`220ms` transitions, `44×44px` touch targets, `:focus-visible`, `@media (prefers-reduced-motion: reduce)`), while keeping backward-compatible `--color-*` aliases.
- `static/js/main.js` — Added mobile drawer open/close (`#nav-toggle`, `#sidebar-backdrop`, `Escape`) and in-memory desktop sidebar collapse (`#sidebar-collapse-btn`).
- `static/i18n/{en,ta,te,hi}.json` — Added `hb_nav`, `hb_home`, and `auth` namespaces (`323` keys per locale file, with matching parity across all four locale files).

### 2.3 Untouched
- All NHIS/BRFSS datasets, preprocessing artifacts (`brfss_preprocessor.joblib`), trained models (`selected_mlp_model.keras`), `services/brfss_inference_service.py`, `services/brfss_research_explorer_service.py`, `services/screening_guidance_service.py`, `services/csrf_service.py`, `launch_dev.py`, `templates/{nhis_research,brfss_research,screening_guidance,privacy,disclaimer,error}.html`, all existing tests, and all prior reports (`09A`–`10A`).

---

## 3. Design System & Responsive Navigation Details

- **Light Medical Palette:** `#F4F8FB` canvas, `#FFFFFF` surface, `#EDF4FA` elevated surface, `#0B3B66` navy, `#0284C7` blue, `#0D9488` teal.
- **Corner-Radius Tokens:** `--hb-radius-xs: 10px`, `--hb-radius-sm: 12px`, `--hb-radius-md: 16px`, `--hb-radius-lg: 20px`, `--hb-radius-xl: 24px`, `--hb-radius-pill: 9999px`.
- **Icons:** Self-hosted Lucide-style SVGs via `templates/_icons.html` (no external CDN, no emojis).
- **Navigation Shell:**
  - Desktop (`>= 1024px`): Collapsible left sidebar (`260px` expanded / `76px` collapsed in-memory; does not add extra `localStorage` keys), top utility bar with Guest/User pill and language selector, optional right contextual panel slot.
  - Tablet/Mobile (`<= 1023px`): Sticky topbar with `44×44px` menu button, slide-over drawer, and backdrop.
  - Planned future modules (`Health Awareness`, `AI Health Assistant`, `About / How It Works`) are badged `Soon` with `aria-disabled="true"` rather than creating fake pages.

---

## 4. Homepage Redesign Details

- Redesigned `/` (`templates/index.html`) introduces **HealthBridge** with hero actions to BRFSS Research, Screening Guidance, and Sign In / Guest Mode.
- Preserves all verified research denominators explicitly:
  - **NHIS 2024:** Complete-Case Cohort `31,260` (`13.64%` positive); Held-Out Test `4,689` (`13.63%` positive).
  - **BRFSS 2024:** Complete-Case Cohort `211,169` (`73.95%` up-to-date); Held-Out Test `31,676` (`73.97%` up-to-date).
- Retains non-diagnostic medical limitation banner (`home.notice_title`, `home.notice_body`).

---

## 5. SQLite Schema & Authentication Implementation

- **Database:** SQLite (`instance/healthbridge_auth.db`, configurable via `AUTH_DB_PATH`).
- **Table `users`:** `id` (PK), `display_name`, `email` (UNIQUE + `idx_users_email`), `password_hash`, `preferred_language`, `created_at`. Zero medical/health/location/AI data stored.
- **Password Hashing:** Werkzeug default `generate_password_hash()` verified to produce `scrypt:...` hashes (`argon2` / `argon2-cffi` not used).
- **Validation & Flows:** Registration validates display name (`2`–`60` chars), normalized email, password (`8`–`128` chars), and confirmation match; duplicate emails return `HTTP 409`. Login returns generic `"Invalid email or password."` (`HTTP 401`) on both unknown email and bad password.

---

## 6. Guest-Access Verification

- Verified in `test_guest_access_to_all_public_pages_and_homepage_metrics` that `/`, `/nhis-research`, `/brfss-research`, `/screening-guidance`, `/privacy`, `/disclaimer`, `/login`, and `/register` all return `HTTP 200` without authentication.

---

## 7. Security Controls

- **CSRF:** Enforced on `POST /login`, `POST /register`, and `POST /logout` (`403` without valid token); `_csrf_nonce` is rotated on login, registration, and logout.
- **Cookies & Sessions:** `HttpOnly`, `SameSite=Lax`, `PERMANENT_SESSION_LIFETIME = 8 hours`, `Secure=True` in `ProductionConfig`.
- **SQL & Logging:** Parameterized `sqlite3` queries (`?` placeholders) with `contextlib.closing` connection cleanup; operational logs record only `method`, `path`, and `status` (no passwords or emails).

---

## 8. Multilingual Compatibility & Translation Limitations

- All existing `270` keys preserved; `53` new keys added across `en.json`, `ta.json`, `te.json`, and `hi.json` (**`323` keys per locale file with matching parity across all four files**).
- **Limitation:** Tamil, Telugu, and Hindi translations remain **draft translations** pending qualified human linguistic review.

---

## 9. Tests Executed & Exact Results

*(Updated to the latest verified post-correction test runs; earlier initial Phase 10B baseline was `49/49` in `.venv` before adding the 4 security/rate-limiter test methods in Section 12.)*

| Environment | Exact Command | Tests Run | Passed | Failed / Errors / Skipped | Duration | Status |
|---|---|---|---|---|---|---|
| `.venv` | `.\.venv\Scripts\python.exe -m unittest tests/test_phase10b_auth_and_shell.py tests/test_brfss_explorer_frontend.py tests/test_brfss_research_explorer_integration.py tests/test_backend_foundation.py tests/test_screening_guidance_backend.py tests/test_integration_verification.py -v` | `53` | `53` | `0` / `0` / `0` | `14.905s` | **PASS** |
| `.venv_tf` | `.\.venv_tf\Scripts\python.exe -m unittest tests/test_brfss_inference_service.py -v` | `13` | `13` | `0` / `0` / `0` | `4.670s` | **PASS** |

---

## 10. Known Issues & Remaining Limitations

1. Live browser DevTools visual/responsive/storage verification of the Phase 10B UI has not been run yet (scheduled for Phase 10G; earlier Chrome DevTools `DevToolsActivePort` attachment issue on this host remains).
2. Human linguistic review of Tamil, Telugu, and Hindi translations remains open.
3. Production deployment configuration (`FLASK_ENV=production`, `FLASK_SECRET_KEY`, `BRFSS_INFERENCE_TOKEN`, HTTPS, hosting logs) remains a pre-deployment gate.

---

## 11. Confirmation of Phase Scope

Phases **10C–10G** have **not** started.

**Report Status:** **Pending Independent Review**

---

## 12. Independent-Review Corrections: Authentication Session & Abuse-Protection Audit

### 12.1 Findings & Source Files Changed
- **Permanent Session Lifetime (`config.py`, `app.py`):** Verified `PERMANENT_SESSION_LIFETIME = timedelta(hours=8)` (`config.py`) and explicit `session.permanent = True` on both `POST /login` and `POST /register` (`app.py`). Verified via `test_permanent_session_and_session_fixation_protection` (`sess.permanent is True` and `Expires=` in `Set-Cookie`).
- **Session Fixation Protection (`app.py`):** Verified `session.clear()` followed by fresh `session[SESSION_NONCE_KEY] = secrets.token_urlsafe(32)` on `POST /login`, `POST /register`, and `POST /logout`. Confirmed pre-authentication session keys are purged, `_csrf_nonce` rotates on every auth state transition, old CSRF tokens are rejected (`HTTP 403`), and guest access continues to work.
- **Authentication Abuse Protection & Bounded Storage (`services/auth_service.py`, `app.py`, `templates/login.html`, `templates/register.html`, `static/i18n/{en,ta,te,hi}.json`):**
  - Added a dependency-free, thread-safe (`threading.Lock`) in-memory sliding-window rate limiter: `LOGIN_MAX_FAILURES = 10` per `300s` (reset via `clear_auth_attempts()` on successful login) and `REGISTER_MAX_ATTEMPTS = 10` per `300s`.
  - Exceeding the limit returns `HTTP 429` with `auth.err_rate_limited` (`323` leaf keys across all 4 locale files) and matching server-side English fallback text.
  - **Bounded Cleanup & Capacity-Reached Behaviour (`_cleanup_stale_buckets`, `MAX_RATE_LIMIT_BUCKETS = 4096`):** When `len(_ATTEMPT_BUCKETS) >= 4096` and a new `(client_key, action)` is recorded (or every `128` buckets), `_cleanup_stale_buckets()` first prunes all expired timestamps (`<= now - window_seconds`) and deletes empty buckets. If `4096` active non-expired buckets remain, it evicts the bucket with the oldest most-recent timestamp (`min(..., key=lambda k: bucket[-1])`) before inserting the new bucket, keeping total tracked buckets strictly `<= 4096`. Passwords and emails remain excluded from operational logs.
  - **Focused Capacity Verification (`.\.venv\Scripts\python.exe -m unittest tests/test_phase10b_auth_and_shell.py -v`):** **`9/9` passed** in `4.282s` (`0` failed, `0` skipped), including `test_rate_limiter_concurrency_and_bounded_cleanup` verifying `len(_ATTEMPT_BUCKETS) == 4096` at capacity and automatic deletion of expired buckets.

### 12.2 Updated Regression Test Results
- **New/Updated Tests in `tests/test_phase10b_auth_and_shell.py` (`9` methods total):**
  - `test_permanent_session_and_session_fixation_protection`
  - `test_login_rate_limiting_returns_429`
  - `test_successful_login_resets_counter_and_registration_rate_limit`
  - `test_rate_limiter_concurrency_and_bounded_cleanup`
- **`.venv` Suite** (`.\.venv\Scripts\python.exe -m unittest tests/test_phase10b_auth_and_shell.py tests/test_brfss_explorer_frontend.py tests/test_brfss_research_explorer_integration.py tests/test_backend_foundation.py tests/test_screening_guidance_backend.py tests/test_integration_verification.py -v`):
  - **53/53 passed** (`0` failed, `0` errors, `0` skipped) in `14.905s`.
- **`.venv_tf` Suite** (`.\.venv_tf\Scripts\python.exe -m unittest tests/test_brfss_inference_service.py -v`):
  - **13/13 passed** (`0` failed, `0` errors, `0` skipped) in `4.670s`.

### 12.3 Remaining Limitations
1. The in-memory rate limiter in `services/auth_service.py` is **single-process only** (`request.remote_addr`). Furthermore, because `MAX_RATE_LIMIT_BUCKETS = 4096` evicts the oldest active bucket when `4096` non-expired keys are present, an attacker rotating `>= 4096` distinct client addresses within `300s` can evict an idle rate-limited IP bucket early or bypass per-IP throttling; production multi-worker deployments must enforce shared-store (e.g., Redis) or reverse-proxy rate limiting alongside per-account throttling.
2. Live browser DevTools visual/storage verification (Phase 10G), human `ta`/`te`/`hi` translation review, and production HTTPS/proxy-log configuration remain open.

**Report Status:** **Pending Independent Review**

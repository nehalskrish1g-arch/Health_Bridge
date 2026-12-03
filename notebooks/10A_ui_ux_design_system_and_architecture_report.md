# PHASE 10A — Complete UI/UX Redesign Planning, Design System & Website Architecture Audit

**Academic Project Title:** Multilingual Deep Learning-Based Multi-Cancer Health Awareness and Colorectal Guidance System
**Proposed Commercial Website Brand:** HealthBridge *(provisional; not legally or commercially verified)*
**Phase:** 10A — UI/UX Design System, Website Architecture & Planning
**Mode:** Read-Only Project Audit and Planning (No Implementation)
**Phase 10A Status:** **PASS** *(Audit & Blueprint Complete)*
**Report Status:** **Pending Independent Review**
**Date:** 2026-12-01

> **Classification Legend:** Throughout this document, every item is explicitly separated into:
> - **[EXISTING — VERIFIED]**: Observed directly in the current codebase (`app.py`, `templates/`, `static/`, `services/`, `tests/`).
> - **[PROPOSED DESIGN]**: Visual, layout, token, and UX architecture planned for Phase 10B+.
> - **[PROPOSED FUTURE FUNCTIONALITY]**: New backend/frontend capabilities not yet implemented (Auth, AI Assistant, Pharmacy Discovery, PWA, Screening Rules).
> - **[DECISION REQUIRED]**: Architectural or product choices requiring explicit user approval before implementation.

---

## 1. Executive Summary

This blueprint defines the complete UI/UX redesign, hybrid visual design system, and modular architecture to evolve the verified academic prototype into **HealthBridge** (provisional brand), a modern, trustworthy, multilingual healthcare-awareness platform—while strictly preserving all approved Phase 8A–8E ML/DL models, preprocessing pipelines, API contracts, CSRF/internal-auth security controls, and clinical-safety boundaries.

- **Current State (`[EXISTING — VERIFIED]`):** A clean, functional Flask (`3.1.3`) + vanilla JS/CSS application serving 6 public pages (`/`, `/nhis-research`, `/brfss-research`, `/screening-guidance`, `/privacy`, `/disclaimer`) and 2 CSRF-protected POST endpoints (`/api/screening-guidance`, `/api/brfss-research-explorer`), backed by an isolated `.venv_tf` TensorFlow inference service (`127.0.0.1:5051`) and `4`-language i18n (`en`, `ta`, `te`, `hi`, `270` leaf keys).
- **Redesign Direction (`[PROPOSED DESIGN]`):** A **Hybrid Visual System**—a calm, high-trust **light medical interface** (white/ice-blue surfaces, deep navy-to-teal/cyan accents, left-side collapsible navigation, unified rounded-line icon system) paired with a **dedicated dark futuristic AI Health Assistant workspace** (`#0B1120` navy/charcoal canvas, restrained cyan/blue accents, left conversation history, right chat & integrated pharmacy map panel).
- **No Implementation Performed:** Zero source files, templates, CSS, JS, i18n JSONs, models, or tests were modified in Phase 10A.

---

## 2. Existing Project Structure & Actual Implementation Audit

### 2.1 Verified File & Component Inventory (`[EXISTING — VERIFIED]`)

| Layer | Actual Files Observed | Verified Implementation Details |
|---|---|---|
| **Entry & Config** | `app.py`, `config.py`, `launch_dev.py` | Flask app factory `create_app()`; `DevelopmentConfig`/`TestingConfig`/`ProductionConfig`; `MAX_CONTENT_LENGTH = 16 KB`; `launch_dev.py` starts `.venv_tf` (`127.0.0.1:5051`) + `.venv` (`127.0.0.1:5000`, `--no-reload`) with per-launch `BRFSS_INFERENCE_TOKEN`. |
| **Public Routes** | `app.py` (`L74-L97`) | `GET /`, `/nhis-research`, `/brfss-research`, `/screening-guidance`, `/privacy`, `/disclaimer`, plus sanitized `400/403/404/413/500` handlers (`error.html`). |
| **API Endpoints** | `app.py` (`L101-L197`) | `POST /api/screening-guidance` (in-memory validation, `rules_implemented: False`) and `POST /api/brfss-research-explorer` (6-field validation -> `brfss_preprocessor.joblib` 13-float transform -> loopback `http://127.0.0.1:5051/internal/predict` with `X-Internal-Auth`). |
| **Security & Privacy** | `services/csrf_service.py`, `app.py`, `services/brfss_inference_service.py` | Signed `HttpOnly`, `SameSite=Lax` session cookie storing only `_csrf_nonce`; `URLSafeTimedSerializer` CSRF validation on `POST/PUT/PATCH/DELETE`; `hmac.compare_digest` on `X-Internal-Auth`; `method/path/status`-only operational logs; zero DB/disk/`sessionStorage` persistence (`localStorage` stores only `preferred_language`). |
| **Templates** | `templates/base.html`, `index.html`, `nhis_research.html`, `brfss_research.html`, `screening_guidance.html`, `privacy.html`, `disclaimer.html`, `error.html` | Jinja2 templates extending `base.html` (`96` lines). Uses top `.site-header` + horizontal `.main-nav` + `.site-footer`, with `data-i18n`, `data-i18n-html`, `data-i18n-aria-label`, `data-i18n-title` hooks. |
| **Stylesheet & JS** | `static/css/style.css` (`593` lines), `static/js/main.js` (`491` lines) | CSS custom properties (`--color-primary: #0f3d5e`, `--color-accent: #0d7377`, `--color-bg: #f7f9fb`, `--radius-sm: 6px`, `--radius-md: 10px`, `--max-width: 1120px`), single `@media (max-width: 768px)` breakpoint, `:focus-visible` outline. Vanilla ES5/ES6 JS handles form fetch + CSRF, language switching, and mobile nav toggle. |
| **Multilingual i18n** | `static/i18n/{en,ta,te,hi}.json` | `270` leaf keys across `10` sections (`meta`, `nav`, `home`, `nhis`, `metrics_guide`, `brfss`, `guidance`, `privacy`, `disclaimer`, `brfss_explorer`). `ta`/`te`/`hi` are unreviewed drafts. |
| **Tests** | `tests/test_*.py` (`6` files) | `.venv`: `44/44` passing (`test_brfss_explorer_frontend.py`, `test_brfss_research_explorer_integration.py`, `test_backend_foundation.py`, `test_screening_guidance_backend.py`, `test_integration_verification.py`). `.venv_tf`: `13/13` passing (`test_brfss_inference_service.py`). |

### 2.2 What Does NOT Exist Yet (`[PROPOSED FUTURE FUNCTIONALITY]`)
- **No user database, registration, login, or profile system.**
- **No AI Health Assistant UI, chat history, or LLM/RAG backend.**
- **No Pharmacy Discovery, geolocation, or map integration.**
- **No PWA manifest, app icons, or service worker.**
- **No dedicated Health Awareness or About / How It Works pages.**
- **No clinical colorectal screening rules (`rules_implemented: False`).**

### 2.3 Reusable Components, Dependencies & Existing Inconsistencies
- **Reusable:** `csrf_service.py`, `brfss_research_explorer_service.py`, `brfss_inference_service.py`, `screening_guidance_service.py`, `launch_dev.py`, the `data-i18n*` engine in `main.js`, and all `270` existing i18n keys.
- **Technical Limitations & Inconsistencies:**
  - `base.html` and templates contain scattered inline `style="..."` attributes (e.g., `margin: 0 0 0.5rem;`) that should be migrated to utility/component classes.
  - `style.css` has only one breakpoint (`768px`) and small corner radii (`6px`/`10px`), with no icon system.
  - `index.html` (`L108`) still describes the BRFSS Dataset Overview row as `Balanced Logistic Regression (not deep learning)`, which should be aligned in Phase 10B/10C to note both the NHIS/BRFSS benchmark tables and the Phase 8E TensorFlow/Keras Research Explorer.
  - No automated chart resizing/container tokens beyond basic responsive wrappers.

---

## 3. Proposed Brand & Visual Identity (`[PROPOSED DESIGN]`)

- **Provisional Brand Name:** **HealthBridge** *(Academic & Public Health Awareness Platform — provisional name; not legally cleared)*.
- **Design Philosophy — Hybrid Visual System:**
  1. **Main Platform (Light Clinical Clarity):** White (`#FFFFFF`) and ice-slate (`#F4F8FB`) surfaces, deep medical navy (`#0B2545`), clinical blue (`#0EA5E9` / `#0284C7`), and teal (`#0D9488`) accents. High-contrast, calm, low-fatigue reading for research benchmarks, forms, and medical disclaimers.
  2. **AI Health Assistant (Dark Futuristic Workspace):** Dedicated dark navy/charcoal surface (`#090F1E` / `#111A2E`), subtle cyan/blue rim lighting (`rgba(56, 189, 248, 0.18)`), rounded chat bubbles, and integrated pharmacy cards/map. Kept strictly to the AI workspace and floating launcher so the main site remains clinical and readable.

---

## 4. Color Palette & Typography Recommendations (`[PROPOSED DESIGN]`)

### 4.1 Color Tokens
| Token | Light Mode (Main Site) | Dark Mode (AI Assistant) | Purpose |
|---|---|---|---|
| `--hb-bg-canvas` | `#F4F8FB` | `#090F1E` | Page / workspace background |
| `--hb-bg-surface` | `#FFFFFF` | `#111A2E` | Primary cards, chat panel, sidebar |
| `--hb-bg-elevated` | `#EDF4FA` | `#18243F` | Secondary panels, user chat bubble / hover |
| `--hb-border-subtle` | `#DCE6F0` | `rgba(148, 163, 184, 0.18)` | Card & input borders |
| `--hb-text-primary` | `#0F172A` | `#F1F5F9` | Headings & primary body copy (`>= 4.5:1` contrast) |
| `--hb-text-muted` | `#475569` | `#94A3B8` | Metadata, helper text, timestamps |
| `--hb-brand-primary` | `#0B3B66` | `#38BDF8` | Primary actions, active nav, key headings |
| `--hb-brand-accent` | `#0D9488` | `#2DD4BF` | Clinical teal highlights, links, positive badges |
| `--hb-gradient-hero` | `linear-gradient(135deg, #0B3B66 0%, #0D9488 100%)` | `linear-gradient(135deg, #0F172A 0%, #0C2D48 100%)` | Controlled hero/CTA gradients |
| `--hb-warn-bg / text` | `#FFFBEB` / `#92400E` | `rgba(245, 158, 11, 0.12)` / `#FCD34D` | Medical & high-risk warning banners |

### 4.2 Typography Tokens
- **Primary UI & Headings:** `"Plus Jakarta Sans", "Inter", system-ui, -apple-system, "Segoe UI", sans-serif` (or self-hosted/local fallback; must include `"Noto Sans Tamil", "Noto Sans Telugu", "Noto Sans Devanagari"` for seamless Indic script rendering without fallback jitter).
- **Monospace (Model Metrics / Codes):** `"JetBrains Mono", ui-monospace, SFMono-Regular, Consolas, monospace`.
- **Type Scale:** `clamp(1.75rem, 2.5vw, 2.35rem)` (`h1`), `1.375rem` (`h2`), `1.125rem` (`h3`), `1rem` (`body`, `line-height: 1.65`), `0.875rem` (`sm`/`labels`).

---

## 5. Icon System & Corner-Radius Tokens (`[PROPOSED DESIGN]`)

### 5.1 Unified Icon System
- **Family:** **Lucide Icons** (self-hosted SVG sprite or inline SVG macro in Jinja2 — **no external CDN dependency** required for offline/privacy safety, and **no emojis** for core UI icons).
- **Consistent Stroke & Sizing:** `stroke-width="1.75"`, `stroke-linecap="round"`, `stroke-linejoin="round"`.
  - `--hb-icon-sm: 16px` (inline badges, breadcrumbs)
  - `--hb-icon-md: 20px` (sidebar nav, buttons, inputs)
  - `--hb-icon-lg: 24px` (section headers, cards, floating AI trigger)
- **Domain Mapping:** Home (`home`), Health Awareness (`heart-pulse`), NHIS Research (`bar-chart-3`), BRFSS Research (`activity`), Screening Guidance (`clipboard-check`), AI Health Assistant (`sparkles` / `bot`), About / How It Works (`info`), Privacy & Disclaimer (`shield-check`), Pharmacies (`map-pin`), Account/Guest (`user-circle`), Language (`globe`).

### 5.2 Corner-Radius Tokens
| Token | Value | Target Components |
|---|---|---|
| `--hb-radius-xs` | `10px` | Checkboxes, small badges, icon buttons |
| `--hb-radius-sm` | `12px` | Inputs, selects, compact buttons |
| `--hb-radius-md` | `16px` | Primary CTA buttons, form groups, alert banners |
| `--hb-radius-lg` | `20px` | Standard content cards, metric tiles, chat bubbles |
| `--hb-radius-xl` | `24px` | Hero panels, modals, AI assistant workspace containers |
| `--hb-radius-pill` | `9999px` | Navigation pills, status chips, floating AI launcher |

---

## 6. Spacing, Shadow & Animation Tokens (`[PROPOSED DESIGN]`)

- **Spacing Scale (`4px` base):** `--hb-space-1: 4px`, `--hb-space-2: 8px`, `--hb-space-3: 12px`, `--hb-space-4: 16px`, `--hb-space-5: 24px`, `--hb-space-6: 32px`, `--hb-space-8: 48px`.
- **Elevation / Shadows:**
  - `--hb-shadow-sm: 0 1px 3px rgba(15, 23, 42, 0.06), 0 1px 2px rgba(15, 23, 42, 0.04)`
  - `--hb-shadow-md: 0 8px 24px -4px rgba(11, 59, 102, 0.08)`
  - `--hb-shadow-lg: 0 16px 40px -8px rgba(11, 59, 102, 0.14)` (modals / floating AI widget)
- **Microinteractions & Reduced Motion:**
  - `--hb-ease: cubic-bezier(0.22, 1, 0.36, 1)`; durations `150ms` (hover/press `scale(0.985)`), `220ms` (sidebar collapse, dropdowns, card lift `translateY(-2px)`).
  - Mandatory `@media (prefers-reduced-motion: reduce)` rule disabling transforms and transitions.

---

## 7. Desktop, Tablet & Mobile Navigation Plans (`[PROPOSED DESIGN]`)

- **Desktop (`>= 1024px`) — 3-Zone App Shell:**
  - **Left Sidebar (`260px` expanded / `76px` collapsed):** Brand mark (`HealthBridge`), 9 primary nav links (Home, Health Awareness, NHIS Research, BRFSS Research, Screening Guidance, AI Health Assistant, About / How It Works, Privacy & Disclaimer, Login / Guest), and pinned Language Selector + Collapse toggle at bottom.
  - **Main Content Area (fluid, `max-width: 1080px`):** Top utility bar (breadcrumb + Guest/Account pill + quick language switcher) + page content.
  - **Optional Right Contextual Panel (`280px–320px`, desktop `>= 1280px` only on research/guidance pages):** Sticky "Quick Safety Boundaries", "Section Jump Links", or "Dataset Key Facts" — omitted on Home & AI Assistant to avoid overcrowding.
- **Tablet (`768px–1023px`):** Collapsible icon-rail or slide-over drawer sidebar; right contextual panel stacks cleanly below main content or collapses into an accordion.
- **Mobile (`< 768px`):** Sticky top header (`56px`) with Brand + Language pill + Hamburger drawer trigger; full-height slide-over navigation drawer; touch targets `>= 44×44px`; floating AI Assistant button positioned bottom-right (`bottom: 20px; right: 16px`) above safe-area inset.

---

## 8. Page-by-Page Redesign Blueprint

| Route | Status | Redesign Plan (`[PROPOSED DESIGN]` / `[PROPOSED FUTURE FUNCTIONALITY]`) |
|---|---|---|
| `/` (Home) | `[EXISTING]` -> Redesign | Hero introducing **HealthBridge** with prominent **"Open AI Health Assistant"** CTA (`[PROPOSED FUTURE]`), 3-card quick-launch grid (NHIS, BRFSS, Screening Guidance), Health Awareness highlights, Platform Limitations callout, Dataset Overview table (updated to reflect Phase 8E TF explorer), and structured 3-column footer. |
| `/health-awareness` | `[PROPOSED FUTURE]` | Educational hub covering colorectal & multi-cancer awareness, modifiable lifestyle factors, and red-flag symptoms (static/reviewed educational content, PWA-cacheable). |
| `/nhis-research` | `[EXISTING]` -> Redesign | Modern metric cards (`31,260` complete-case [`13.64%`] / `4,689` held-out test [`13.63%`]), interactive/styled comparison table (`Balanced LR` primary vs `Balanced RF`), feature-importance visual bars, preserved `CANCER_HISTORY` non-diagnostic banner. |
| `/brfss-research` | `[EXISTING]` -> Redesign | Modern KPI cards (`211,169` complete-case [`73.95%`] / `31,676` held-out test [`73.97%`]), interactive **BRFSS 2024 Survey-Pattern Research Explorer** card with step/pill inputs, live loading state, score gauge (`0.50` threshold marker), and preserved uncalibrated-score disclaimer. |
| `/screening-guidance` | `[EXISTING]` -> Redesign | Clean multi-step visual form preserving all 5 validated fields (`age_range`, `prior_screening`, `test_type`, `last_test_year`, `risk_context`), prominent High-Risk & Symptomatic alert banner, and clear `Preview` response card (`rules_implemented: False` preserved until clinical rules are approved). |
| `/ai-assistant` | `[PROPOSED FUTURE]` | Dedicated dark futuristic workspace: left conversation list (opt-in saved history for logged-in users; ephemeral for guests), right chat stream, suggested prompts, safety banner, and integrated pharmacy discovery/map drawer. |
| `/about` | `[PROPOSED FUTURE]` | "About / How It Works" explaining NHIS vs. BRFSS vs. Screening Guidance vs. AI Assistant boundaries and academic provenance. |
| `/privacy` & `/disclaimer` | `[EXISTING]` -> Redesign | Clean readable typography, collapsible technical appendix, and **all Phase 9 Step 2/2A accuracy wording preserved verbatim**. |
| `/auth` (`/login`, `/register`) | `[PROPOSED FUTURE]` | Clean split-card auth UI with explicit **"Continue as Guest"** option, password strength/validation, and privacy consent notice. |

---

## 9. AI Assistant UI & Backend Architecture (`[PROPOSED FUTURE FUNCTIONALITY]`)

- **UI Architecture:**
  - Full-page `/ai-assistant` (dark theme `#090F1E`, left history sidebar, right chat canvas, bottom composer with `Enter` to send / `Shift+Enter` newline, language selector synced with `preferred_language`, suggested starter chips, skeleton loading, and inline source/safety citations).
  - **Floating AI Entry Point** on all light-mode pages: pill FAB opening a compact `380×520px` dark drawer/popover with a "Expand to Full Assistant" link.
- **Backend & Safety Architecture:**
  - `POST /api/ai-assistant` (CSRF-protected, rate-limited, `MAX_CONTENT_LENGTH` bounded) -> **Deterministic Safety & Intent Guardrail Layer** -> **Reviewed Knowledge Retrieval (RAG)** over curated CDC/NCI/WHO colorectal & general awareness documents -> **LLM Provider Adapter** -> **Post-Generation Safety Filter** (appends medical boundary notice & source links).
  - **Emergency Handling & Clinical Boundaries:**
    - Clearly distinguish **educational warning-sign awareness** (general information about red-flag symptoms) from **clinical triage** (which this system does **not** perform).
    - **Do not rely solely on an LLM to identify emergencies:** a deterministic, rule-based pre-LLM and post-LLM safety layer must detect urgent/red-flag symptom terms (e.g., rectal bleeding, chest pain, severe shortness of breath, sudden neurological deficits) and surface **pre-reviewed emergency escalation guidance** directing the user to seek immediate professional/emergency care.
    - Strictly preserve **no-diagnosis** and **no-prescription / no-dosage** boundaries across both deterministic rules and LLM prompts.
  - **Provider Evaluation (`[DECISION REQUIRED]`):**
    - All provider data-retention, training-opt-out, and privacy guarantees are **unverified** and **require a provider-specific privacy and contractual review** (e.g., DPA / zero-retention verification) prior to integration.
    - **Do not transmit identifiable health information or precise location** to any external AI provider without explicit user/project approval and appropriate technical/contractual safeguards.

| Option | Pros | Cons / Risks | Privacy & Cost (Requires Verification) |
|---|---|---|---|
| **1. Hosted Commercial API (e.g., Gemini API / OpenAI)** | High multilingual fluency (`en`/`ta`/`te`/`hi`), low infra burden | External data transmission; API key management & per-token cost | Retention/zero-training guarantees **require contractual verification** |
| **2. Local Open-Weight LLM (e.g., Ollama / vLLM)** | No external query transmission; no per-token cost | High GPU/RAM requirement; weaker Tamil/Telugu/Hindi quality | Strongest data locality; high local hardware cost |
| **3. Hybrid (Curated FAQ/RAG + Hosted LLM with strict minimization)** | Grounded in reviewed medical sources; reduces hallucination | Slightly higher orchestration complexity | External API privacy still **requires contractual review** |

---

## 10. Login, Registration & Guest-Access Architecture (`[PROPOSED FUTURE FUNCTIONALITY]`)

- **Guest-First Principle:** All public awareness, NHIS, BRFSS, Screening Guidance, Privacy, Disclaimer, and basic AI Assistant queries **must remain accessible without registration**.
- **Optional Accounts (`/login`, `/register`, `/profile`) (`[DECISION REQUIRED]`):**
  - **Database & Password-Hashing Choices Pending Approval:** Both the user database backend (e.g., SQLite vs. PostgreSQL) and password-hashing mechanism remain **pending explicit approval** prior to Phase 10B.
  - Note on hashing: Werkzeug's default `generate_password_hash` does **not** automatically use Argon2 (it defaults to `scrypt` / `pbkdf2` depending on version/platform); using **Argon2** requires adding a supporting library such as `argon2-cffi` (not currently installed).
  - All auth routes must enforce CSRF protection and `HttpOnly`, `SameSite=Lax` (`Secure=True` in production) session cookies.
  - **Opt-In AI History:** Guest chats live strictly in memory (cleared on refresh/close). Logged-in users default to **ephemeral mode** unless they explicitly toggle *"Save my AI chat history"* (with one-click delete-all history).
  - **Profile Fields:** Display name, preferred language (`en`/`ta`/`te`/`hi`), optional saved-history consent flag—no mandatory sensitive medical records.

---

## 11. Pharmacy Discovery & Map-Provider Comparison (`[PROPOSED FUTURE FUNCTIONALITY]`)

- **Purpose & Boundary:** Helps users locate nearby physical pharmacies or legitimate online pharmacy links to **fulfil an existing clinician-issued prescription**. The AI **never** selects, recommends, or prescribes medicines, and **never** claims live stock availability without verified provider API confirmation.
- **UX Flow:** Triggered inside AI Assistant when user asks for nearby pharmacies -> explicit browser geolocation permission prompt (or manual area / 6-digit PIN-code input) -> displays split list + interactive map pins (name, address, distance, phone/external map link) + online pharmacy directory links.
- **Map & Discovery Provider Comparison (`[DECISION REQUIRED]`):**

| Option | Cost | India/Global Coverage | Privacy & API Terms | Recommendation |
|---|---|---|---|---|
| **OpenStreetMap + Leaflet + Nominatim/Overpass** | Free / Open-source | Good urban coverage; uneven rural/small-pharmacy POI data in India | High privacy (self-hostable, no commercial tracking); Overpass rate limits | Best zero-cost academic/MVP baseline |
| **Google Maps Platform (Places + Maps JS)** | Pay-as-you-go (monthly free credit tier) | Superior pharmacy POI, hours, and phone coverage in India | Requires API key, billing account, and Google Maps attribution/ToS | Best data accuracy if budget/API key approved |

---

## 12. Multilingual Architecture & Human-Review Requirements

- **`[EXISTING — VERIFIED]`:** Client-side `fetch("/static/i18n/<lang>.json")` in `main.js` with `270` leaf keys across `en`, `ta`, `te`, `hi` and `localStorage.preferred_language`.
- **`[PROPOSED DESIGN]`:** Preserve all `270` existing keys; add new top-level namespaces (`nav_ext`, `awareness`, `about`, `auth`, `ai`, `pharmacy`, `pwa`) with automated CI/unittest parity checks ensuring `0` missing/empty keys. Ensure `Noto Sans Tamil/Telugu/Devanagari` font support and test longer Indic strings in fixed-width buttons/sidebar items.
- **Human Review Requirement:** All existing `ta`/`te`/`hi` medical/privacy strings and all future Phase 10B–10F translations **must be marked as unreviewed drafts** until signed off by qualified Tamil, Telugu, and Hindi reviewers.

---

## 13. PWA Architecture & Offline Limitations (`[PROPOSED FUTURE FUNCTIONALITY]`)

- **Installability:** Add `/static/manifest.webmanifest` (`name: "HealthBridge"`, `short_name: "HealthBridge"`, `display: "standalone"`, `theme_color: "#0B3B66"`, `background_color: "#F4F8FB"`, `192x192` and `512x512` PNG icons) and register `/sw.js` at root scope.
- **Service Worker Caching Strategy, Versioning & Invalidation:**
  - **Cache Versioning & Invalidation:** Use explicit versioned cache names (e.g., `hb-static-v1`, `hb-edu-v1`). On service worker `activate`, delete all prior cache versions via `caches.delete()`, and enforce bounded cache expiration (TTL / max-entry limits) for static/educational entries.
  - **Static Assets (`Cache-First` with versioned URLs/cache):** `/static/css/*`, `/static/js/*`, `/static/icons/*`, `/static/i18n/*.json`.
  - **Public Educational Pages (`Stale-While-Revalidate` with short TTL):** `/`, `/health-awareness`, `/about`, `/offline`.
  - **Policy & Safety Pages (`NetworkFirst` with offline fallback):** `/privacy` and `/disclaimer` must **not** be served indefinitely stale from cache so privacy and medical-disclaimer updates reach users promptly whenever online.
  - **Network-Only (NEVER Cached):** `/api/brfss-research-explorer`, `/api/screening-guidance`, `/api/ai-assistant`, `/api/pharmacy-search`, `/api/auth/*`, and any authenticated user profile, personalized response, or saved chat history.

---

## 14. Existing Functionality Preservation Matrix & Source Metric Cross-Check

| Existing Feature / Control | Must Remain Unchanged | Verification Gate |
|---|---|---|
| NHIS ML benchmarks (`31,260` complete-case [`13.64%`] / `4,689` held-out test [`13.63%`], `Balanced LR` / `Balanced RF`) | Numbers, metrics, `CANCER_HISTORY` boundary | `test_integration_verification.py` |
| BRFSS DL model (`selected_mlp_model.keras`), `brfss_preprocessor.joblib`, `0.50` threshold | Model, features (`13`), `.venv_tf` isolation (`127.0.0.1:5051`) | `test_brfss_inference_service.py` (`13/13`), `test_brfss_research_explorer_integration.py` |
| BRFSS cohort vs. test prevalence (`211,169` complete-case [`73.95%`] / `31,676` held-out test [`73.97%`]) | Exact split/cohort denominators preserved; never altered to force agreement | `notebooks/04B_brfss_variable_verification.md`, `notebooks/05_brfss_preprocessing_report.md` |

### 14.1 Source-Report Metric Cross-Check (`73.95%` vs. `73.97%` BRFSS Explanation)
- **BRFSS (`notebooks/04B_brfss_variable_verification.md` `L180-L187`, `notebooks/05_brfss_preprocessing_report.md` `L21, L90-L91`):**
  - `73.95%` (`156,163 / 211,169`) is the positive `CRC_SCREENING_UPTODATE` prevalence in the **complete-case analytical cohort (`N = 211,169`)** and the **70% training split (`N = 147,818`)**.
  - `73.97%` is the positive prevalence in the **15% held-out test split (`N = 31,676`)**, as displayed in `templates/index.html` (`L107`) and `templates/brfss_research.html` (`L60`).
  - **Resolution:** Both figures are accurate for their respective denominators and are **not** an error; Phase 10C dashboards must label each metric with its exact cohort/split denominator rather than altering any dataset or model statistic.
- **NHIS (`notebooks/04_nhis_preprocessing_report.md` `L87, L109`):**
  - `13.64%` (`4,265 / 31,260`) is the complete-case cohort prevalence (`N = 31,260`), whereas `13.63%` (`639 / 4,689`) is the held-out test split prevalence (`N = 4,689`). Both must retain their explicit denominator labels.
| `POST /api/brfss-research-explorer` & `POST /api/screening-guidance` schemas | Request/response JSON contracts, error keys | `test_screening_guidance_backend.py`, `test_brfss_explorer_frontend.py` |
| CSRF (`_csrf_nonce`, `X-CSRF-Token`), `16 KB` limit, `X-Internal-Auth` | Security middleware & `403`/`413`/`503` handling | `test_backend_foundation.py` |
| Existing `data-i18n*` keys & Phase 9 Step 2/2A/9D accuracy wording | All `270` keys and privacy/disclaimer/banner accuracy | `test_multilingual_19_explorer_keys_and_full_parity` + new parity tests |

---

## 15. Security & Privacy Considerations

- **No Sensitive Caching:** Service worker and browser `localStorage`/`sessionStorage` must never store questionnaire answers, BRFSS scores, unconsented AI chats, or location coordinates.
- **API Key & Token Hygiene:** Any future LLM or Maps API keys must stay strictly server-side in environment variables (never in client JS or logs), with rate limiting and strict input/output sanitization.
- **Auth & Session Safety:** `SESSION_COOKIE_HTTPONLY = True`, `SameSite = Lax`, `SESSION_COOKIE_SECURE = True` in production, CSRF on all state-changing routes including `/auth/*` and `/api/ai-assistant`.

---

## 16. Phase 10B–10G Implementation Roadmap

| Phase | Scope | Dependencies | Key Acceptance Criteria |
|---|---|---|---|
| **10B** | Design tokens (`style.css`), Lucide SVG system, 3-zone `base.html` shell, Home redesign, Auth UI & Guest flow | Phase 10A approval; Auth DB decision | Light design system active; all `44`+`13` existing tests pass; guest access works; responsive `390px`–`1366px`. |
| **10C** | NHIS & BRFSS Research Explorer dashboard redesign (charts, KPI cards, interactive score gauge) | Phase 10B | Zero changes to model/preprocessor/API contract; all BRFSS explorer JS & integration tests pass. |
| **10D** | AI Health Assistant dark UI (`/ai-assistant` + floating widget) + RAG/LLM backend & safety guardrails | Phase 10B; LLM provider approval | Dark workspace isolated to AI; safety/no-prescription guardrails verified; opt-in history only. |
| **10E** | Pharmacy discovery & map integration (location opt-in + manual PIN/area search) | Phase 10D; Map provider approval | Map + list render cleanly; no stock guarantees; no medicine prescribing. |
| **10F** | Screening Guidance UI polish, `ta`/`te`/`hi` translation expansion, accessibility & PWA (`manifest` + `sw.js`) | Phase 10B–10E | `0` i18n parity gaps; PWA installable; `NetworkOnly` verified for all `/api/*` routes. |
| **10G** | Full regression, security, accessibility, live browser DevTools storage, and release-readiness audit | Phase 10F | Live Chrome/Edge DevTools storage + viewport + keyboard audit `PASS`; all suites `PASS`. |

---

## 17. Risks, Unresolved Decisions & Dependencies (`[DECISION REQUIRED]`)

1. **Commercial Brand Clearance:** *"HealthBridge"* is provisional and requires trademark/domain clearance if deployed commercially.
2. **AI Provider Selection & Privacy Review:** Choose between Hosted LLM + RAG vs. Local LLM, and complete a **provider-specific privacy and contractual review** before sending any user queries externally.
3. **Map Provider Selection:** Choose between OpenStreetMap/Leaflet (free, variable Indian POI coverage) vs. Google Maps Platform (better POI data, requires billing/API key).
4. **Auth Storage & Password-Hashing Approval:** Confirm SQLite vs. PostgreSQL and password-hashing library (`argon2-cffi` vs. Werkzeug default `scrypt`/`pbkdf2`) for Phase 10B.
5. **Open Phase 9 Gates:** Live browser DevTools storage audit, human `ta`/`te`/`hi` translation review, and production HTTPS/proxy-log audit remain open.

---

## 18. Acceptance Criteria for Phase 10A

- [x] Complete read-only audit of actual codebase (`app.py`, `config.py`, `launch_dev.py`, `templates/`, `static/`, `services/`, `tests/`).
- [x] Clear separation of `[EXISTING — VERIFIED]`, `[PROPOSED DESIGN]`, `[PROPOSED FUTURE FUNCTIONALITY]`, and `[DECISION REQUIRED]`.
- [x] Hybrid visual system, unified rounded-line icon system, corner-radius/spacing/shadow/animation tokens, and 3-tier navigation defined.
- [x] AI Assistant, Guest-first Auth, Pharmacy Discovery, Multilingual, PWA, Security, and Phase 10B–10G roadmap documented.
- [x] Zero source files, templates, CSS, JS, i18n JSONs, models, datasets, or tests modified.

---

**Final Phase 10A Status:** **PASS**
**Report Status:** **Pending Independent Review**

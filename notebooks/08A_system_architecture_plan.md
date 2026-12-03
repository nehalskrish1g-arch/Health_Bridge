# Phase 8A — Step 1: Complete System Architecture Plan

**Project Title:** Multilingual Deep Learning-Based Multi-Cancer Health Awareness and Colorectal Guidance System
**Phase:** Phase 8A — System Architecture Planning
**Document:** `notebooks/08A_system_architecture_plan.md`
**Status:** Revised for Final Independent Review (Planning Only — No Application Code Implemented)
**Date:** November 2026

---

> **Verification & Scope Notice:** This document strictly distinguishes **verified project facts** (inspected directly from existing scripts, configurations, and approved Phase 6–7 reports) from **proposed architectural design decisions** for Phase 8 implementation. No datasets, splits, or model artifacts were modified, and no held-out test records were accessed.

---

## 1. Project Overview

The **Multilingual Deep Learning-Based Multi-Cancer Health Awareness and Colorectal Guidance System** is an educational and public health awareness web application built around two U.S. national health survey modeling studies and an independent rule-based colorectal cancer (CRC) screening-awareness guide:

1. **NHIS 2024 Research & Aggregate Findings (Historical Cancer History):** Presents verified aggregate dataset findings, Phase 7 validation and held-out test evaluation metrics, feature-importance/coefficient insights, and methodological limitations for the `CANCER_HISTORY` classification study. The public application **does not** collect visitor age, sex, diabetes, BMI, or smoking data to run individual NHIS model predictions or display personal cancer-history classifications or risk percentages.
2. **BRFSS 2024 Research & Aggregate Findings (CRC Screening Adherence):** Presents verified aggregate dataset findings, Phase 7 validation and held-out test evaluation metrics, feature-importance insights, and methodological limitations for the `CRC_SCREENING_UPTODATE` (`_CRCREC3`) screening-adherence study (adults aged 45–75). The public application **does not** collect visitor health profiles to run individual BRFSS model predictions or imply a visitor's screening status from ML outputs.
3. **Independent Rule-Based Colorectal Screening-Awareness Guidance:** A separate, transparent, rule-based educational questionnaire (completely independent of both ML models) that asks general screening-history and risk-context questions to provide non-diagnostic screening-awareness information and encourage clinician-directed care.

### Model & Algorithm Clarification
While the approved project title uses the phrase *"Deep Learning-Based"*, the actual audited and selected models from Phase 7 are **classical tabular machine learning algorithms**, not deep-learning models:
- **Balanced Logistic Regression** — **Primary** model for both NHIS and BRFSS (linear log-odds classifier; not a deep-learning algorithm).
- **Balanced Random Forest** — **Secondary** model for both NHIS and BRFSS (decision-tree ensemble classifier; not a deep-learning algorithm).
- **Scikit-learn `MLPClassifier`** — **Interim benchmark** evaluated during Phase 7A/7B (a shallow multi-layer perceptron baseline that was not selected for primary or secondary use; `TensorFlow` is not installed in `.venv` and is noted only as a deferred consideration in `requirements.txt`).

---

## 2. Architecture Objectives

1. **Zero Public Individual-Profile ML Inference:** Do not collect visitor demographic/lifestyle features for submission to NHIS or BRFSS ML models, do not run visitor profiles through either model, and do not display individual predictions, classifications, or probabilities.
2. **Evidence-Based Public Research Presentation:** Communicate NHIS and BRFSS findings transparently using audited Phase 7 aggregate metrics, feature-importance findings, target definitions, and limitations.
3. **Controlled Internal Model Verification Only:** Preserve existing `.joblib` artifacts and preprocessing schemas; restrict any programmatic single-record inference strictly to internal developer/automated verification using synthetic fixtures, never exposed as a public web feature.
4. **Independent Rule-Based Screening Awareness:** Deliver an accessible, transparent colorectal screening-awareness questionnaire with explicit high-risk/symptomatic clinician-referral boundaries, pending authoritative guideline verification prior to Phase 8G implementation.
5. **Rigorous Security & Privacy-by-Design:** Implement properly session-bound CSRF tokens, fail-fast production secret management, secure production cookie/HTTPS policies, sanitized application logging, and transparent disclosure of hosting-provider/proxy access logs.
6. **Maintainable Multilingual Delivery:** Support **English, Tamil, Telugu, and Hindi** via static, human-reviewable JSON translation files without runtime machine translation.

---

## 3. Verified Existing Assets

All facts below were verified directly from the project workspace:

### 3.1 Python Runtime & Installed Packages (`.venv`)
Verified via `.\.venv\Scripts\python.exe -m pip list`:
- **Web Framework:** `Flask 3.1.3`, `Jinja2 3.1.6`, `Werkzeug 3.1.9`, `itsdangerous 2.2.0`, `click 8.5.1`, `blinker 1.9.0`
- **ML & Data Stack:** `scikit-learn 1.9.1`, `joblib 1.6.0`, `pandas 3.1.1`, `numpy 2.5.5`, `scipy 1.18.1`
- **Visualization (offline analysis):** `matplotlib 3.11.2`, `seaborn 0.13.2`, `pillow 13.0.0`
- **Existing `requirements.txt`:** Lists `pandas>=3.1.1`, `numpy>=2.5.5`, `matplotlib>=3.1.2`, `seaborn>=0.13.2`, `scikit-learn>=1.9.1`, `Flask>=3.1.3`, and comment `# TensorFlow will be decided and installed in a later phase`. *(Note: `joblib` and `itsdangerous` should be explicitly pinned in `requirements.txt` during Phase 8).*

### 3.2 Existing Skeleton & Project Directories
- `app.py` (currently empty placeholder, 0 bytes)
- `README.md` (currently empty placeholder, 0 bytes)
- `templates/` (exists, currently empty)
- `static/` (exists with empty `css/`, `images/`, `js/` subdirectories)
- `notebooks/` (contains all Phase 1–7E scripts and approved reports)

### 3.3 Verified Model, Preprocessing & Evaluation Artifacts
| Domain | Asset Type | Verified Workspace Path | Verified Details |
| :--- | :--- | :--- | :--- |
| **NHIS** | Primary Model | `model/NHIS/logistic_regression_balanced.joblib` | 1,343 bytes; `LogisticRegression(solver='lbfgs', max_iter=1000, class_weight='balanced', random_state=42)` |
| **NHIS** | Secondary Model | `model/NHIS/random_forest_balanced.joblib` | ~5.22 MB; `RandomForestClassifier(n_estimators=100, max_depth=10, min_samples_leaf=5, class_weight='balanced', random_state=42)` |
| **NHIS** | Config & Metrics | `model/NHIS/model_configs.json`, `nhis_final_test_metrics.csv`, `model/NHIS/plots/` | Audited in Phases 7A, 7D, 7E |
| **NHIS** | Preprocessor | *None serialized* | Deterministic schema in `notebooks/03_nhis_preprocessing.py` (mean `53.30554794`, scale `18.64632794`) |
| **BRFSS** | Primary Model | `model/BRFSS/logistic_regression_balanced.joblib` | 1,407 bytes; `LogisticRegression(solver='lbfgs', max_iter=1000, class_weight='balanced', random_state=42)` |
| **BRFSS** | Secondary Model | `model/BRFSS/random_forest_balanced.joblib` | ~11.71 MB; `RandomForestClassifier(n_estimators=100, max_depth=10, min_samples_leaf=5, class_weight='balanced', random_state=42)` |
| **BRFSS** | Serialized Preprocessor | `datasets/BRFSS/processed/brfss_preprocessor.joblib` | Fitted `ColumnTransformer` from `notebooks/05_brfss_preprocessing.py` |
| **BRFSS** | Config & Metrics | `model/BRFSS/model_configs.json`, `brfss_final_test_metrics.csv`, `model/BRFSS/plots/` | Audited in Phases 7B, 7D, 7E |

---

## 4. Overall System Architecture (Proposed Design)

The system uses a **modular monolithic Flask architecture** structured around public educational presentation and a single independent rule-based awareness questionnaire:

1. **Presentation Layer (Frontend — Jinja2 Templates + Vanilla CSS/JS):**
   - Responsive HTML5/CSS3 templates rendered server-side by Flask/Jinja2.
   - Public pages:
     - **Home & Project Overview** (explaining the 3 sections clearly)
     - **NHIS 2024 Research & Aggregate Findings** (read-only educational view)
     - **BRFSS 2024 Research & Aggregate Findings** (read-only educational view)
     - **Colorectal Screening-Awareness Guide** (independent rule-based questionnaire)
     - **Privacy Notice & Medical Disclaimer**
2. **Web, Security & Routing Layer (Backend — Flask):**
   - Handles GET/POST routes, language selection (`en`, `ta`, `te`, `hi`), session-bound `itsdangerous` CSRF validation on POST requests, and sanitized error handling.
3. **Static Research Summary & Artifact Service:**
   - Serves audited Phase 7 aggregate metrics (from `nhis_final_test_metrics.csv`, `brfss_final_test_metrics.csv`, and Phase 7A/7B/7D reports) and feature-importance findings for the public NHIS and BRFSS pages—without executing live visitor inference.
4. **Internal-Only Model Verification Modules (Not Publicly Exposed):**
   - `NHISPreprocessor` and `BRFSSPreprocessor` wrappers plus `model_registry.py` remain strictly internal developer/test-suite components for verifying artifact loadability and schema parity using **synthetic fixtures** during Phase 8E/8F. They are **never** bound to public HTTP routes.
5. **Independent Rule-Based Screening-Awareness Layer:**
   - Deterministic, transparent rule engine (`services/screening_guidance_service.py`) operating solely on visitor screening-history and risk-exclusion answers, completely independent of ML models and gated by authoritative guideline verification prior to Phase 8G.
6. **Multilingual Content & Safety Layer:**
   - Loads static JSON translation files (`en`, `ta`, `te`, `hi`) at startup and enforces prominent non-diagnostic disclaimers across all pages.

---

## 5. Mermaid Architecture Diagram

```mermaid
flowchart TB
    User["Public Visitor (Desktop / Mobile Browser)"] -->|"HTTPS / HTTP (lang=en|ta|te|hi)"| FlaskApp["Flask Web Application (app.py)"]

    subgraph Frontend ["Public Presentation Layer (Jinja2 + Static CSS/JS)"]
        Home["Home Page\n(Overview of 3 Distinct Sections)"]
        NHISResearch["1. NHIS 2024 Research Page\n(Aggregate Findings, Phase 7 Metrics & Limits)\n[NO Visitor Profile Inference]"]
        BRFSSResearch["2. BRFSS 2024 Research Page\n(Aggregate Findings, Phase 7 Metrics & Limits)\n[NO Visitor Profile Inference]"]
        GuideForm["3. Independent CRC Screening-Awareness\nQuestionnaire (Rule-Based)"]
        SafetyPages["Privacy Notice & Medical Disclaimer"]
    end

    FlaskApp --> Frontend

    subgraph PublicServices ["Public Backend Services"]
        ResearchSvc["Audited Phase 7 Metrics &\nFeature-Importance Summary Service"]
        CSRFCheck["Session-Bound CSRF Validator\n(itsdangerous + Session Nonce)"]
        GuideVal["Screening-History Input Validator"]
        RuleEngine["Rule-Based Screening-Awareness Engine\n(Provisional Intervals — Pending\nAuthoritative Guideline Verification)"]
        I18n["Static Translation Store\n(en.json, ta.json, te.json, hi.json)"]
        Logger["Sanitized App Logger\n(No Health Inputs / No Tokens / No Cookies)"]
    end

    NHISResearch -->|"GET"| ResearchSvc
    BRFSSResearch -->|"GET"| ResearchSvc
    GuideForm -->|"POST + CSRF Token"| CSRFCheck --> GuideVal --> RuleEngine
    FlaskApp --> I18n
    FlaskApp --> Logger

    subgraph InternalOnly ["Internal Developer Verification Only (NOT Exposed to Public Routes)"]
        SynthFix["Synthetic Test Fixtures"]
        PrepWrappers["NHIS (9-col) & BRFSS (13-col)\nPreprocessor Wrappers"]
        ModelArtifacts["Preserved .joblib Artifacts\n(NHIS & BRFSS Balanced LR / RF)"]
        SynthFix --> PrepWrappers --> ModelArtifacts
    end
```

---

## 6. User-to-Output Data-Flow Diagram

```mermaid
sequenceDiagram
    autonumber
    actor U as Public Visitor
    participant UI as Web Browser
    participant Flask as Flask Route + Session/CSRF Layer
    participant Res as Audited Research Summary Service
    participant Rule as Independent Rule-Based Guidance Engine
    participant I18n as Static i18n & Disclaimer Service

    U->>UI: Selects language (en/ta/te/hi) & navigates site

    alt Path A: NHIS or BRFSS Research Pages (Read-Only)
        U->>Flask: GET /nhis-research or GET /brfss-research
        Flask->>Res: Fetch aggregate Phase 7 metrics, feature importance & limitations
        Res-->>Flask: Verified aggregate research data (zero ML inference)
        Flask->>I18n: Localize text & non-diagnostic disclaimers
        I18n-->>U: Render Research Findings Page (No visitor health form)
    else Path B: Independent CRC Screening-Awareness Questionnaire
        U->>Flask: GET /screening-guidance (receives session nonce + signed CSRF token)
        U->>Flask: POST screening history & risk-context answers + CSRF token
        Flask->>Flask: Verify signature, expiration & session nonce match
        alt High-Risk / Symptomatic / Uncertain Case
            Flask->>Rule: Flag exclusion condition (prior CRC, polyps, IBD, family history, symptoms)
            Rule-->>Flask: Clinician-directed guidance notice (no average-risk rule applied)
        else Average-Risk Educational Context
            Flask->>Rule: Evaluate transparent provisional screening-awareness rules
            Rule-->>Flask: General educational awareness & clinician discussion prompt
        end
        Flask->>I18n: Localize guidance & medical disclaimer
        I18n-->>U: Render Screening-Awareness Guidance View
        Note over Flask,Rule: Health answers discarded after response; excluded from logs
    end
```

---

## 7. NHIS Workflow (Public Research Presentation & Internal Verification)

### 7.1 Public-Facing Design (No Visitor Inference)
- **Verified Target Studied:** `CANCER_HISTORY` (derived from `CANEV_A` in NHIS 2024: self-reported history of having been told by a doctor that the respondent had cancer).
- **Public Behavior:** The public NHIS page (`/nhis-research`) **does not** collect visitor age, sex, diabetes, BMI, or smoking inputs and **does not** run live model inference. Instead, it presents:
  - Plain-language explanation of the NHIS 2024 dataset ($N = 31,260$ complete cases; $13.63\%$ positive prevalence in test cohort $N = 4,689$) and target definition.
  - Audited Phase 7A/7D/7E aggregate metrics for **Balanced Logistic Regression** (Primary: Test ROC-AUC `0.7657`, Recall `0.7887`, Specificity `0.6432`) and **Balanced Random Forest** (Secondary: Test ROC-AUC `0.7630`, Recall `0.7966`, Specificity `0.6215`).
  - Feature-importance and directional association insights (e.g., age and smoking history associations) framed strictly as non-causal survey patterns.
  - Explicit limitations: unweighted complete-case modeling, all-cancer-types-combined historical target, uncalibrated scores, and inability of population patterns to assess an individual's health.

### 7.2 Internal Technical Verification Schema (Synthetic Fixtures Only)
Preserved strictly for internal developer verification during Phase 8E (never exposed publicly):
- **Verified Exact 9-Feature Order:** `["AGE_SCALED", "SEX_FEMALE", "DIABETES", "BMI_UNDERWEIGHT", "BMI_OVERWEIGHT", "BMI_OBESE", "SMK_CURRENT_EVERYDAY", "SMK_CURRENT_SOMEDAY", "SMK_FORMER"]`.
- **Verified Scaling Constants (`notebooks/03_nhis_preprocessing.py`):** `AGE_SCALED = (age - 53.30554794) / 18.64632794` for valid `AGEP_A` in `18–85`.
- **Verified Encodings:** `SEX_A` (`1`=Male ref, `2`=Female), `DIBEV_A` (`1`=Yes, `2`=No), `BMICAT_A` (`1`=Underweight, `2`=Normal ref, `3`=Overweight, `4`=Obese), `SMKCIGST_A` (`1`=Everyday, `2`=Someday, `3`=Former, `4`=Never ref).

---

## 8. BRFSS Workflow & Independent Screening-Awareness Guidance

### 8.1 Public-Facing BRFSS Research Page (No Visitor Inference)
- **Verified Target Studied:** `CRC_SCREENING_UPTODATE` (`_CRCREC3` in BRFSS 2024: Class 1 = up-to-date with recommended CRC screening; Class 0 = not up-to-date; eligible age group 45–75).
- **Public Behavior:** The public BRFSS page (`/brfss-research`) **does not** collect visitor health inputs or run live model inference. Instead, it presents:
  - Plain-language explanation of the BRFSS 2024 cohort ($N = 211,169$ complete cases; $73.97\%$ up-to-date prevalence in test cohort $N = 31,676$).
  - Audited Phase 7B/7D/7E aggregate metrics for **Balanced Logistic Regression** (Primary: Test ROC-AUC `0.6877`, Class 0 Specificity `0.6246`, Class 1 Recall `0.6474`) and **Balanced Random Forest** (Secondary: Test ROC-AUC `0.6895`, Class 0 Specificity `0.5478`, Class 1 Recall `0.7317`).
  - Feature-importance findings and explicit limitations (demographic/lifestyle predictors cannot determine whether a specific person has actually been screened; cross-sectional unweighted data; non-diagnostic).

### 8.2 Internal Technical Verification Schema (Synthetic Fixtures Only)
Preserved strictly for internal developer verification during Phase 8F (never exposed publicly):
- **Raw 6-Column DataFrame:** `["_AGE80", "_SEX", "_BMI5CAT", "_SMOKER3", "DIABETES", "EXERCISE"]` (`_AGE80` in `45–75`).
- **Preprocessor Wrapper:** Passes raw DataFrame to `datasets/BRFSS/processed/brfss_preprocessor.joblib` and wraps the `(1, 13)` output in a `pandas.DataFrame` with exact columns: `["AGE_SCALED", "SEX_MALE", "SEX_FEMALE", "BMI_UNDERWEIGHT", "BMI_NORMAL", "BMI_OVERWEIGHT", "BMI_OBESE", "SMK_EVERYDAY", "SMK_SOMEDAY", "SMK_FORMER", "SMK_NEVER", "DIABETES", "EXERCISE"]`.

### 8.3 Independent Rule-Based Colorectal Screening-Awareness Guidance
- **Complete Independence:** Has zero dependency on BRFSS or NHIS ML models.
- **High-Risk & Symptomatic Screening Boundary:** Before applying any general average-risk awareness logic, the questionnaire must explicitly screen for conditions requiring **clinician-directed guidance** rather than average-risk rules:
  - **Previous colorectal cancer**
  - **Previous colorectal polyps**
  - **Inflammatory bowel disease (IBD)** (e.g., ulcerative colitis or Crohn's disease)
  - **Relevant family history** of colorectal cancer or advanced polyps
  - **Current gastrointestinal symptoms** (e.g., rectal bleeding, unexplained weight loss, persistent bowel habit changes)
  - For any **excluded, high-risk, symptomatic, or uncertain case**, the system **must not** provide a definitive screening recommendation or interval; instead, it must direct the visitor to consult a qualified healthcare professional for individualized evaluation.
- **Average-Risk Provisional Information:** For visitors indicating no excluded/high-risk/symptomatic factors, the questionnaire collects screening history (whether ever screened, test type, and approximate year/date). **All test-specific screening intervals are marked as provisional until verified against current authoritative guidelines (e.g., USPSTF / CDC) and documented prior to Phase 8G implementation.**

---

## 9. BMI Reference Definitions (No Public ML Collection)

Because the public application **does not** run individual visitor profiles through the NHIS or BRFSS ML models, **no visitor BMI inputs are collected for public ML inference**.

For accurate documentation on the research pages and for internal synthetic-fixture verification (Phases 8E/8F), the exact CDC adult BMI category thresholds verified in `notebooks/04_nhis_preprocessing_report.md` (line 38) and `notebooks/05_brfss_preprocessing_report.md` (lines 120–123) are:
- `1 = Underweight`: $\text{BMI} < 18.5$
- `2 = Normal / Healthy weight`: $18.5 \le \text{BMI} < 25.0$
- `3 = Overweight`: $25.0 \le \text{BMI} < 30.0$
- `4 = Obese`: $\text{BMI} \ge 30.0$

---

## 10. Frontend Architecture (Proposed Design)

- **Responsive & Accessible UI:** Mobile-first CSS (`static/css/style.css`) with semantic HTML5 landmarks, keyboard accessibility, and readable typography across Latin, Tamil, Telugu, and Devanagari (Hindi) scripts.
- **Clear Navigation & Pages:**
  1. **Home (`/`):** Explains the project's educational scope and clearly distinguishes the NHIS Research page, BRFSS Research page, and independent Rule-Based Screening-Awareness Guide.
  2. **NHIS 2024 Research (`/nhis-research`):** Read-only aggregate findings, Phase 7 metrics, feature importance, and limitations.
  3. **BRFSS 2024 Research (`/brfss-research`):** Read-only aggregate findings, Phase 7 metrics, feature importance, and limitations.
  4. **Colorectal Screening-Awareness Guide (`/screening-guidance`):** Independent rule-based questionnaire with high-risk/symptomatic triage notice and provisional guideline disclaimers.
  5. **Privacy Notice (`/privacy`) & Medical Disclaimer (`/disclaimer`):** Accessible from global footer.
  6. **Language Selector:** Persistent selector for English, Tamil, Telugu, and Hindi.

---

## 11. Multilingual Architecture (Proposed Design)

- **Supported Languages:** English (`en`), Tamil (`ta`), Telugu (`te`), Hindi (`hi`).
- **Strategy:** Static JSON translation files (`translations/{en,ta,te,hi}.json`) covering all UI labels, research summaries, validation messages, screening-awareness guidance, privacy notices, and medical disclaimers.
- **Safeguards:** Zero runtime machine translation of medical/awareness text; automated key-parity tests across all 4 JSON files; mandatory bilingual human review before release.

---

## 12. Backend Architecture (Proposed Design)

Built on the verified **Flask 3.1.3** + **Jinja2 3.1.6** + **itsdangerous 2.2.0** stack:

- **Entry Point (`app.py`):** `create_app()` factory loading `config.py`, translation JSONs, and audited Phase 7 aggregate research summaries.
- **Public Routes:** `GET /`, `GET /nhis-research`, `GET /brfss-research`, `GET/POST /screening-guidance`, `GET /set-language/<lang_code>`, `GET /privacy`, `GET /disclaimer`, `GET /health`.
- **Internal Verification Isolation:** `model_registry.py`, `nhis_preprocessor.py`, and `brfss_preprocessor.py` are imported only by internal test suites (`tests/`) during Phases 8E/8F and are never wired to public Flask routes.
- **Error Handling:** Custom handlers (`400`, `403`, `404`, `405`, `500`) returning localized error views without stack traces or internal paths.

---

## 13. Privacy & Security Architecture (Refined)

1. **Zero Application Storage of Health Inputs:** Answers submitted to `/screening-guidance` exist solely in transient request memory and are discarded after rendering the response. No database is used.
2. **Application Logging vs. Hosting-Provider / Proxy Logging:**
   - **Application Logging:** Records only sanitized operational metadata (timestamp, route path, HTTP status code, error class). Health inputs, guidance outputs, CSRF tokens, session cookies, and secret values are **strictly excluded** from application logs.
   - **Hosting-Provider & Reverse-Proxy Logging:** Standard web servers, reverse proxies, and cloud platforms typically log client IP addresses in HTTP access logs by default. The privacy notice must **not** claim zero IP-address retention unless the deployment environment is explicitly configured and verified to disable or anonymize proxy access logs.
3. **Session-Bound CSRF Protection (`itsdangerous.URLSafeTimedSerializer`):**
   - Signing alone does **not** make a CSRF token session-bound. The application must implement full session-nonce binding:
     1. Generate a cryptographically random session nonce (e.g., `secrets.token_urlsafe(32)`).
     2. Store the nonce inside the Flask `session`.
     3. Generate a signed CSRF token containing that session nonce via `URLSafeTimedSerializer`.
     4. On every state-changing POST request, validate the token's cryptographic signature, expiration (`max_age`), and exact equality between the token's embedded nonce and the `session` nonce.
     5. Reject missing, expired, invalid, or mismatched tokens with HTTP `403`.
4. **Production Cookie, HTTPS & Secret Key Requirements:**
   - **Production Secret Key:** Require `FLASK_SECRET_KEY` via environment variable and **fail fast at startup** if unset in production—never use a predictable or hardcoded production secret.
   - **Session Cookies in Production:** Enforce `SESSION_COOKIE_SECURE=True`, `SESSION_COOKIE_HTTPONLY=True`, and `SESSION_COOKIE_SAMESITE="Lax"` (or `"Strict"`).
   - **HTTPS:** Require HTTPS in production deployments.
   - **Zero Sensitive Logging:** Never log CSRF tokens, session cookies, or secret keys.

---

## 14. Deployment Approach

- **Dataset Exclusion:** Never publish or upload original survey datasets (`adult24.csv`, `LLCP2024.XPT`) or processed CSV splits (`*.csv`).
- **Artifact Handling:** Preserve existing `model/` and `datasets/BRFSS/processed/brfss_preprocessor.joblib` unchanged. Public deployment only needs aggregate Phase 7 summary data (plus preserved `.joblib` artifacts if internal smoke checks are included in CI).
- **Environment & Server:** Pin `Flask==3.1.3`, `itsdangerous==2.2.0`, `scikit-learn==1.9.1`, `joblib==1.6.0` in `requirements.txt`. Use a production WSGI server (`waitress` or `gunicorn`) behind HTTPS in hosted environments.

---

## 15. Proposed Project Folder Structure

```text
Colorectal_Cancer_Project/
├── app.py                              # [NEW Phase 8D] Flask app factory & public routes
├── config.py                           # [NEW Phase 8D] Env config, cookie flags & secret check
├── requirements.txt                    # [UPDATE Phase 8D] Pin Flask, itsdangerous, joblib, sklearn
├── README.md                           # [UPDATE Phase 8H] Documentation
├── .gitignore                          # [EXISTING] Exclude .venv, raw/processed CSVs, .env
│
├── services/                           # [NEW Phases 8C–8G]
│   ├── __init__.py
│   ├── csrf_service.py                 # Session-nonce-bound itsdangerous CSRF helper (Phase 8D)
│   ├── i18n_service.py                 # Static JSON translation loader (Phase 8C/8D)
│   ├── research_summary_service.py     # Audited Phase 7 aggregate metrics loader (Phase 8E/8F)
│   ├── screening_guidance_service.py   # Independent rule-based guidance engine (Phase 8G)
│   ├── model_registry.py               # [INTERNAL TEST ONLY] Preserved .joblib loader (Phase 8E/8F)
│   ├── nhis_preprocessor.py            # [INTERNAL TEST ONLY] 9-col NHIS schema verifier (Phase 8E)
│   └── brfss_preprocessor.py           # [INTERNAL TEST ONLY] 13-col BRFSS wrapper verifier (Phase 8F)
│
├── translations/                       # [NEW Phase 8C]
│   ├── en.json
│   ├── ta.json
│   ├── te.json
│   └── hi.json
│
├── templates/                          # [NEW Phase 8B]
│   ├── base.html
│   ├── index.html
│   ├── nhis_research.html
│   ├── brfss_research.html
│   ├── screening_guidance.html
│   ├── guidance_result.html
│   ├── privacy.html
│   ├── disclaimer.html
│   └── error.html
│
├── static/                             # [EXISTING dirs, NEW assets Phase 8B]
│   ├── css/style.css
│   └── js/main.js
│
├── tests/                              # [NEW Phases 8E–9]
│   ├── test_csrf_and_routes.py
│   ├── test_translations.py
│   ├── test_nhis_internal_synthetic.py
│   ├── test_brfss_internal_synthetic.py
│   └── test_screening_guidance.py
│
├── model/                              # [EXISTING — UNCHANGED]
└── datasets/                           # [EXISTING — UNCHANGED]
```

---

## 16. Dependencies & Implementation Considerations

- Core dependencies (`Flask 3.1.3`, `itsdangerous 2.2.0`, `scikit-learn 1.9.1`, `joblib 1.6.0`, `pandas 3.1.1`, `numpy 2.5.5`) are already installed in `.venv`.
- No new packages are required for Phase 8A–8H core functionality; production WSGI (`waitress` or `gunicorn`) will be evaluated in Phase 9.

---

## 17. Known Limitations & Unresolved Decisions

### Scientific & Modeling Limitations (Verified)
1. **Classical Tabular Models:** Approved models are Balanced Logistic Regression (primary) and Balanced Random Forest (secondary), not deep-learning models.
2. **Unweighted Cross-Sectional Survey Data:** Phase 7 metrics reflect unweighted complete-case survey subsets and cannot establish causality or national population-weighted prevalence.

### Unresolved Decisions (To Finalize Before Implementation)
1. **Authoritative CRC Screening Guideline Verification (Required before Phase 8G):** Exact test-specific intervals (provisional until verified against current USPSTF / CDC guidance), age boundary handling (e.g., 45–75 vs. 76–85), and exact wording for high-risk/symptomatic clinician-directed exclusions (prior CRC, prior polyps, IBD, relevant family history, symptoms).
2. **Bilingual Human Review Sign-Off (Required in Phase 8C):** Finalize human review workflow for Tamil, Telugu, and Hindi translations.
3. **Production Hosting, WSGI & Proxy Logging (Required before Phase 9):** Select WSGI server (`waitress` vs. `gunicorn`) and confirm whether hosting/proxy access logs anonymize client IPs so the privacy notice accurately reflects infrastructure behavior.

---

## 18. Established Phase 8 & Phase 9 Roadmap

Consistent with the established project plan:

- **Phase 8A — System Architecture Planning (Current):** Complete system architecture design, security/privacy specification, and workflow boundaries (`notebooks/08A_system_architecture_plan.md`).
- **Phase 8B — Frontend Development:** Responsive, accessible Jinja2 templates (`base.html`, `index.html`, research pages, screening-guidance form, privacy/disclaimer views) and `static/css/style.css`.
- **Phase 8C — Multilingual Implementation:** Structured `translations/{en,ta,te,hi}.json`, language-switching UX, key-parity checks, and bilingual human review.
- **Phase 8D — Backend Development:** Flask `app.py` factory, `config.py`, session-nonce-bound `itsdangerous` CSRF protection, secure cookie/HTTPS config, and sanitized logging.
- **Phase 8E — NHIS Model Integration:** Integrate audited Phase 7 NHIS aggregate research findings/metrics into the public research view, plus internal-only synthetic-fixture verification of `model/NHIS/` artifacts.
- **Phase 8F — BRFSS Model Integration:** Integrate audited Phase 7 BRFSS aggregate research findings/metrics into the public research view, plus internal-only synthetic-fixture verification of `brfss_preprocessor.joblib` and `model/BRFSS/` artifacts.
- **Phase 8G — Health-Awareness Guidance Integration:** Authoritative verification of screening guidelines and implementation of the independent rule-based colorectal screening-awareness engine (including high-risk/symptomatic clinician-directed exclusions).
- **Phase 8H — Complete Application Integration:** End-to-end wiring of all multilingual views, research summaries, and independent guidance workflows.
- **Phase 9 — Testing, Security, Deployment Preparation, Deployment & Live Verification:** Comprehensive unit/integration/security testing, WSGI setup, hosting configuration, deployment, and live verification.

---

## 19. Final Architecture Readiness Checklist

| Item | Status | Notes |
| :--- | :---: | :--- |
| Public individual-profile ML inference removed | **Complete** | Public NHIS & BRFSS pages present aggregate Phase 7 findings only |
| Internal verification restricted to synthetic fixtures | **Complete** | Preserved `.joblib` artifacts never exposed on public routes |
| Session-nonce-bound `itsdangerous` CSRF & prod security specified | **Complete** | Nonce binding, `Secure`/`HttpOnly`/`SameSite`, HTTPS, no secret/token logging |
| Independent rule-based screening guidance & exclusions defined | **Complete** | Provisional intervals; prior CRC/polyps/IBD/family history excluded to clinician care |
| Established Phase 8A–8H + Phase 9 roadmap restored | **Complete** | All phases preserved in order |
| Updated Mermaid architecture & sequence diagrams included | **Complete** | Sections 5 & 6 |
| Application code, model edits, and package installs deferred | **Compliant** | Only `08A_system_architecture_plan.md` modified |

# Phase 7G — Step 1: BRFSS Deep Learning Safe Live-Workflow Architecture Design

**Project:** Multilingual Deep Learning-Based Multi-Cancer Health Awareness and Colorectal Guidance System
**Phase:** Phase 7G — Step 1 (Design-Only Architecture Specification)
**Selected Model:** `model/BRFSS_DL/selected_mlp_model.keras` (`mlp_class_weighted`, `3,521` params, threshold `0.50`)
**Target:** `CRC_SCREENING_UPTODATE` (`1 = Up-to-Date`, `0 = Not Up-to-Date`)
**Readiness Decision for Phase 8E:** **CONDITIONAL PASS** (Architecture designed; ready for Phase 8E / subsequent integration planning once implementation prerequisites are satisfied)

---

## 1. Existing Architecture Summary

- **Web Application (`.venv`):** Flask `3.1.3` (`app.py`, `config.py`, `services/csrf_service.py`, `services/screening_guidance_service.py`) serving 6 public routes (`/`, `/nhis-research`, `/brfss-research`, `/screening-guidance`, `/privacy`, `/disclaimer`), static JSON i18n (`en`, `ta`, `te`, `hi`), and `POST /api/screening-guidance` with session-nonce-bound CSRF, `16 KB` `MAX_CONTENT_LENGTH`, and zero persistence.
- **Deep Learning Environment (`.venv_tf`):** Isolated Python `3.12.0` environment with `TensorFlow 2.21.0`, `Keras 3.15.1`, `NumPy 2.5.5`, `pandas 3.1.1`, `scikit-learn 1.9.1`.
- **Frozen DL Model (`model/BRFSS_DL/`):** Class-weighted MLP (`Input(13) -> Dense(64,relu) -> Dropout(0.25) -> Dense(32,relu) -> Dropout(0.15) -> Dense(16,relu) -> Dense(1,sigmoid)`), held-out test `ROC-AUC = 0.6929`, `AP = 0.8433`, `Class 0 Recall (Specificity) = 0.5731`, `Class 0 Precision = 0.4126`.
- **Frozen Preprocessor:** `datasets/BRFSS/processed/brfss_preprocessor.joblib` (`ColumnTransformer` fit strictly on `brfss_X_train`).

---

## 2. Raw-to-Model Input Contract (6 Raw Inputs → 13 Model Features)

The frozen `ColumnTransformer` (`brfss_preprocessor.joblib`, verified against `notebooks/05_brfss_preprocessing.py`) requires **6 raw BRFSS-encoded inputs** and rejects missingness (training used complete-case filtering, `N = 211,169`):

| # | Raw Input | Valid Domain & Recoding Source | Preprocessing Step | Output Feature(s) (Exact Order 1–13) |
| :---: | :--- | :--- | :--- | :--- |
| 1 | `_AGE80` | Integer/float in `[45, 75]` | `StandardScaler` (`mean_ = 61.4075`, `scale_ = 8.6540`) | `AGE_SCALED` (1) |
| 2 | `_SEX` | Categorical `{1.0: Male, 2.0: Female}` | `OneHotEncoder(categories=[[1.0, 2.0]])` | `SEX_MALE` (2), `SEX_FEMALE` (3) |
| 3 | `_BMI5CAT` | Categorical `{1.0: Underweight, 2.0: Normal, 3.0: Overweight, 4.0: Obese}` | `OneHotEncoder(categories=[[1..4]])` | `BMI_UNDERWEIGHT` (4), `BMI_NORMAL` (5), `BMI_OVERWEIGHT` (6), `BMI_OBESE` (7) |
| 4 | `_SMOKER3` | Categorical `{1.0: Everyday, 2.0: Someday, 3.0: Former, 4.0: Never}` (`9.0` excluded) | `OneHotEncoder(categories=[[1..4]])` | `SMK_EVERYDAY` (8), `SMK_SOMEDAY` (9), `SMK_FORMER` (10), `SMK_NEVER` (11) |
| 5 | `DIABETES` | Binary `{0, 1}` (from `DIABETE4`: `1->1`, `2/3/4->0`; `7/9` excluded) | `passthrough` | `DIABETES` (12) |
| 6 | `EXERCISE` | Binary `{0, 1}` (from `EXERANY2`: `1->1`, `2->0`; `7/9` excluded) | `passthrough` | `EXERCISE` (13) |

**Strict Validation Requirement:** Although `OneHotEncoder` was configured with `handle_unknown="ignore"`, live API validation must **strictly reject** any missing, `NaN`, out-of-range (`_AGE80 < 45` or `> 75`), or unknown code before calling `brfss_preprocessor.transform()`, rather than silently passing all-zero one-hot vectors.
**Schema Separation:** The existing `/screening-guidance` questionnaire (`age_range`, `prior_screening`, `test_type`, `last_test_year`, `risk_context`) **cannot** supply these 6 inputs and must remain completely independent.

---

## 3. Safe Workflow Recommendation

**Recommended Role:** **Interactive Survey-Pattern Research Explorer** hosted strictly within the **BRFSS Research page (`/brfss-research`)** (or a clearly labelled research-demo panel on `/brfss-research`), using **labelled BRFSS survey-style sample profiles or hypothetical demographic/lifestyle combinations**—never as an individual health assessment or actual screening-status predictor.

- **Separation from Clinical Guidance:** `/screening-guidance` remains dedicated exclusively to Phase 8G clinical screening-awareness rules and clinician-directed risk/symptom flags, with zero coupling to `selected_mlp_model.keras`.

---

## 4. Flask / TensorFlow Execution Architecture Comparison

| Option | Design | Pros | Cons / Risks | Recommendation |
| :--- | :--- | :--- | :--- | :---: |
| **A. Dedicated Local Inference Service (`.venv_tf`)** | Flask (`.venv`) forwards validated 13-float vectors over `127.0.0.1` loopback HTTP (with shared local token + short timeout) to a separate `.venv_tf` worker holding `selected_mlp_model.keras` in memory | Preserves `.venv` purity; avoids ~10–15s TF cold-start per request; clean failure isolation (`503` if down) | Requires managing a second local process & loopback auth | **RECOMMENDED** |
| **B. Per-Request Subprocess (`.venv_tf`)** | Flask spawns `.venv_tf\Scripts\python.exe` per request | Single-server startup | ~10–15s TensorFlow import latency per request; poor UX & CPU spikes | Not recommended |
| **C. Merged Single `.venv`** | Install TensorFlow into `.venv` | Single process | Bloats Flask env; risks NumPy/sklearn drift against approved Phase 8D tests | Not recommended |

**Security, Deployment & Maintenance Implications (Option A):**
- The `.venv_tf` inference service binds strictly to `127.0.0.1` (never `0.0.0.0`), accepts only validated `float32[1, 13]` payloads, and has no database or external network access.
- Flask remains the sole public-facing HTTP server enforcing CSRF, `MAX_CONTENT_LENGTH` (`16 KB`), rate/timeout bounds, and sanitized error responses.

---

## 5. Output Interpretation & Privacy Safeguards

1. **Output Labelling:** Frame outputs strictly as *"BRFSS 2024 Survey-Pattern Research Score (Trained on Self-Reported Survey Data)"* alongside the binary pattern label (`Survey Pattern: Higher Alignment with Up-to-Date Cohort` vs. `Lower Alignment with Up-to-Date Cohort` at threshold `0.50`).
2. **Prevent Misinterpretation:** Explicitly display that the score is **not** a personal probability of cancer, **not** a verification of whether a user is screened, and **not** medical advice (citing `ROC-AUC = 0.6929` and `Class 0 Precision = 0.4126`).
3. **Clinical Separation:** Display a direct link to `/screening-guidance` and `/disclaimer` clarifying that personal screening decisions belong in clinical care, independent of this research model.
4. **Zero Persistence:** Process the 6 inputs and 13-feature vector strictly in memory; never log input values, probabilities, or cookies/storage; retain only `method`, `path`, and `status` in operational logs.
5. **Failure & Invalid Input Handling:** Return sanitized HTTP `400` (`error_key` only, no echoed values) for invalid inputs, `403` for CSRF failures, and sanitized HTTP `503` if the `.venv_tf` inference service is unreachable or times out.
6. **Multilingual Explanatory Text:** All labels, disclaimers, and error/result messages resolve via static `/static/i18n/{en,ta,te,hi}.json` keys (`message_key` / `result_key`)—language selection never alters numeric inputs or model predictions.

---

## 6. Exact Files Inspected & Created

- **Inspected (Read-Only):** `notebooks/05_brfss_preprocessing.py`, `datasets/BRFSS/processed/brfss_preprocessor.joblib`, `notebooks/07F_brfss_deep_learning_feasibility_audit.md`, `notebooks/07F_brfss_deep_learning_training_report.md`, `notebooks/07F_brfss_deep_learning_test_evaluation_report.md`, `notebooks/07F_brfss_model_selection_readiness_audit.md`, `model/BRFSS_DL/selected_model_config.json`, `app.py`, `config.py`, `services/screening_guidance_service.py`.
- **Created:** `notebooks/07G_brfss_safe_live_workflow_architecture_report.md` (this report).
- **Modified:** None.

---

## 7. Unresolved Decisions, Prerequisites & Final Readiness Decision

- **Prerequisites Before Implementation:**
  1. Approve Option A (`.venv_tf` localhost inference service) vs. alternative deployment packaging.
  2. Define the exact static i18n keys (`en`, `ta`, `te`, `hi`) for the BRFSS research explorer UI and error/disclaimer banners.
  3. Complete fluent human review of Tamil, Telugu, and Hindi safety/research-framing strings.
- **Final Readiness Decision for Phase 8E / Subsequent Integration:** **`CONDITIONAL PASS`** — Architecture and raw-to-13-feature contract are fully specified and safe to proceed once the above prerequisites are approved.

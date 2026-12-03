# Phase 7F — Step 4: BRFSS Deep Learning Model-Selection Readiness Audit

**Project:** Multilingual Deep Learning-Based Multi-Cancer Health Awareness and Colorectal Guidance System
**Phase:** Phase 7F — Step 4 (Read-Only Model-Selection & Phase 7G Readiness Audit)
**Selected Model:** `model/BRFSS_DL/selected_mlp_model.keras` (`mlp_class_weighted`)
**Target:** `CRC_SCREENING_UPTODATE` (`1 = Up-to-Date`, `0 = Not Up-to-Date`)
**Readiness Decision:** **CONDITIONAL PASS** (Ready for Phase 7G Safe Live-Workflow Design)

---

## 1. Audit Objective & Scope

This independent, read-only audit verifies the integrity, reproducibility, and integration readiness of the completed Phase 7F BRFSS 2024 TensorFlow/Keras Deep Learning workflow (Steps 1–3) before advancing to Phase 7G (safe live-workflow design).

No model retraining, weight/threshold modification, dataset/preprocessing edits, package installations, or Flask integrations were performed.

---

## 2. Exact Files Inspected

- **Phase 7F Reports & Scripts:**
  - `notebooks/07F_brfss_deep_learning_feasibility_audit.md` (Step 1)
  - `notebooks/07F_brfss_deep_learning_training_report.md` and `notebooks/07F_brfss_deep_learning_training.py` (Step 2)
  - `notebooks/07F_brfss_deep_learning_test_evaluation_report.md` and `notebooks/07F_brfss_deep_learning_test_evaluation.py` (Step 3)
- **Model & Evaluation Artifacts (`model/BRFSS_DL/`):**
  - `mlp_unweighted_best.keras`, `mlp_class_weighted_best.keras`, `selected_mlp_model.keras`
  - `model_architecture_summary.txt`, `selected_model_config.json`, `training_history.json`, `validation_metrics.csv`
  - `plots/training_curves.png`, `plots/roc_pr_curves.png`, `plots/confusion_matrices.png`
  - `test_evaluation/test_metrics.csv`, `test_evaluation/test_metrics.json`, `test_evaluation/classification_report.txt`, `test_evaluation/validation_vs_test_comparison.csv`
  - `test_evaluation/plots/test_confusion_matrix.png`, `test_evaluation/plots/test_roc_curve.png`, `test_evaluation/plots/test_pr_curve.png`
- **Preprocessing Contract:**
  - `datasets/BRFSS/processed/brfss_preprocessor.joblib`

---

## 3. Model Integrity & Reproducibility Verification (10/10 Checks Passed)

| # | Check | Observed Verification Result | Status |
| :---: | :--- | :--- | :---: |
| 1 | Selected checkpoint corresponds to class-weighted MLP | `selected_experiment = "mlp_class_weighted"` | **PASS** |
| 2 | Architecture, parameter count, and input dimensions match reports | `Input(13) -> Dense(64,relu) -> Dropout(0.25) -> Dense(32,relu) -> Dropout(0.15) -> Dense(16,relu) -> Dense(1,sigmoid)`; `(None, 13)`; `3,521` trainable params | **PASS** |
| 3 | SHA-256 identity and saved configuration consistency | `selected_mlp_model.keras` and `mlp_class_weighted_best.keras` share identical SHA-256 `861631b915057caec6b74af478cb7a6f938b6c1679953ebcfea2cf5e2a9a9392` | **PASS** |
| 4 | Feature order and preprocessing contract documented | Exact 13-feature order recorded in `selected_model_config.json`; `brfss_preprocessor.joblib` maps `['_AGE80', '_SEX', '_BMI5CAT', '_SMOKER3', 'DIABETES', 'EXERCISE']` to the 13 encoded/scaled features | **PASS** |
| 5 | Frozen classification threshold consistent | `0.50` across config, validation, and held-out test evaluation | **PASS** |
| 6 | Training-only class weights without val/test leakage | `{0: 1.919415156079572, 1: 0.6761288788056206}` computed solely from `y_train` (`147,818` rows) | **PASS** |
| 7 | Validation & test metrics consistent with saved outputs | Val (`N=31,675`): `ROC-AUC=0.6956`, `AP=0.8429`, `Spec=0.5839`; Test (`N=31,676`): `ROC-AUC=0.6929`, `AP=0.8433`, `Spec=0.5731`, `Class 0 Prec=0.4126` | **PASS** |
| 8 | No test-set leakage into training, selection, or threshold tuning | `07F_brfss_deep_learning_training.py` never loads test files; test set evaluated once at frozen `0.50` | **PASS** |
| 9 | All required artifacts exist and load cleanly in `.venv_tf` | All 17 `model/BRFSS_DL/` artifacts present; `selected_mlp_model.keras` loads in `.venv_tf` (`TF 2.21.0`, `Keras 3.15.1`) and predicts (`0.485306` on zero-vector probe) | **PASS** |
| 10 | Limitations and research-only scope documented | Survey-only patterns, non-diagnostic, non-predictive of future cancer, not a clinical eligibility tool | **PASS** |

---

## 4. Phase 7G Integration-Readiness Considerations

The checkpoint loads and predicts cleanly in `.venv_tf`, **but the model is NOT ready for direct live Flask integration without Phase 7G workflow design** due to four architectural and safety requirements:

1. **Survey Research Inference vs. Individual Health Assessment:** `selected_mlp_model.keras` models population-level BRFSS 2024 self-reported screening-status patterns (`ROC-AUC = 0.6929`, `Class 0 Precision = 0.4126`). Its output probability must **never** be presented as a user's actual colorectal screening status, cancer diagnosis, or personalized clinical recommendation.
2. **Input Schema & Preprocessing Gap:** `brfss_preprocessor.joblib` requires 6 raw BRFSS survey inputs (`_AGE80`, `_SEX`, `_BMI5CAT`, `_SMOKER3`, `DIABETES`, `EXERCISE`) to produce the 13 model features (`AGE_SCALED`, `SEX_*`, `BMI_*`, `SMK_*`, `DIABETES`, `EXERCISE`). By contrast, the existing `/screening-guidance` questionnaire collects `age_range`, `prior_screening`, `test_type`, `last_test_year`, and `risk_context`. Phase 7G must define a separate, explicit research-demo input contract if live BRFSS inference is exposed.
3. **Strict Independence from Clinical Screening Guidance:** Clinical screening-guideline rules (Phase 8G) must remain completely independent of this BRFSS ML model (`rules_implemented` vs. survey-pattern research).
4. **Environment Separation (`.venv` vs. `.venv_tf`):** The Flask web application runs in `.venv` (`Flask 3.1.3`, **no TensorFlow installed**), while the Keras model requires `.venv_tf` (`TensorFlow 2.21.0`, `Keras 3.15.1`). Phase 7G must specify how inference will run safely (e.g., isolated inference worker/subprocess or explicit environment boundary) without destabilizing `.venv`.

---

## 5. Unresolved Issues, Limitations & Final Decision

- **Unresolved Issues / Limitations:**
  - Moderate discrimination (`ROC-AUC = 0.6929`) and low Class 0 Precision (`0.4126`) inherent to coarse survey-only features and `73.97% / 26.03%` class imbalance.
  - Runtime separation between `.venv` (Flask) and `.venv_tf` (TensorFlow) must be designed in Phase 7G.
  - Dedicated 6-variable BRFSS input UI/API contract does not yet exist in Flask.
- **Files Created / Modified:**
  - Created: `notebooks/07F_brfss_model_selection_readiness_audit.md` (this audit report).
  - Modified: None.
- **Final Readiness Decision:** **`CONDITIONAL PASS`** — **Yes, the project is ready to proceed to Phase 7G (safe live-workflow design)**, subject to addressing the environment boundary (`.venv` vs. `.venv_tf`), dedicated 6-feature BRFSS preprocessing contract, and strict non-clinical framing before any Flask integration.

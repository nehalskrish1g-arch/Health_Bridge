# Phase 7F — Step 1: BRFSS TensorFlow/Keras Deep Learning Feasibility Audit

**Project:** Multilingual Deep Learning-Based Multi-Cancer Health Awareness and Colorectal Guidance System
**Phase:** Phase 7F — Step 1 (Read-Only Deep Learning Feasibility Audit)
**Dataset:** BRFSS 2024
**Target:** `CRC_SCREENING_UPTODATE` (`1 = Up-to-Date`, `0 = Not Up-to-Date`)
**Readiness Decision:** **CONDITIONAL PASS**

---

## 1. Objective and Audit Scope

This read-only feasibility audit evaluates whether the existing BRFSS 2024 analytical splits, 13-feature schema, frozen preprocessor, validation strategy, and Python environment are ready for genuine Deep Learning development using a TensorFlow/Keras tabular Multilayer Perceptron (MLP).

No models were trained or retrained, no packages were installed, no datasets/splits/scalers were modified, no NHIS or Phase 8A–8D files were altered, and held-out test files (`brfss_X_test.csv`, `brfss_y_test.csv`, `brfss_test.csv`) were **not** loaded.

---

## 2. Exact Files Inspected

- **Datasets & Preprocessing:**
  - `datasets/BRFSS/processed/brfss_X_train.csv`
  - `datasets/BRFSS/processed/brfss_y_train.csv`
  - `datasets/BRFSS/processed/brfss_X_val.csv`
  - `datasets/BRFSS/processed/brfss_y_val.csv`
  - `datasets/BRFSS/processed/brfss_preprocessor.joblib`
- **Classical ML & Interim MLP Benchmarks:**
  - `model/BRFSS/brfss_model_comparison.csv`
  - `model/BRFSS/model_configs.json`
- **Prior BRFSS Reports (directory & artifact inventory):**
  - `notebooks/05_brfss_preprocessing_report.md`, `notebooks/07B_brfss_pretraining_readiness_audit.md`, `notebooks/07B_brfss_model_validation_report.md`, `notebooks/07D_brfss_model_selection_readiness_audit.md`, `notebooks/07D_brfss_provisional_model_selection.md`

---

## 3. Dataset and Feature-Schema Verification

| Split | Rows | Features | Class 1 (`Up-to-Date`) | Class 0 (`Not Up-to-Date`) | NaN / Inf |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Training (`brfss_X_train.csv`, `brfss_y_train.csv`) | `147,818` | `13` | `109,312` (`73.95%`) | `38,506` (`26.05%`) | `0` |
| Validation (`brfss_X_val.csv`, `brfss_y_val.csv`) | `31,675` | `13` | `23,419` (`73.94%`) | `8,256` (`26.06%`) | `0` |

- **13-Feature Schema (Exact Order):** `AGE_SCALED`, `SEX_MALE`, `SEX_FEMALE`, `BMI_UNDERWEIGHT`, `BMI_NORMAL`, `BMI_OVERWEIGHT`, `BMI_OBESE`, `SMK_EVERYDAY`, `SMK_SOMEDAY`, `SMK_FORMER`, `SMK_NEVER`, `DIABETES`, `EXERCISE`.
- **Target Compatibility:** `CRC_SCREENING_UPTODATE` is strictly binary `{0, 1}`, directly compatible with a `Dense(1, activation="sigmoid")` output and `binary_crossentropy` loss.
- **Preprocessing Reusability:** `datasets/BRFSS/processed/brfss_preprocessor.joblib` (`ColumnTransformer`) is frozen and already applied identically across splits; no refitting is needed.

---

## 4. Train / Validation / Test Separation Status

- `brfss_X_train.csv` / `brfss_y_train.csv` and `brfss_X_val.csv` / `brfss_y_val.csv` have identical column schemas and matching prevalence (`73.95%` vs. `73.94%`).
- Held-out test files (`brfss_X_test.csv`, `brfss_y_test.csv`, `brfss_test.csv`) exist in `datasets/BRFSS/processed/` and remained **unloaded and untouched** during this audit.

---

## 5. TensorFlow / Keras Environment Status

| Environment | Python | TensorFlow | Keras | Status |
| :--- | :---: | :---: | :---: | :--- |
| `.venv` (Application / Classical ML) | `3.12.0` | Not installed (`ModuleNotFoundError`) | Not installed | Keep untouched |
| `.venv_tf` (Isolated DL Environment) | `3.12.0` | `2.21.0` | `3.15.1` | Ready for TF/Keras training |

---

## 6. MLP Architecture Feasibility & Benchmark Context

- **Baseline Benchmarks (`model/BRFSS/brfss_model_comparison.csv`):**
  - `Logistic Regression (Balanced)`: ROC-AUC `0.6908`, Average Precision `0.8391`, Specificity `0.6334`
  - `Random Forest (Balanced)`: ROC-AUC `0.6932`, Average Precision `0.8421`, Specificity `0.5586`
  - `MLP Classifier (Interim Baseline)` (`scikit-learn` `64 -> 32`, unweighted): ROC-AUC `0.6954`, Average Precision `0.8428`, Specificity `0.2131`
- **Candidate TensorFlow/Keras MLP:** `Input(13) -> Dense(64, relu) -> Dropout(0.25) -> Dense(32, relu) -> Dropout(0.15) -> Dense(16, relu) -> Dense(1, sigmoid)` (`3,521` trainable parameters), trained with `Adam(lr=0.001)`, `binary_crossentropy`, `EarlyStopping`, and `ModelCheckpoint`.

---

## 7. Class-Imbalance Considerations

- Training data exhibits ~2.84:1 class imbalance (`73.95%` Class 1 vs. `26.05%` Class 0).
- As demonstrated by the unweighted `scikit-learn` interim MLP (`Specificity = 0.2131` vs. `Recall = 0.9514`), unweighted training over-predicts the majority class.
- **Recommendation:** Compare **Unweighted BCE** against **Class-Weighted BCE** (weights computed strictly from `y_train` only) and evaluate using Accuracy, Class 1 Precision/Recall/F1, Class 0 Recall (Specificity) and Class 0 Precision (NPV), ROC-AUC, and PR-AUC (Average Precision).

---

## 8. Technical Blockers, Recommendations & Readiness Decision

- **Blockers in `.venv`:** TensorFlow is not installed in `.venv` (`ModuleNotFoundError`).
- **Resolution:** Use the isolated `.venv_tf` environment (`Python 3.12.0`, `TensorFlow 2.21.0`, `Keras 3.15.1`) without modifying `.venv`, and save new DL artifacts separately under `model/BRFSS_DL/`.
- **Exact Files Created or Modified:**
  - Created: `notebooks/07F_brfss_deep_learning_feasibility_audit.md` (this report).
  - Modified: None.
- **Final Readiness Decision:** **CONDITIONAL PASS** — Ready for Phase 7F Step 2 using the isolated `.venv_tf` environment and existing frozen BRFSS training/validation splits.

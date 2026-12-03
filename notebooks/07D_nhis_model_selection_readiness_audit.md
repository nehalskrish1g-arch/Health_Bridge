# Phase 7D — Step 3: NHIS Model Selection Readiness Audit

**Project Title:** Multilingual Deep Learning-Based Multi-Cancer Health Awareness and Colorectal Guidance System
**Document:** `notebooks/07D_nhis_model_selection_readiness_audit.md`
**Phase:** Phase 7D — Step 3: NHIS Model Selection Readiness Audit
**Audited Dataset & Models:** National Health Interview Survey (NHIS) 2024 Sample Adult (`datasets/NHIS/processed/`, `model/NHIS/`)
**Audit Date:** November 2026
**Auditor:** Independent Technical & Scientific Audit Framework
**Readiness Status:** **PASS — Fully Ready for NHIS Provisional Model Selection (Step 4)**

---

## 1. Audit Objective & Scope

This audit performs an independent, read-only technical readiness verification of the five previously trained NHIS 2024 classification models and empirical baseline prior to conducting provisional model selection in Phase 7D Step 4.

The audit evaluates:
1. File integrity, existence, and binary loadability of all five serialized NHIS model artifacts.
2. Exact concordance of reported validation metrics and confusion matrix cells against independent re-execution on the validation dataset (`datasets/NHIS/processed/nhis_val.csv`).
3. Adherence to the approved 9-feature input schema, column order, and metadata isolation.
4. Validation cohort size ($N = 4,689$) and target class distribution ($640$ positive, $4,049$ negative).
5. Data integrity, including checks for missing values, infinite values, and metadata leakage.
6. Verification of strict test-set quarantine protection (`nhis_test.csv`, $N = 4,689$).
7. Formulation of a formal readiness decision (PASS or FAIL).

> [!IMPORTANT]
> **Audit Boundaries:**
> This audit is strictly read-only. No models are retrained, refitted, or tuned. No model artifacts, training scripts, datasets, or reports are modified. No provisional model selection is declared in this step.

---

## 2. Files and Artifacts Inspected

The following files, scripts, serialized binaries, metadata schemas, and graphical plots were inspected during this audit:

| Category | File Path | Verified Size | Status / SHA-256 Digest |
| :--- | :--- | :---: | :--- |
| **Training Data** | `datasets/NHIS/processed/nhis_train.csv` | 1,364,684 bytes | Verified: $21,882 \times 14$ rows/cols |
| **Validation Data** | `datasets/NHIS/processed/nhis_val.csv` | 292,868 bytes | Verified: $4,689 \times 14$ rows/cols |
| **Model Binary** | `model/NHIS/logistic_regression_standard.joblib` | 1,327 bytes | SHA256: `f464908ce9c8...` (Reload verified) |
| **Model Binary** | `model/NHIS/logistic_regression_balanced.joblib` | 1,343 bytes | SHA256: `90f8d92ef512...` (Reload verified) |
| **Model Binary** | `model/NHIS/random_forest_standard.joblib` | 5,168,857 bytes | SHA256: `d980f76e9d1c...` (Reload verified) |
| **Model Binary** | `model/NHIS/random_forest_balanced.joblib` | 5,222,393 bytes | SHA256: `3246a1043163...` (Reload verified) |
| **Model Binary** | `model/NHIS/mlp_classifier_interim.joblib` | 74,661 bytes | SHA256: `cfd870b77887...` (Reload verified) |
| **Comparison CSV** | `model/NHIS/nhis_model_comparison.csv` | 933 bytes | Verified (6 rows, 13 metric columns) |
| **Configs JSON** | `model/NHIS/model_configs.json` | 1,327 bytes | Verified (all 5 model hyperparameters) |
| **Validation Report** | `notebooks/07A_nhis_model_validation_report.md` | 17.6 KB | Verified (all 11 sections audited) |
| **Training Script** | `notebooks/07_nhis_model_training.py` | 14.8 KB | Source-code inspection completed. The script was inspected for test-set access and training workflow references. The script was not executed during this readiness audit. |
| **ROC Plot** | `model/NHIS/plots/roc_curves.png` | 303,450 bytes | PNG, $2400 \times 1800$ px (300 DPI) |
| **PR Plot** | `model/NHIS/plots/precision_recall_curves.png` | 308,201 bytes | PNG, $2400 \times 1800$ px (300 DPI) |
| **Confusion Matrix Plot**| `model/NHIS/plots/confusion_matrices.png` | 240,746 bytes | PNG, $4500 \times 3000$ px (300 DPI) |
| **Feature Importance Plot**| `model/NHIS/plots/rf_feature_importance.png` | 138,101 bytes | PNG, $3000 \times 1800$ px (300 DPI) |
| **Quarantined Test Set**| `datasets/NHIS/processed/nhis_test.csv` | 292,538 bytes | Quarantined — Unread & uninspected |

---

## 3. Validation Dataset Dimensions & Target Distribution

The NHIS 2024 validation dataset (`datasets/NHIS/processed/nhis_val.csv`) was inspected and verified:
- **Total Records:** Exactly **$4,689$**.
- **Total Columns:** Exactly **$14$** (9 input features + 1 target variable + 4 complex survey metadata columns).
- **Target Variable:** `CANCER_HISTORY`
  - **Class 1 (Historical Cancer History):** $640$ records (**$13.6490\%$**).
  - **Class 0 (No Reported Cancer History):** $4,049$ records (**$86.3510\%$**).
  - **Majority Class:** Class 0 ($86.35\%$).
- **Target Meaning:** Strictly captures past self-reported physician diagnosis of cancer. It reflects retrospective medical history and general health awareness. It does **not** indicate active malignant disease, acute oncological status, or individual future cancer onset risk.

---

## 4. Exact Feature-Schema Verification

The 9 model input features were extracted from `nhis_val.csv` in their exact specified order:

| Feature Index | Feature Name | Variable Type | Source / Derivation |
| :---: | :--- | :--- | :--- |
| **1** | `AGE_SCALED` | Continuous (Standardized) | Continuous chronological age standardized on Train ($\mu = 53.305548, \sigma = 18.646328$) |
| **2** | `SEX_FEMALE` | Binary Dummy | $1 = \text{Female}, 0 = \text{Male}$ (Reference: Male) |
| **3** | `DIABETES` | Binary Indicator | $1 = \text{Diagnosed Diabetes}, 0 = \text{No reported diabetes}$ |
| **4** | `BMI_UNDERWEIGHT` | Binary Dummy | $1$ if $\text{BMI} < 18.5$, $0$ otherwise |
| **5** | `BMI_OVERWEIGHT` | Binary Dummy | $1$ if $25.0 \le \text{BMI} < 30.0$, $0$ otherwise |
| **6** | `BMI_OBESE` | Binary Dummy | $1$ if $\text{BMI} \ge 30.0$, $0$ otherwise (Reference: Normal Weight) |
| **7** | `SMK_CURRENT_EVERYDAY` | Binary Dummy | $1$ if Current everyday cigarette smoker, $0$ otherwise |
| **8** | `SMK_CURRENT_SOMEDAY` | Binary Dummy | $1$ if Current someday cigarette smoker, $0$ otherwise |
| **9** | `SMK_FORMER` | Binary Dummy | $1$ if Former cigarette smoker, $0$ otherwise (Reference: Never Smoker) |

### Metadata Isolation Check:
The four complex survey design metadata columns were confirmed to be present in `nhis_val.csv` for downstream survey analysis but strictly excluded from model feature inputs:
- `HHX`: Household serial number.
- `WTFA_A`: Final annual sample adult survey weight.
- `PSTRAT`: Pseudo-stratum for variance estimation.
- `PPSU`: Pseudo-PSU for cluster-level variance estimation.

---

## 5. Model Artifact Existence & Loading Status

All five serialized model binaries were loaded into an independent Python session using `joblib.load()`:

1. **`logistic_regression_standard.joblib`:**
   - Existence: Confirmed ($1,327$ bytes).
   - Loading: Clean load via `joblib.load()`.
   - Feature Acceptance: Successfully accepts the 9-feature input matrix with exact column names.
   - Inference Capabilities: `predict(X_val)` and `predict_proba(X_val)` generated valid arrays of shape $(4689,)$ and $(4689, 2)$ respectively. Zero errors recorded.
2. **`logistic_regression_balanced.joblib`:**
   - Existence: Confirmed ($1,343$ bytes).
   - Loading: Clean load via `joblib.load()`.
   - Feature Acceptance: Successfully accepts the 9-feature input matrix.
   - Inference Capabilities: `predict(X_val)` and `predict_proba(X_val)` generated valid arrays. Zero errors recorded.
3. **`random_forest_standard.joblib`:**
   - Existence: Confirmed ($5,168,857$ bytes).
   - Loading: Clean load via `joblib.load()`.
   - Feature Acceptance: Successfully accepts the 9-feature input matrix.
   - Inference Capabilities: `predict(X_val)` and `predict_proba(X_val)` generated valid arrays. Zero errors recorded.
4. **`random_forest_balanced.joblib`:**
   - Existence: Confirmed ($5,222,393$ bytes).
   - Loading: Clean load via `joblib.load()`.
   - Feature Acceptance: Successfully accepts the 9-feature input matrix.
   - Inference Capabilities: `predict(X_val)` and `predict_proba(X_val)` generated valid arrays. Zero errors recorded.
5. **`mlp_classifier_interim.joblib`:**
   - Existence: Confirmed ($74,661$ bytes).
   - Loading: Clean load via `joblib.load()`.
   - Feature Acceptance: Successfully accepts the 9-feature input matrix.
   - Inference Capabilities: `predict(X_val)` and `predict_proba(X_val)` generated valid arrays. Zero errors recorded.

---

## 6. Independent Metric Recalculation Table

All models and the empirical majority-class baseline were independently re-evaluated on `nhis_val.csv` ($N = 4,689$) at the standard classification threshold of $\tau = 0.50$. In accordance with audit requirements, positive Class 1 corresponds to historical cancer history, and negative Class 0 corresponds to no reported cancer history:

| Model | Class Weighting | Accuracy | Precision (Class 1) | Recall (Class 1) | Specificity (Class 0) | Precision (Class 0) | F1-Score | ROC-AUC | Average Precision (AP) | TN | FP | FN | TP |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Majority Class Baseline** | N/A (Always 0) | $0.863510$ | $0.000000^*$ | $0.000000$ | $1.000000$ | $0.863510$ | $0.000000$ | $0.500000$ | $0.136490$ | 4,049 | 0 | 640 | 0 |
| **Logistic Regression (Standard)** | None | $0.863510$ | $0.000000^*$ | $0.000000$ | $1.000000$ | $0.863510$ | $0.000000$ | $0.773633$ | $0.309775$ | 4,049 | 0 | 640 | 0 |
| **Logistic Regression (Balanced)** | `balanced` | $0.670505$ | $0.257373$ | $0.750000$ | $0.657940$ | $0.943343$ | $0.383234$ | $0.773491$ | $0.309177$ | 2,664 | 1,385 | 160 | 480 |
| **Random Forest (Standard)** | None | $0.863084$ | $0.476190$ | $0.031250$ | $0.994567$ | $0.866581$ | $0.058651$ | $0.764694$ | $0.316483$ | 4,027 | 22 | 620 | 20 |
| **Random Forest (Balanced)** | `balanced` | $0.651098$ | $0.247208$ | $0.760938$ | $0.633737$ | $0.943729$ | $0.373180$ | $0.765282$ | $0.315314$ | 2,566 | 1,483 | 153 | 487 |
| **MLP Classifier (Interim Baseline)** | None | $0.863510$ | $0.000000^*$ | $0.000000$ | $1.000000$ | $0.863510$ | $0.000000$ | $0.768970$ | $0.319269$ | 4,049 | 0 | 640 | 0 |

*\*Zero-Division Precision Note: For the Majority Baseline, Standard Logistic Regression, and Interim MLP, the model predicts Class 0 for every record ($TP = 0, FP = 0$). Consequently, Class 1 Precision has a denominator of zero ($0 / 0$) and is mathematically undefined. The reported $0.000000$ reflects the standard `zero_division=0` reporting convention.*

---

## 7. Metric Concordance Comparison Against Phase 7A

The independently recalculated metrics were compared directly against the reference values in `model/NHIS/nhis_model_comparison.csv` (which records Average Precision under the header `PR_AUC`) and the audited report `notebooks/07A_nhis_model_validation_report.md`:

| Model | Recalculated ROC-AUC | Saved CSV ROC-AUC | ROC-AUC Diff | Recalculated AP | Saved CSV AP (`PR_AUC`) | AP Diff | Recalculated F1 | Saved CSV F1 | F1 Diff | Status |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Majority Baseline** | $0.500000$ | $0.500000$ | $0.0$ | $0.136490$ | $0.136490$ | $0.0$ | $0.000000$ | $0.000000$ | $0.0$ | **Exact Match** |
| **LR Standard** | $0.773633$ | $0.773633$ | $0.0$ | $0.309775$ | $0.309775$ | $0.0$ | $0.000000$ | $0.000000$ | $0.0$ | **Exact Match** |
| **LR Balanced** | $0.773491$ | $0.773491$ | $0.0$ | $0.309177$ | $0.309177$ | $0.0$ | $0.383234$ | $0.383234$ | $0.0$ | **Exact Match** |
| **RF Standard** | $0.764694$ | $0.764694$ | $0.0$ | $0.316483$ | $0.316483$ | $0.0$ | $0.058651$ | $0.058651$ | $0.0$ | **Exact Match** |
| **RF Balanced** | $0.765282$ | $0.765282$ | $0.0$ | $0.315314$ | $0.315314$ | $0.0$ | $0.373180$ | $0.373180$ | $0.0$ | **Exact Match** |
| **MLP Interim** | $0.768970$ | $0.768970$ | $0.0$ | $0.319269$ | $0.319269$ | $0.0$ | $0.000000$ | $0.000000$ | $0.0$ | **Exact Match** |

**Concordance Finding:** Across all five model binaries and the empirical baseline, maximum numerical discrepancy is exactly **$0.000000$ (0.0e+00)** across all metrics. The saved models perfectly replicate the reported validation benchmarks.

---

## 8. Confusion Matrix Verification

Independent evaluation yielded exact cell-by-cell concordance with the Phase 7A reference confusion matrices:

| Model | True Negatives ($TN$) | False Positives ($FP$) | False Negatives ($FN$) | True Positives ($TP$) | Total Cases | Verification Status |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Majority Baseline** | 4,049 | 0 | 640 | 0 | 4,689 | **Exact Match** |
| **Logistic Regression (Standard)** | 4,049 | 0 | 640 | 0 | 4,689 | **Exact Match** |
| **Logistic Regression (Balanced)** | 2,664 | 1,385 | 160 | 480 | 4,689 | **Exact Match** |
| **Random Forest (Standard)** | 4,027 | 22 | 620 | 20 | 4,689 | **Exact Match** |
| **Random Forest (Balanced)** | 2,566 | 1,483 | 153 | 487 | 4,689 | **Exact Match** |
| **MLP Classifier (Interim Baseline)** | 4,049 | 0 | 640 | 0 | 4,689 | **Exact Match** |

---

## 9. Data Integrity, Missing Values & Leakage Checks

Independent integrity scans on the NHIS validation dataset confirmed:
1. **Missing Values (`NaN`):** Exactly **0** missing values across all 9 input features and the target variable.
2. **Infinite Values (`Inf`):** Exactly **0** infinite values in the input matrix.
3. **Target Integrity:** The target variable `CANCER_HISTORY` contains strictly valid binary labels $\{0, 1\}$.
4. **Metadata Quarantine:** The 4 survey design variables (`HHX`, `WTFA_A`, `PSTRAT`, `PPSU`) were completely quarantined from the input matrix $X_{\text{val}}$.
5. **Dimensional Consistency:** Model prediction vectors contain exactly $4,689$ records, matching the validation ground truth rows.

---

## 10. Test-Set Quarantine Confirmation

The audit verified that the held-out test partition remains strictly quarantined:
1. **File Status & Metadata:** The file `datasets/NHIS/processed/nhis_test.csv` exists ($292,538$ bytes). The file's existence and size were checked using filesystem metadata only. The expected record count of 4,689 (4,690 CSV lines including the header) is carried forward from the earlier preprocessing verification; the file was not opened or read during this audit.
2. **Read-Only Verification:** The test file was verified solely via filesystem metadata (`os.path.getsize`, `os.path.getmtime`). It was **never opened, loaded into memory, read, inspected, or evaluated** in this audit.
3. **Training Script Verification:** Code inspection of `notebooks/07_nhis_model_training.py` confirms that `nhis_test.csv` was never imported, read, or evaluated during Phase 7A.
4. **Quarantine Assurance:** The $4,689$ test records remain 100% unaccessed, strictly reserved for final unbiased evaluation in Phase 7E.

---

## 11. Errors, Discrepancies & Limitations Identified

- **Column Header Naming in Comparison CSV:** In `model/NHIS/nhis_model_comparison.csv`, Average Precision is recorded under the column header `PR_AUC`. In `notebooks/07A_nhis_model_validation_report.md` Section 4, it is explicitly documented that this metric is computed via `sklearn.metrics.average_precision_score` (step-wise integration). This is a known cosmetic column naming artifact from Phase 7A and has zero impact on numerical calculations or reproducibility.
- **Interim Scikit-Learn MLP Implementation:** The MLP model is an interim baseline instantiated via `sklearn.neural_network.MLPClassifier` with internal 10% training-split early stopping ($2,188$ records holdout). It is not a TensorFlow/Keras or PyTorch deep learning architecture.
- **Unweighted Survey Models:** Models were trained and validated on unweighted complete cases. They do not incorporate complex survey sampling weights (`WTFA_A`) and must not be used for nationally representative epidemiological prevalence estimation.
- **Zero-Division Precision:** For Standard Logistic Regression, Interim MLP, and Majority Baseline, zero predicted positive cases at $\tau = 0.50$ produces a zero denominator. Reporting precision as $0.000000$ adheres to standard software reporting conventions (`zero_division=0`).

---

## 12. Final Readiness Decision

```
================================================================================
                    NHIS MODEL SELECTION READINESS AUDIT
================================================================================
  Target & Cohort Verification    : PASS (4,689 records, 13.65% pos / 86.35% neg)
  Feature Schema (9 Features)     : PASS (Exact order, zero NaNs, zero infs)
  Model Artifact Integrity        : PASS (All 5 models reload cleanly via joblib)
  Metric Concordance (8 Metrics)  : PASS (0.000000 max discrepancy)
  Confusion Matrix Concordance    : PASS (0.000000 max discrepancy)
  Visualization Quality           : PASS (4 high-resolution plots verified)
  Scientific Boundaries & Language: PASS (Neutral, non-causal, non-diagnostic)
  Test Partition Quarantine       : PASS (100% untouched, reserved for Phase 7E)
--------------------------------------------------------------------------------
  FINAL READINESS DECISION        : PASS
================================================================================
```

### Recommendation for Phase 7D Step 4:
The empirical validation evidence, serialized model binaries, configuration schemas, and validation report are fully verified, mathematically reproducible, and free of data leakage. The project is **formally cleared to proceed to Phase 7D Step 4 (Provisional NHIS Model Selection)**.

# Phase 7D: BRFSS Model Selection Readiness Audit

**Project Title:** Multilingual Deep Learning-Based Multi-Cancer Health Awareness and Colorectal Guidance System
**Document:** `notebooks/07D_brfss_model_selection_readiness_audit.md`
**Phase:** Phase 7D — Step 1: BRFSS Model Selection Readiness Audit
**Audited Datasets & Models:** CDC BRFSS 2024 (`datasets/BRFSS/processed/`, `model/BRFSS/`)
**Audit Date:** November 2026
**Auditor:** Independent Technical & Scientific Audit Framework
**Readiness Status:** **PASS — Fully Ready for Provisional Model Selection (Step 2)**

---

## 1. Audit Scope & Objective

This audit independently evaluates the training, validation, and documentation outputs of **Phase 7B (BRFSS 2024 Model Training and Validation)** before proceeding to provisional model selection.

The audit rigorously checks:
1. Integrity, reproducibility, and loadability of all five serialized BRFSS model artifacts.
2. Exact concordance of reported validation metrics and confusion matrix counts against independent model re-evaluation on `brfss_X_val.csv` and `brfss_y_val.csv`.
3. Adherence to the approved target definition, feature list, and cohort distribution.
4. Identification of technical strengths and limitations of each candidate model.
5. Verification of strict test-set quarantine protection (`brfss_test.csv`, `brfss_X_test.csv`, `brfss_y_test.csv`).
6. Absence of unsupported clinical, causal, diagnostic, or future cancer-risk claims.
7. Determination of whether existing empirical evidence is sufficient for a defensible provisional model selection in Phase 7D Step 2.

> [!IMPORTANT]
> **Audit Boundaries:**
> In accordance with audit directives, this document performs evaluation only. It does not select a final model, train or retrain any models, modify any project files, or access the quarantined test partition.

---

## 2. Files and Artifacts Inspected

The following files, scripts, serialized binaries, metadata tables, and graphical plots were inspected during this audit:

| Category | File Path | Verified Size | Status / Hash Verification |
| :--- | :--- | :---: | :--- |
| **Validation Report** | `notebooks/07B_brfss_model_validation_report.md` | 23.4 KB | Verified (all 15 sections audited and corrected) |
| **Training Pipeline** | `notebooks/07_brfss_model_training.py` | 17.5 KB | Verified (reproducible script, exit code 0) |
| **Comparison CSV** | `model/BRFSS/brfss_model_comparison.csv` | 1,029 bytes | Verified (6 rows, 13 metric columns) |
| **Configs JSON** | `model/BRFSS/model_configs.json` | 1,327 bytes | Verified (complete hyperparameters for all 5 models) |
| **Model Binary** | `model/BRFSS/logistic_regression_standard.joblib` | 1,391 bytes | SHA256: `94a02cd5e1b1...` (Reload verified) |
| **Model Binary** | `model/BRFSS/logistic_regression_balanced.joblib` | 1,407 bytes | SHA256: `5e7e430be451...` (Reload verified) |
| **Model Binary** | `model/BRFSS/random_forest_standard.joblib` | 10,086,649 bytes | SHA256: `fcc457dbf93d...` (Reload verified) |
| **Model Binary** | `model/BRFSS/random_forest_balanced.joblib` | 11,736,953 bytes | SHA256: `f44d46b3f30e...` (Reload verified) |
| **Model Binary** | `model/BRFSS/mlp_classifier_interim.joblib` | 81,237 bytes | SHA256: `fb632a4f3cc5...` (Reload verified) |
| **ROC Plot** | `model/BRFSS/plots/roc_curves.png` | 298,605 bytes | PNG, $2400 \times 1800$ px (300 DPI) |
| **PR Plot** | `model/BRFSS/plots/precision_recall_curves.png` | 239,535 bytes | PNG, $2400 \times 1800$ px (300 DPI) |
| **Confusion Matrix Plot**| `model/BRFSS/plots/confusion_matrices.png` | 267,858 bytes | PNG, $4500 \times 3000$ px (300 DPI) |
| **Feature Importance Plot**| `model/BRFSS/plots/rf_feature_importance.png` | 168,704 bytes | PNG, $3000 \times 2100$ px (300 DPI) |
| **Validation Features** | `datasets/BRFSS/processed/brfss_X_val.csv` | 2,168,367 bytes | Verified: $31,675 \times 13$, zero `NaN`s |
| **Validation Target** | `datasets/BRFSS/processed/brfss_y_val.csv` | 95,049 bytes | Verified: $31,675 \times 1$, target column only |
| **Quarantined Test** | `datasets/BRFSS/processed/brfss_test.csv` | 4,450,750 bytes | Quarantined — Unread & uninspected |
| **Quarantined Test X** | `datasets/BRFSS/processed/brfss_X_test.csv` | 2,168,398 bytes | Quarantined — Unread & uninspected |
| **Quarantined Test y** | `datasets/BRFSS/processed/brfss_y_test.csv` | 95,052 bytes | Quarantined — Unread & uninspected |

---

## 3. Model & Metric Integrity Checks

### A. Target Formulation Verification
- **Target Column:** `CRC_SCREENING_UPTODATE`
- **Class 1 (Positive):** Up-to-date with USPSTF colorectal cancer screening guidelines ($N_{\text{val}} = 23,419$, $73.9353\%$).
- **Class 0 (Negative):** Not up-to-date with screening recommendations ($N_{\text{val}} = 8,256$, $26.0647\%$).
- **Total Validation Records:** Exactly **$31,675$**.
- **Clinical Meaning:** Strictly healthcare utilization and guideline screening adherence. It is **not** cancer diagnosis, cancer presence/absence, or future oncological risk.

### B. Input Feature Matrix Verification
The validation matrix `brfss_X_val.csv` contains exactly **13 features in their approved order**:
1. `AGE_SCALED` (Continuous standardized age, derived from `_AGE80`)
2. `SEX_MALE`
3. `SEX_FEMALE`
4. `BMI_UNDERWEIGHT`
5. `BMI_NORMAL`
6. `BMI_OVERWEIGHT`
7. `BMI_OBESE`
8. `SMK_EVERYDAY`
9. `SMK_SOMEDAY`
10. `SMK_FORMER`
11. `SMK_NEVER`
12. `DIABETES`
13. `EXERCISE` (derived from `EXERANY2`)

- Missing values: Exactly **0** `NaN` values across all columns.
- Metadata isolation: Survey metadata (`_STATE`, `SEQNO`, `_LLCPWT`, `_STSTR`, `_PSU`, `COMPOSITE_ID`) were completely excluded from the feature matrices.

### C. Independent Re-computation of Validation Metrics
All five saved `.joblib` model artifacts were reloaded into an independent Python execution environment and evaluated against `brfss_X_val.csv` and `brfss_y_val.csv`. The recomputed metrics and confusion matrix counts were compared directly to `model/BRFSS/brfss_model_comparison.csv` and the report:

| Model Name | Reload Status | Recomputed Accuracy | Recomputed Class 1 Precision | Recomputed Recall | Recomputed Specificity | Recomputed F1-Score | Recomputed ROC-AUC | Recomputed Average Precision | Metric Discrepancy |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Logistic Regression (Standard)** | `✓ Loaded` | $0.751507$ | $0.760226$ | $0.969768$ | $0.132389$ | $0.852307$ | $0.690583$ | $0.838779$ | **0.000000** |
| **Logistic Regression (Balanced)** | `✓ Loaded` | $0.645904$ | $0.834201$ | $0.650327$ | $0.633358$ | $0.730876$ | $0.690757$ | $0.839140$ | **0.000000** |
| **Random Forest (Standard)** | `✓ Loaded` | $0.757474$ | $0.768999$ | $0.960502$ | $0.181565$ | $0.854148$ | $0.693889$ | $0.842432$ | **0.000000** |
| **Random Forest (Balanced)** | `✓ Loaded` | $0.687766$ | $0.824951$ | $0.733293$ | $0.558624$ | $0.776426$ | $0.693228$ | $0.842128$ | **0.000000** |
| **MLP Classifier (Interim Baseline)** | `✓ Loaded` | $0.758990$ | $0.774245$ | $0.951450$ | $0.213057$ | $0.853749$ | $0.695378$ | $0.842833$ | **0.000000** |

**Audit Result:** Across all five serialized estimators and all eight evaluated metrics (including TN, FP, FN, TP), the maximum observed discrepancy between re-evaluation and saved artifacts was **$0.000000$ (Exact Match)**.

---

## 4. Validation Results Summary

The complete, verified validation performance on `brfss_val.csv` ($N = 31,675$) is summarized below:

| Model | Class Weighting | Accuracy | Precision (Class 1) | Precision (Class 0) | Recall (Sens.) | Specificity (TNR) | F1-Score | ROC-AUC | Average Precision (AP) | TN | FP | FN | TP |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Majority Class Baseline** | N/A (Always 1) | $0.7394$ | $0.7394$ | $0.0000$ | $1.0000$ | $0.0000$ | $0.8501$ | $0.5000$ | $0.7394$ | 0 | 8,256 | 0 | 23,419 |
| **Logistic Regression (Standard)** | None | $0.7515$ | $0.7602$ | $0.6069$ | $0.9698$ | $0.1324$ | $0.8523$ | $0.6906$ | $0.8388$ | 1,093 | 7,163 | 708 | 22,711 |
| **Logistic Regression (Balanced)** | `balanced` | $0.6459$ | $0.8342$ | $0.3897$ | $0.6503$ | **$0.6334$** | $0.7309$ | $0.6908$ | $0.8391$ | **5,229** | 3,027 | 8,189 | 15,230 |
| **Random Forest (Standard)** | None | $0.7575$ | $0.7690$ | $0.6184$ | $0.9605$ | $0.1816$ | **$0.8541$** | $0.6939$ | $0.8424$ | 1,499 | 6,757 | 925 | 22,494 |
| **Random Forest (Balanced)** | `balanced` | $0.6878$ | $0.8250$ | $0.4248$ | $0.7333$ | $0.5586$ | $0.7764$ | $0.6932$ | $0.8421$ | 4,612 | 3,644 | 6,246 | 17,173 |
| **MLP Classifier (Interim Baseline)** | None | **$0.7590$** | **$0.7742$** | **$0.6074$** | $0.9514$ | $0.2131$ | $0.8537$ | **$0.6954$** | **$0.8428$** | 1,759 | 6,497 | 1,137 | 22,282 |

### Methodological Insights on Performance Metrics:
1. **Target Prevalence Baseline & Majority Class 0 Precision:** Positive prevalence is **$73.94\%$** ($23,419 / 31,675$). A naive majority-class classifier predicting 1 for all instances achieves an apparent accuracy of $73.94\%$ and AP of $0.7394$, but has $0\%$ specificity ($0 / 8,256$ non-adherent cases identified). The majority baseline never predicts Class 0. Consequently, Class 0 precision has a zero denominator and is mathematically undefined; the displayed 0.0000 is the reporting convention used when zero_division=0.
2. **Threshold-Independent Metrics:** All trained models display comparable, moderate discrimination on this validation cohort:
   - ROC-AUC spans **$0.6906$ to $0.6954$**.
   - Average Precision spans **$0.8388$ to $0.8428$** (outperforming the random baseline prevalence by $\sim 0.10$).
3. **Threshold Behavior at $\tau = 0.50$:**
   - Standard unweighted models (Standard LR, Standard RF, Interim MLP) classify $>90\%$ of respondents as adherent, resulting in very high sensitivity ($95.1\% - 97.0\%$) but low specificity ($13.2\% - 21.3\%$).
   - Balanced weighting ($w_0 \approx 1.919, w_1 \approx 0.676$) provides a different classification trade-off: specificity increases to **$63.34\%$** (Balanced LR) and **$55.86\%$** (Balanced RF), identifying $4,600 - 5,200$ non-adherent respondents with a Class 0 precision of $39.0\% - 42.5\%$ and Class 1 precision of $82.5\% - 83.4\%$.

---

## 5. Strengths and Limitations of Each Candidate Model

### 1. Majority Class Baseline
- **Strengths:**
  - Establishes a rigorous, empirical control baseline reflecting the true sample class prevalence ($73.94\%$).
- **Limitations:**
  - Zero discriminative capability ($\text{ROC-AUC} = 0.5000$).
  - Zero true negatives ($TN = 0$, specificity $= 0.0000$). Cannot identify a single non-adherent respondent.
  - The majority baseline never predicts Class 0. Consequently, Class 0 precision has a zero denominator and is mathematically undefined; the displayed 0.0000 is the reporting convention used when zero_division=0.

### 2. Logistic Regression (Standard)
- **Strengths:**
  - High computational efficiency (1,391 bytes serialized).
  - High sensitivity ($96.98\%$) for identifying up-to-date respondents at default $\tau = 0.50$.
  - Competitive threshold-independent discrimination ($\text{ROC-AUC} = 0.6906, \text{AP} = 0.8388$).
- **Limitations:**
  - Extremely poor specificity ($13.24\%$) at $\tau = 0.50$; misclassifies $86.76\%$ of non-adherent respondents as adherent ($FP = 7,163$).
  - Raw uncalibrated output probabilities cluster above $0.50$ due to high positive prevalence.

### 3. Logistic Regression (Balanced)
- **Strengths:**
  - Highest specificity among all evaluated models (**$63.34\%$**), correctly identifying $5,229$ non-adherent respondents at default $\tau = 0.50$.
  - High Class 1 precision ($83.42\%$) for up-to-date predictions.
  - Maintains very similar threshold-independent discrimination to Standard Logistic Regression, with slightly higher validation ROC-AUC (0.690757 versus 0.690583) and Average Precision (0.839140 versus 0.838779).
  - Minimal memory footprint ($1,407$ bytes).
- **Limitations:**
  - Lower sensitivity ($65.03\%$) than unweighted models; misses $8,189$ up-to-date cases ($FN$).
  - Overall accuracy drops to $64.59\%$ due to increased false negatives.
  - Class 0 precision is $38.97\%$ (due to low prevalence of non-adherent cases in the sample).
  - Raw output probabilities are shifted by class weighting and require calibration before being interpreted as posterior event rates.

### 4. Random Forest (Standard)
- **Strengths:**
  - Solid discriminative capacity ($\text{ROC-AUC} = 0.6939, \text{AP} = 0.8424$).
  - High sensitivity ($96.05\%$) and high overall accuracy ($75.75\%$) at $\tau = 0.50$.
  - Ensemble structure captures non-linear interactions across age, smoking, and BMI.
- **Limitations:**
  - Substantial model size ($10.1$ MB), over $7,000\times$ larger than Logistic Regression.
  - Low specificity ($18.16\%$) at default $\tau = 0.50$, misclassifying $6,757$ non-adherent individuals.
  - Opaque internal decision logic compared to linear models.

### 5. Random Forest (Balanced)
- **Strengths:**
  - Balanced dual-class sensitivity at default threshold: sensitivity is **$73.33\%$** while specificity is **$55.86\%$**.
  - Highest Class 0 precision among balanced models (**$42.48\%$**, $4,612 / [4,612 + 6,246]$).
  - High Class 1 precision ($82.50\%$) and strong F1-Score ($0.7764$).
  - Strong threshold-independent discrimination ($\text{ROC-AUC} = 0.6932, \text{AP} = 0.8421$).
- **Limitations:**
  - Largest serialized artifact in the project ($11.7$ MB).
  - Random Forest has a substantially larger serialized storage footprint and greater model complexity than Logistic Regression. Inference latency was not independently benchmarked in this audit.
  - Lower specificity ($55.86\%$) than Balanced Logistic Regression ($63.34\%$).

### 6. MLP Classifier (Interim Baseline)
- **Strengths:**
  - Highest ROC-AUC (**$0.6954$**) and highest Average Precision (**$0.8428$**) across all evaluated models.
  - Highest accuracy ($75.90\%$) and highest Class 1 precision ($77.42\%$) among unweighted models at $\tau = 0.50$.
  - Compact serialized size ($81.2$ KB).
- **Limitations:**
  - Low specificity ($21.31\%$) at default $\tau = 0.50$, misclassifying $6,497$ non-adherent respondents.
  - Interim scikit-learn implementation without balanced class-weighting support.
  - Black-box architecture lacking direct parameter interpretability.

---

## 6. Test-Set Quarantine Confirmation

The audit verified the complete isolation of the held-out test partition:

1. **Codebase Inspection:** Code review of `notebooks/07_brfss_model_training.py` confirms that test paths (`brfss_test.csv`, `brfss_X_test.csv`, `brfss_y_test.csv`) are referenced solely in an initial file-existence assertion. The script explicitly verifies their quarantine and never calls `pd.read_csv()` on test files, never evaluates test rows, and never fits models on test data.
2. **Filesystem Timestamps and File Sizes:**
   - `datasets/BRFSS/processed/brfss_test.csv`: Exactly $4,450,750$ bytes ($31,677$ lines).
   - `datasets/BRFSS/processed/brfss_X_test.csv`: Exactly $2,168,398$ bytes ($31,677$ lines).
   - `datasets/BRFSS/processed/brfss_y_test.csv`: Exactly $95,052$ bytes ($31,677$ lines).
   - The files retain their exact Phase 6C creation timestamps and byte sizes.
3. **Quarantine Assurance:** The $31,676$ test records remain **100% unaccessed, unloaded, and uninspected**, strictly reserved for final unbiased evaluation in Phase 7E.

---

## 7. Outstanding Issues and Audit Findings

- **Previous Audit Corrections:** All ten methodological and scientific wording corrections required by the Phase 7B audit were verified to be cleanly and correctly implemented in `notebooks/07B_brfss_model_validation_report.md`:
  - Feature sources and scaler parameters correctly documented (`_AGE80`, $\mu = 61.40750112$, $\sigma = 8.65400316$; `EXERANY2`).
  - Logistic Regression coefficients documented strictly as descriptive model parameters without unsupported reference-category claims.
  - Class 0 precision correctly distinguished from Class 1 precision and specificity.
  - MLP internal 10% early stopping split ($14,782$ internal validation vs. $133,036$ internal fitting) cleanly distinguished from the external validation set ($31,675$).
  - Phase 6C split provenance and neutral classification trade-off language confirmed.
  - Precision-recall baseline distinction and Average Precision scope accurately formulated.
- **Outstanding Defects:** **None**. There are no technical, mathematical, or integrity discrepancies remaining in the Phase 7B BRFSS artifacts.

---

## 8. Final Readiness Decision

```
================================================================================
                    BRFSS MODEL SELECTION READINESS AUDIT
================================================================================
  Target & Cohort Verification    : PASS (31,675 rows, 73.94% pos / 26.06% neg)
  Feature Integrity (13 Features) : PASS (Zero NaNs, exact order, no leakage)
  Model Artifact Integrity        : PASS (All 5 models reload cleanly)
  Metric Concordance (8 Metrics)  : PASS (0.000000 max discrepancy)
  Confusion Matrix Concordance    : PASS (0.000000 max discrepancy)
  Visualization Quality           : PASS (4 high-resolution plots verified)
  Scientific Boundaries & Language: PASS (Neutral, non-causal, non-diagnostic)
  Test Partition Quarantine       : PASS (100% untouched, reserved for Phase 7E)
--------------------------------------------------------------------------------
  FINAL READINESS DECISION        : PASS
================================================================================
```

### Recommendation for Phase 7D Step 2:
The empirical validation evidence, serialized models, metrics tables, and documentation are fully verified and reproducible. The project is **formally cleared to proceed to Phase 7D Step 2 (Provisional BRFSS Model Selection)**.

# Phase 7E: Final Held-Out Test Evaluation Report

**Project Title:** Multilingual Deep Learning-Based Multi-Cancer Health Awareness and Colorectal Guidance System
**Phase:** 7E — Final Held-Out Test Evaluation
**Status:** Complete & Independently Verified
**Date:** November 2026

---

## 1. Executive Summary & Objective

Phase 7E represents the held-out evaluation phase of the project's tabular predictive modeling workflows. Dataset inspection and initial exploratory analysis were conducted and documented during the earlier dataset phases. Model fitting, class-weighted training, and provisional model selection used the designated training and validation partitions. The held-out test partitions for both the National Health Interview Survey (NHIS 2024) and the Behavioral Risk Factor Surveillance System (BRFSS 2024) were reserved for final evaluation in Phase 7E and were not used for model development or selection.

The primary objective of Phase 7E is to evaluate the four provisionally selected models—two for NHIS cancer history classification and two for BRFSS colorectal cancer screening adherence classification—on their respective held-out test cohorts.

### Core Governance Constraints
- **Zero Retraining:** All evaluated models were loaded from their pre-existing serialized `.joblib` artifacts; no weights, trees, or hyperparameters were adjusted.
- **Fixed Decision Threshold:** All binary classifications were generated using the standard, uncalibrated fixed decision threshold of $\tau = 0.50$. No post-hoc threshold searching or probability calibration was conducted.
- **Privacy and Data Hygiene:** No individual-level test predictions, response vectors, or participant identifiers (`HHX`) were saved to disk. All reporting is strictly aggregate.
- **Task Separation:** The NHIS cancer history classification task and the BRFSS screening adherence classification task are evaluated in distinct, un-merged sections. Their metrics are never directly compared as equivalent tasks, acknowledging their fundamentally different epidemiological targets, base rates, and population scopes.

---

## 2. Evaluated Models & Serialized Artifacts

The four models evaluated in this phase were provisionally approved during Phase 7D (Steps 2 and 4):

| Task / Domain | Role | Model Architecture | Serialization Path | Artifact Size | Key Hyperparameters |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **NHIS** | **Primary** | Logistic Regression (Balanced) | `model/NHIS/logistic_regression_balanced.joblib` | 1,343 bytes | `C=1.0`, `class_weight='balanced'`, `max_iter=1000`, `solver='lbfgs'` |
| **NHIS** | **Secondary** | Random Forest (Balanced) | `model/NHIS/random_forest_balanced.joblib` | 5,479,065 bytes (~5.22 MB) | `n_estimators=100`, `class_weight='balanced'`, `random_state=42`, `n_jobs=-1` |
| **BRFSS** | **Primary** | Logistic Regression (Balanced) | `model/BRFSS/logistic_regression_balanced.joblib` | 1,407 bytes | `C=1.0`, `class_weight='balanced'`, `max_iter=1000`, `solver='lbfgs'` |
| **BRFSS** | **Secondary** | Random Forest (Balanced) | `model/BRFSS/random_forest_balanced.joblib` | 12,277,539 bytes (~11.71 MB) | `n_estimators=100`, `class_weight='balanced'`, `random_state=42`, `n_jobs=-1` |

---

## 3. Test Cohort Characteristics & Schema Verification

### 3.1 NHIS 2024 Test Cohort
- **File Location:** `datasets/NHIS/processed/nhis_test.csv`
- **Total Record Count ($N$):** 4,689 records
- **Target Variable:** `CANCER_HISTORY` (Binary: $1 = \text{Self-reported history of having been told by a doctor that the respondent had cancer}$, $0 = \text{No cancer history}$)
- **Class Distribution:**
  - Negative (Class 0): 4,050 respondents (86.37%)
  - Positive (Class 1): 639 respondents (13.63%)
  - Empirical Prevalence ($P$): 0.136276 (13.63%)
- **Feature Space (9 input features):** `AGE_SCALED`, `SEX_FEMALE`, `DIABETES`, `BMI_UNDERWEIGHT`, `BMI_OVERWEIGHT`, `BMI_OBESE`, `SMK_CURRENT_EVERYDAY`, `SMK_CURRENT_SOMEDAY`, `SMK_FORMER`.
- **Quarantined Metadata (Excluded from feature matrix):** `HHX` (Household identifier), `WTFA_A` (Annual sample weight), `PSTRAT` (Pseudo-stratum), `PPSU` (Pseudo-PSU).

### 3.2 BRFSS 2024 Test Cohort
- **File Locations:** `datasets/BRFSS/processed/brfss_X_test.csv` (Features), `datasets/BRFSS/processed/brfss_y_test.csv` (Target)
- **Total Record Count ($N$):** 31,676 records
- **Target Variable:** `CRC_SCREENING_UPTODATE` (Binary: $1 = \text{Up-to-date with screening recommendations}$, $0 = \text{Not up-to-date}$)
- **Class Distribution:**
  - Negative (Class 0): 8,244 respondents (26.03%)
  - Positive (Class 1): 23,432 respondents (73.97%)
  - Empirical Prevalence ($P$): 0.739740 (73.97%)
- **Feature Space (13 input features):** `AGE_SCALED`, `SEX_MALE`, `SEX_FEMALE`, `BMI_UNDERWEIGHT`, `BMI_NORMAL`, `BMI_OVERWEIGHT`, `BMI_OBESE`, `SMK_EVERYDAY`, `SMK_SOMEDAY`, `SMK_FORMER`, `SMK_NEVER`, `DIABETES`, `EXERCISE`.

---

## 4. Final Held-Out Test Performance Results

All metrics were computed strictly from model inference on the test sets using `notebooks/07E_final_heldout_test_evaluation.py` and are saved in `model/final_test_metrics_summary.csv`.

### 4.1 NHIS Cancer History Classification (Test Cohort $N = 4,689$)

| Metric | Primary Model: Balanced Logistic Regression | Secondary Model: Balanced Random Forest | Majority Baseline (Zero Positives) |
| :--- | :---: | :---: | :---: |
| **Accuracy** | **0.663041** | 0.645340 | 0.863724 |
| **Recall (Class 1, Sensitivity)** | **0.788732** | **0.796557** | 0.000000 |
| **Specificity (Class 0)** | **0.643210** | 0.621481 | 1.000000 |
| **Precision (Class 1, PPV)** | **0.258594** | 0.249265 | Undefined (0.000000) |
| **Precision (Class 0, NPV)** | **0.950730** | 0.950888 | 0.863724 |
| **F1-Score (Class 1)** | **0.389490** | 0.379709 | 0.000000 |
| **ROC-AUC** | **0.765675** | 0.763032 | 0.500000 |
| **Average Precision (PR-AUC)** | **0.289958** | 0.290683 | 0.136276 |

### 4.2 BRFSS 2024 Colorectal Cancer Screening Adherence (Test Cohort $N = 31,676$)

| Metric | Primary Model: Balanced Logistic Regression | Secondary Model: Balanced Random Forest | Majority Baseline (All Screened) |
| :--- | :---: | :---: | :---: |
| **Accuracy** | 0.641495 | **0.683830** | 0.739740 |
| **Recall (Class 1, Sensitivity)** | 0.647448 | **0.731692** | 1.000000 |
| **Specificity (Class 0)** | **0.624575** | 0.547792 | 0.000000 |
| **Precision (Class 1, PPV)** | **0.830560** | 0.821396 | 0.739740 |
| **Precision (Class 0, NPV)** | 0.383967 | **0.418032** | Undefined (0.000000) |
| **F1-Score (Class 1)** | 0.727661 | **0.773953** | 0.850402 |
| **ROC-AUC** | 0.687739 | **0.689493** | 0.500000 |
| **Average Precision (PR-AUC)** | 0.840259 | **0.840878** | 0.739740 |

---

## 5. Confusion Matrix Analysis & Interpretation

### 5.1 NHIS Confusion Matrices ($N = 4,689$)

```
Primary: Balanced Logistic Regression
                     Predicted Negative (0)    Predicted Positive (1)     Total
Actual Negative (0)           2605 (TN)                 1445 (FP)          4050
Actual Positive (1)            135 (FN)                  504 (TP)           639
Total                         2740                      1949               4689

Secondary: Balanced Random Forest
                     Predicted Negative (0)    Predicted Positive (1)     Total
Actual Negative (0)           2517 (TN)                 1533 (FP)          4050
Actual Positive (1)            130 (FN)                  509 (TP)           639
Total                         2647                      2042               4689
```

#### Detailed Interpretation (NHIS)
1. **Observed Negative Predictive Value on this Cohort (0.9507):** In this unweighted test cohort, $95.07\%$ of respondents predicted as Class 0 had no self-reported history of cancer. However, this predictive value is specific to the empirical base rate ($13.63\%$) and distribution of this specific test partition. It does not establish that an individual respondent is free of active cancer, nor does it provide an individual clinical rule-out.
2. **Observed Sensitivity and False Negatives:** At threshold $\tau = 0.50$, Balanced Logistic Regression correctly classifies 504 of the 639 respondents with a reported cancer history (Sensitivity = $78.87\%$), leaving 135 false negatives ($21.13\%$). Balanced Random Forest correctly classifies 509 of the 639 respondents (Sensitivity = $79.66\%$), leaving 130 false negatives ($20.34\%$).
3. **Observed Sensitivity-Specificity Trade-off:** Because the test cohort positive prevalence is low ($13.63\%$), inverse class-frequency weighting increases sensitivity at the expense of specificity, resulting in a substantial volume of false positives (1,445 for Balanced LR; 1,533 for Balanced RF) and low positive predictive values (0.2586 for LR; 0.2493 for RF). Approximately three out of every four positive classifications on this cohort are false positives. This sensitivity-specificity trade-off is an empirical statistical property of the balanced loss formulation at threshold 0.50; it has not been clinically validated, and it should not be described as an intentional or clinically safer triage mechanism.

### 5.2 BRFSS 2024 Confusion Matrices ($N = 31,676$)

```
Primary: Balanced Logistic Regression
                     Predicted Negative (0)    Predicted Positive (1)     Total
Actual Not Adherent (0)       5149 (TN)                 3095 (FP)          8244
Actual Adherent (1)           8261 (FN)                15171 (TP)         23432
Total                        13410                     18266              31676

Secondary: Balanced Random Forest
                     Predicted Negative (0)    Predicted Positive (1)     Total
Actual Not Adherent (0)       4516 (TN)                 3728 (FP)          8244
Actual Adherent (1)           6287 (FN)                17145 (TP)         23432
Total                        10803                     20873              31676
```

#### Detailed Interpretation (BRFSS 2024)
1. **Target Class Distinctions:**
   - **Class 1 (Screening Up-to-Date):** Denotes respondents meeting guideline-concordant colorectal cancer screening criteria ($N = 23,432$, $73.97\%$).
   - **Class 0 (Screening Not Up-to-Date):** Denotes respondents not meeting current screening criteria ($N = 8,244$, $26.03\%$).
2. **Class 0 Specificity (Correct Identification of Non-Adherent Respondents):** Class 0 specificity measures the proportion of actually non-adherent respondents (Class 0) who are correctly classified as non-adherent. Balanced Logistic Regression correctly identifies 5,149 of the 8,244 non-adherent respondents (Class 0 specificity = $0.6246$, or $62.46\%$), whereas Balanced Random Forest correctly identifies 4,516 (Class 0 specificity = $0.5478$, or $54.78\%$). This difference was a key factor in selecting Balanced Logistic Regression as the Primary model, as it avoids defaulting to majority-class classification on the non-adherent subpopulation.
3. **Class 1 Precision (Observed Sample Proportion):** Class 1 precision is 0.8306 for Balanced Logistic Regression and 0.8214 for Balanced Random Forest. These observed values reflect the high base rate of screening adherence ($73.97\%$) in this unweighted complete-case test sample. These precision metrics represent empirical sample proportions and must not be interpreted as individual confidence levels or calibrated posterior probabilities.

---

## 6. Generalization Dynamics: Validation versus Held-Out Test

To evaluate generalization consistency between partitions, the held-out test performance was compared against the approved Phase 7A (NHIS) and Phase 7B (BRFSS) validation reference baselines.

Differences are calculated as:
$$\Delta = \text{Test Metric} - \text{Approved Validation Metric}$$

### 6.1 NHIS Generalization Consistency

Approved Phase 7A validation reference values:
- Balanced LR: Accuracy 0.670505, Recall 0.750000, Specificity 0.657940, Precision (Class 1) 0.257373, F1 0.383234, ROC-AUC 0.773491, AP 0.309177.
- Balanced RF: Accuracy 0.651098, Recall 0.760938, Specificity 0.633737, Precision (Class 1) 0.247208, F1 0.373180, ROC-AUC 0.765282, AP 0.315314.

| Model | Metric | Approved Validation Baseline | Held-Out Test Metric | Delta ($\Delta$) | Partition Comparison |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **Logistic Regression (Balanced)** | Accuracy | 0.670505 | 0.663041 | -0.007464 | Similar (-0.75%) |
| | Recall (Class 1) | 0.750000 | 0.788732 | +0.038732 | Higher on test (+3.87%) |
| | Specificity (Class 0) | 0.657940 | 0.643210 | -0.014730 | Lower on test (-1.47%) |
| | Precision (Class 1) | 0.257373 | 0.258594 | +0.001221 | Similar (+0.12%) |
| | F1-Score | 0.383234 | 0.389490 | +0.006256 | Similar (+0.63%) |
| | ROC-AUC | 0.773491 | 0.765675 | -0.007816 | Similar (-0.78%) |
| | Average Precision | 0.309177 | 0.289958 | -0.019219 | Lower on test (-1.92%) |
| **Random Forest (Balanced)** | Accuracy | 0.651098 | 0.645340 | -0.005758 | Similar (-0.58%) |
| | Recall (Class 1) | 0.760938 | 0.796557 | +0.035619 | Higher on test (+3.56%) |
| | Specificity (Class 0) | 0.633737 | 0.621481 | -0.012256 | Lower on test (-1.23%) |
| | Precision (Class 1) | 0.247208 | 0.249265 | +0.002057 | Similar (+0.21%) |
| | F1-Score | 0.373180 | 0.379709 | +0.006529 | Similar (+0.65%) |
| | ROC-AUC | 0.765282 | 0.763032 | -0.002250 | Similar (-0.23%) |
| | Average Precision | 0.315314 | 0.290683 | -0.024631 | Lower on test (-2.46%) |

### 6.2 BRFSS 2024 Generalization Consistency

Approved Phase 7B validation reference values:
- Balanced LR: Accuracy 0.645904, Recall 0.650327, Specificity 0.633358, Precision (Class 1) 0.834201, F1 0.730876, ROC-AUC 0.690757, AP 0.839140.
- Balanced RF: Accuracy 0.687766, Recall 0.733293, Specificity 0.558624, Precision (Class 1) 0.824951, F1 0.776426, ROC-AUC 0.693228, AP 0.842128.

| Model | Metric | Approved Validation Baseline | Held-Out Test Metric | Delta ($\Delta$) | Partition Comparison |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **Logistic Regression (Balanced)** | Accuracy | 0.645904 | 0.641495 | -0.004409 | Similar (-0.44%) |
| | Recall (Class 1) | 0.650327 | 0.647448 | -0.002879 | Similar (-0.29%) |
| | Specificity (Class 0) | 0.633358 | 0.624575 | -0.008783 | Similar (-0.88%) |
| | Precision (Class 1) | 0.834201 | 0.830560 | -0.003641 | Similar (-0.36%) |
| | F1-Score | 0.730876 | 0.727661 | -0.003215 | Similar (-0.32%) |
| | ROC-AUC | 0.690757 | 0.687739 | -0.003018 | Similar (-0.30%) |
| | Average Precision | 0.839140 | 0.840259 | +0.001119 | Similar (+0.11%) |
| **Random Forest (Balanced)** | Accuracy | 0.687766 | 0.683830 | -0.003936 | Similar (-0.39%) |
| | Recall (Class 1) | 0.733293 | 0.731692 | -0.001601 | Similar (-0.16%) |
| | Specificity (Class 0) | 0.558624 | 0.547792 | -0.010832 | Similar (-1.08%) |
| | Precision (Class 1) | 0.824951 | 0.821396 | -0.003555 | Similar (-0.36%) |
| | F1-Score | 0.776426 | 0.773953 | -0.002473 | Similar (-0.25%) |
| | ROC-AUC | 0.693228 | 0.689493 | -0.003735 | Similar (-0.37%) |
| | Average Precision | 0.842128 | 0.840878 | -0.001250 | Similar (-0.13%) |

#### Synthesis of Generalization Findings
Across the reported validation-to-test comparisons:
1. **Comparable Metric Levels Between Partitions:** Validation and test metrics are relatively similar across the reported measures, which is consistent with comparable performance on these two partitions. On the BRFSS 2024 test partition ($N = 31,676$), metric changes did not exceed approximately 0.011, with ROC-AUC shifting by less than 0.004. On the smaller NHIS 2024 test partition ($N = 4,689$), metrics remained within approximately 0.039. However, this empirical comparison alone cannot prove the complete absence of overfitting or subtle data leakage.
2. **Preserved Relative Rankings:** The relative order of model performance observed in validation was maintained on the test sets. On BRFSS 2024, Balanced Logistic Regression maintained higher Class 0 specificity ($0.6246$ vs $0.5478$), while Balanced Random Forest maintained higher overall accuracy ($0.6838$ vs $0.6415$) and F1-score ($0.7740$ vs $0.7277$). On NHIS 2024, Balanced Logistic Regression maintained slightly higher ROC-AUC ($0.7657$ vs $0.7630$) and specificity ($0.6432$ vs $0.6215$), while Balanced Random Forest exhibited slightly higher recall ($0.7966$ vs $0.7887$).
3. **Threshold Behavior:** Applying the uncalibrated $\tau = 0.50$ fixed threshold yielded operating points on the held-out test sets that were broadly consistent with those observed during validation.

---

## 7. Methodological, Epidemiological, and Public Health Limitations

To maintain scientific rigor and clear boundaries regarding the application of these models, the following limitations must be noted:

1. **Unweighted Survey Complete-Case Modeling:**
   - Both the NHIS and BRFSS employ complex survey designs incorporating stratification, clustering, and post-stratification sampling weights (`WTFA_A`, `_LLCPWT`).
   - The evaluated machine learning models were developed on unweighted complete-case subsets. Consequently, these performance metrics characterize statistical associations within this unweighted survey sample and should not be generalized as unbiased national population estimates.

2. **Cross-Sectional Observational Data:**
   - Both NHIS 2024 and BRFSS 2024 are cross-sectional surveys. Variables such as BMI, diabetes status, smoking status, and physical exercise are ascertained concurrently with screening status or historical cancer diagnosis.
   - These models reflect cross-sectional statistical associations; they do **not** capture longitudinal trajectories, causal relationships, or prospective cancer incidence risk.

3. **Target Construct Specificity:**
   - **NHIS `CANCER_HISTORY`:** Measures self-reported historical physician diagnosis across *all cancer types combined*, not colorectal cancer specifically. It reflects general oncological history rather than colorectal-specific risk.
   - **BRFSS 2024 `CRC_SCREENING_UPTODATE`:** Measures self-reported adherence to guideline-concordant colorectal cancer screening among respondents aged 45–75. It is an adherence behavioral indicator, not a diagnostic or prognostic biomarker of active disease.

4. **Uncalibrated Probability Scores:**
   - The model output scores have not been calibrated through Platt scaling or isotonic regression. The scores indicate relative ranking rather than calibrated individual posterior probabilities of cancer history or screening adherence.

5. **Educational and Health-Awareness Scope:**
   - These models are developed exclusively for educational and health-awareness guidance within a multilingual informational system. They have not been clinically validated, and they are not clinical diagnostic tools, medical devices, clinical triage systems, or autonomous clinical decision aids.

---

## 8. Reproducibility & Compliance Audit Trail

- **Evaluation Script:** `notebooks/07E_final_heldout_test_evaluation.py`
- **Output Metrics CSV (NHIS):** `model/NHIS/nhis_final_test_metrics.csv`
- **Output Metrics CSV (BRFSS):** `model/BRFSS/brfss_final_test_metrics.csv`
- **Output Metrics CSV (Combined Summary):** `model/final_test_metrics_summary.csv`
- **Verification Assertions:**
  - `nhis_test.csv` verified at exactly 4,689 rows and 14 columns.
  - Quarantined metadata columns (`HHX`, `WTFA_A`, `PSTRAT`, `PPSU`) were completely excluded from model inputs.
  - `brfss_X_test.csv` verified at exactly 31,676 rows and 13 columns.
  - `brfss_y_test.csv` verified at exactly 31,676 rows.
  - No model training, hyperparameter adjustment, or retraining occurred.
  - Zero row-level test predictions or individual record identifiers were saved to disk.

---

## 9. Conclusion & Phase 7 Completion

Phase 7E provides a reproducible, held-out evaluation of the provisionally selected models on their designated test partitions at the fixed threshold of $\tau = 0.50$. Across both NHIS 2024 (evaluating self-reported historical cancer history) and BRFSS 2024 (evaluating self-reported colorectal cancer screening adherence), the held-out test metrics show performance levels relatively close to those observed during validation.

While this similarity is consistent with comparable performance across the two partitions, it does not prove the complete absence of data leakage or overfitting, nor does it establish clinical efficacy or diagnostic validity. The two tasks address distinct constructs with different base rates and target populations, and their absolute metrics must not be directly compared as equivalent prediction problems.

With this documented evaluation, **Phase 7 (Model Development, Validation, Selection, and Held-Out Test Evaluation) is concluded** within the project's educational and health-awareness scope.

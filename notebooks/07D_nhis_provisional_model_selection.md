# Phase 7D — Step 4: Provisional NHIS Model Selection Report

**Project Title:** Multilingual Deep Learning-Based Multi-Cancer Health Awareness and Colorectal Guidance System
**Document:** `notebooks/07D_nhis_provisional_model_selection.md`
**Phase:** Phase 7D — Step 4: Provisional NHIS Model Selection
**Audited Dataset:** National Health Interview Survey (NHIS) 2024 Sample Adult (`datasets/NHIS/processed/`)
**Execution Date:** November 2026
**Status:** **Provisional NHIS Model Selection Completed — Primary & Secondary Candidates Formulated**

---

## 1. Objective & Scope

The objective of Phase 7D Step 4 is to conduct a transparent, documented, evidence-based provisional selection of a machine learning classifier for the **Cancer Health Awareness Component** of our multilingual health system, using the preprocessed **NHIS 2024 Sample Adult dataset**.

This selection evaluates the five previously trained NHIS models and the empirical majority-class baseline using the independently audited validation results from:
- `model/NHIS/nhis_model_comparison.csv`
- `model/NHIS/model_configs.json`
- `notebooks/07A_nhis_model_validation_report.md`

- `notebooks/07D_nhis_model_selection_readiness_audit.md`

### Scope & Role of the Target:
- **Target Variable:** `CANCER_HISTORY` ($1 = \text{historical self-reported physician diagnosis of cancer}$, $0 = \text{no reported cancer history}$).
- **Target Context:** Captures retrospective medical history and past diagnostic awareness. It is **NOT** a diagnosis of active malignant disease, does **NOT** distinguish active vs. remitted cancer, and does **NOT** predict future cancer onset or individual oncological risk.
- **Fixed Operating Threshold:** Evaluation is conducted at the default decision threshold of **$\tau = 0.50$**. In accordance with protocol, threshold tuning and post-hoc probability calibration are not performed in this phase.
- **Provisional Nature:** This selection is strictly provisional and comparative among baseline machine learning models. Final model confirmation and unbiased testing are reserved for Phase 7E on the held-out test partition.
- **Test Quarantine:** The held-out test partition (`nhis_test.csv`, $N = 4,689$) was not accessed, loaded, or evaluated.

---

## 2. Dataset & Validation Cohort Description

The evaluation was conducted on the independently verified NHIS 2024 validation dataset (`datasets/NHIS/processed/nhis_val.csv`):
- **Total Validation Records:** Exactly **$4,689$**.
- **Target Class Distribution:**
  - **Class 1 (Historical Cancer History):** $640$ records (**$13.6490\%$**).
  - **Class 0 (No Reported Cancer History):** $4,049$ records (**$86.3510\%$**).
  - **Imbalance Ratio:** Approximately $1 : 6.33$ (negative class is the dominant majority at $86.35\%$).

### Feature Schema (9 Approved Predictors):
Models were evaluated strictly on the 9 approved input features in their exact specified order:
1. `AGE_SCALED`: Continuous chronological age standardized on Train ($\mu = 53.305548, \sigma = 18.646328$).
2. `SEX_FEMALE`: Binary indicator ($1 = \text{Female}, 0 = \text{Male}$; Reference: Male).
3. `DIABETES`: Binary indicator ($1 = \text{Diagnosed Diabetes}, 0 = \text{No reported diabetes}$).
4. `BMI_UNDERWEIGHT`: Binary indicator ($1$ if $\text{BMI} < 18.5$, $0$ otherwise).
5. `BMI_OVERWEIGHT`: Binary indicator ($1$ if $25.0 \le \text{BMI} < 30.0$, $0$ otherwise).
6. `BMI_OBESE`: Binary indicator ($1$ if $\text{BMI} \ge 30.0$, $0$ otherwise; Reference: Normal Weight).
7. `SMK_CURRENT_EVERYDAY`: Binary indicator ($1$ if everyday cigarette smoker, $0$ otherwise).
8. `SMK_CURRENT_SOMEDAY`: Binary indicator ($1$ if someday cigarette smoker, $0$ otherwise).
9. `SMK_FORMER`: Binary indicator ($1$ if former cigarette smoker, $0$ otherwise; Reference: Never Smoker).

Complex survey design variables (`HHX`, `WTFA_A`, `PSTRAT`, `PPSU`) were quarantined from model inputs.

---

## 3. Candidate Model Overview

Five candidate models trained in Phase 7A were evaluated alongside the empirical majority-class baseline:
1. **Majority Class Baseline:** Unconditional control baseline predicting Class 0 for every record.
2. **Logistic Regression (Standard):** Linear log-odds classifier with L2 penalty, unweighted loss (`class_weight=None`).
3. **Logistic Regression (Balanced):** Linear log-odds classifier with L2 penalty, inverse-frequency class weighting (`class_weight='balanced'`).
4. **Random Forest (Standard):** Ensemble of 100 decision trees (`max_depth=10`, `min_samples_leaf=5`), unweighted loss (`class_weight=None`).
5. **Random Forest (Balanced):** Ensemble of 100 decision trees (`max_depth=10`, `min_samples_leaf=5`), inverse-frequency class weighting (`class_weight='balanced'`).
6. **MLP Classifier (Interim Baseline):** Scikit-learn neural network baseline with two dense hidden layers ($64, 32$), Adam optimizer, and internal $10\%$ early stopping ($2,188$ records holdout).

---

## 4. Detailed Validation Metric Comparison

The independently audited validation results evaluated on `nhis_val.csv` ($N = 4,689$) at threshold $\tau = 0.50$ are summarized below:

| Model | Class Weighting | Accuracy | Precision (Class 1) | Recall / Sens. (Class 1) | Specificity (Class 0) | Precision (Class 0) | F1-Score | ROC-AUC | Average Precision (AP) | Serialized Size |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Majority Class Baseline** | N/A (Always 0) | $0.863510$ | $0.000000^*$ | $0.000000$ | $1.000000$ | $0.863510$ | $0.000000$ | $0.500000$ | $0.136490$ | — |
| **Logistic Regression (Standard)** | None | $0.863510$ | $0.000000^*$ | $0.000000$ | $1.000000$ | $0.863510$ | $0.000000$ | **$0.773633$** | $0.309775$ | **1,327 B** |
| **Logistic Regression (Balanced)** | `balanced` | $0.670505$ | **$0.257373$** | **$0.750000$** | $0.657940$ | $0.943343$ | **$0.383234$** | $0.773491$ | $0.309177$ | **1,343 B** |
| **Random Forest (Standard)** | None | $0.863084$ | $0.476190$ | $0.031250$ | $0.994567$ | $0.866581$ | $0.058651$ | $0.764694$ | $0.316483$ | 5.17 MB |
| **Random Forest (Balanced)** | `balanced` | $0.651098$ | $0.247208$ | **$0.760938$** | $0.633737$ | **$0.943729$** | $0.373180$ | $0.765282$ | $0.315314$ | 5.22 MB |
| **MLP Classifier (Interim Baseline)** | None | $0.863510$ | $0.000000^*$ | $0.000000$ | $1.000000$ | $0.863510$ | $0.000000$ | $0.768970$ | **$0.319269$** | 74.7 KB |

*\*Zero-Division Precision Note: For the Majority Baseline, Standard Logistic Regression, and Interim MLP, the model predicts Class 0 for every record ($TP = 0, FP = 0$). Consequently, Class 1 Precision has a denominator of zero ($0 / 0$) and is mathematically undefined; $0.000000$ is the standard `zero_division=0` software reporting convention.*

---

## 5. Confusion Matrix Interpretation

The exact cell counts on the validation cohort ($N = 4,689$, comprising $4,049$ negative cases and $640$ positive cases) are presented below:

| Model | True Negatives ($TN$) | False Positives ($FP$) | False Negatives ($FN$) | True Positives ($TP$) | Total Predicted Positives | Total Predicted Negatives |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Majority Baseline** | 4,049 | 0 | 640 | 0 | 0 | 4,689 |
| **Logistic Regression (Standard)** | 4,049 | 0 | 640 | 0 | 0 | 4,689 |
| **Logistic Regression (Balanced)** | 2,664 | 1,385 | 160 | **480** | 1,865 | 2,824 |
| **Random Forest (Standard)** | 4,027 | 22 | 620 | 20 | 42 | 4,647 |
| **Random Forest (Balanced)** | 2,566 | 1,483 | 153 | **487** | 1,970 | 2,719 |
| **MLP Classifier (Interim Baseline)** | 4,049 | 0 | 640 | 0 | 0 | 4,689 |

### Detailed Confusion Matrix Insights:
1. **Default Threshold Suppression in Standard Estimators:**
   Because positive cancer history is rare ($13.65\%$), unweighted estimators output raw probability scores that reflect the empirical base rate. At $\tau = 0.50$, predicted probabilities rarely cross the threshold:
   - Standard Logistic Regression and Interim MLP predict Class 0 for all $4,689$ records ($TP = 0, FP = 0$). While reporting an apparent accuracy of $86.3510\%$, their sensitivity is $0.000000$, rendering them behaviorally identical to the naive majority baseline at this fixed threshold.
   - Standard Random Forest predicts positive for only 42 individuals, capturing just 20 true positives ($3.125\%$ sensitivity) while missing 620 actual positive cases ($FN = 620$).
2. **Balanced Model Operating Point:**
   Inverse frequency weighting ($w_1 \approx 3.66, w_0 \approx 0.58$) penalizes false negatives proportionally higher:
   - **Balanced Logistic Regression:** Captures $480$ of $640$ positive cases ($75.00\%$ recall) and correctly identifies $2,664$ negative cases ($65.79\%$ specificity), with $1,385$ false positives and $160$ false negatives.
   - **Balanced Random Forest:** Captures $487$ of $640$ positive cases ($76.09\%$ recall) and correctly identifies $2,566$ negative cases ($63.37\%$ specificity), with $1,483$ false positives and $153$ false negatives.

---

## 6. Class Imbalance & Threshold-Independent Analysis

### A. The Accuracy Paradox in Low-Prevalence Classification
In an imbalanced survey dataset where the positive class comprises only $13.65\%$ of cases, **overall accuracy is a misleading metric**:
- A trivial majority classifier achieves $86.35\%$ accuracy while detecting zero positive cases.
- **Standard Logistic Regression** and **Interim MLP** both achieve an apparent accuracy of $86.35\%$, but each predicts zero positive cases at threshold $\tau = 0.50$ ($TP = 0, FP = 0, FN = 640$), resulting in $0.0\%$ sensitivity.
- **Standard Random Forest** predicts 42 positive cases, of which 20 are true positives ($TP = 20, FP = 22, FN = 620$), yielding a recall of only $3.125\%$ ($20 / 640$) and a precision of $47.62\%$ ($20 / 42$). While it detects a small number of positive cases, its sensitivity is very low, missing $620$ of the $640$ historical cancer cases.
- Conversely, balanced models report lower overall accuracy ($65.11\% - 67.05\%$) because they accept false positives ($1,385 - 1,483$) in order to capture approximately three-quarters of all positive cases ($480 - 487$ true positives, $75.00\% - 76.09\%$ sensitivity).

### B. Threshold-Independent Discrimination
Evaluating candidates across all operating thresholds reveals consistent, moderate discrimination:
- **ROC-AUC:** Logistic Regression achieves the highest discrimination (**$0.7736$** Standard, **$0.7735$** Balanced), closely followed by Interim MLP (**$0.7690$**) and Random Forest (**$0.7653$** Balanced, **$0.7647$** Standard).
- **Average Precision (AP):** Interim MLP achieved the highest AP (**$0.3193$**), followed by Random Forest (**$0.3165$** Standard, **$0.3153$** Balanced) and Logistic Regression (**$0.3098$** Standard, **$0.3092$** Balanced). All trained models substantially exceed the naive baseline prevalence of **$0.1365$** by more than double.

> [!NOTE]
> **Interim MLP Trade-Off:**
> Although the interim MLP achieved the highest Average Precision ($0.3193$) and solid ROC-AUC ($0.7690$), its zero recall ($0.000000$) at the fixed $\tau = 0.50$ operating threshold means it predicts zero positive cases in practice. Without threshold adjustment or class weighting, it cannot function as an effective awareness classifier at the standard threshold.

---

## 7. Model Complexity & Interpretability

| Model | Architecture | Hyperparameters | Model Size | Parameter Interpretability |
| :--- | :--- | :--- | :---: | :--- |
| **Logistic Regression (Balanced)** | Linear model with L2 regularization | `solver='lbfgs'`, `max_iter=1000`, `class_weight='balanced'` | **1,343 bytes** | **High:** Inspectable parametric log-odds coefficients ($\beta$) providing directional weights conditional on predictors. |
| **Random Forest (Balanced)** | Non-linear ensemble of 100 decision trees | `n_estimators=100`, `max_depth=10`, `min_samples_leaf=5`, `class_weight='balanced'` | **5.22 MB** | **Moderate:** Opaque ensemble logic; feature importance available via Gini impurity decrease (MDI). |
| **MLP Classifier (Interim Baseline)** | Multi-layer perceptron (interim scikit-learn) | `hidden_layer_sizes=(64, 32)`, `activation='relu'`, `solver='adam'`, `early_stopping=True` | **74.7 KB** | **Low:** Multi-layer non-linear weights without direct parameter interpretability. |

- **Storage Footprint:** Balanced Logistic Regression ($1,343$ bytes) is approximately **$3,888\times$ smaller** than Balanced Random Forest ($5,222,393$ bytes), offering minimal storage requirements and potentially lower deployment overhead.
- **Parametric Transparency:** Logistic regression provides directly inspectable coefficients, whereas tree ensembles and neural networks function as non-linear or black-box models.

---

## 8. Primary and Secondary Model Rationale

Based on the multi-criteria evaluation framework, the following provisional recommendations are established:

```
================================================================================
                    PROVISIONAL NHIS MODEL SELECTION
================================================================================
  PROVISIONAL PRIMARY CANDIDATE   : Logistic Regression (Balanced)
    Artifact Path                 : model/NHIS/logistic_regression_balanced.joblib
    Architecture                  : Logistic Regression (solver='lbfgs', max_iter=1000)
    Class Weighting               : balanced (w1 ≈ 3.66, w0 ≈ 0.58)
    Validation Recall / Sens.     : 75.0000% (480 / 640 historical cases captured)
    Validation Specificity (TNR)  : 65.7940% (2,664 / 4,049 negative cases identified)
    Validation Class 1 Precision  : 25.7373% (480 / 1,865)
    Validation Class 0 Precision  : 94.3343% (2,664 / 2,824)
    Validation F1-Score           : 0.383234 (Highest among all candidates at tau=0.50)
    Validation ROC-AUC / AP       : 0.773491 / 0.309177
    Serialized Model Size         : 1,343 bytes

  PROVISIONAL SECONDARY CANDIDATE : Random Forest (Balanced)
    Artifact Path                 : model/NHIS/random_forest_balanced.joblib
    Architecture                  : Random Forest (100 trees, max_depth=10, min_samples_leaf=5)
    Class Weighting               : balanced
    Validation Recall / Sens.     : 76.0938% (487 / 640 historical cases captured)
    Validation Specificity (TNR)  : 63.3737% (2,566 / 4,049 negative cases identified)
    Validation Class 1 Precision  : 24.7208% (487 / 1,970)
    Validation Class 0 Precision  : 94.3729% (2,566 / 2,719)
    Validation F1-Score           : 0.373180
    Validation ROC-AUC / AP       : 0.765282 / 0.315314
    Serialized Model Size         : 5,222,393 bytes (5.22 MB)
================================================================================
```

### A. Justification for Primary Selection: Logistic Regression (Balanced)
1. **Discrimination Ranking and Operating-Point Utility:**
   Evaluating threshold-independent discrimination across candidate models reveals the following exact ROC-AUC values:
   - **Standard Logistic Regression:** ROC-AUC **$0.773633$** (highest overall).
   - **Balanced Logistic Regression:** ROC-AUC **$0.773491$** (highest among balanced candidates).
   - **Interim MLP:** ROC-AUC **$0.768970$**.
   - **Balanced Random Forest:** ROC-AUC **$0.765282$**.

   While Standard Logistic Regression has a marginally higher ROC-AUC ($0.773633$ vs. $0.773491$), it predicts zero positive cases at the fixed $0.50$ threshold ($0.0\%$ sensitivity). Balanced Logistic Regression is preferred as the primary candidate because its operating-point performance—including a sensitivity of $75.00\%$, specificity of $65.79\%$, and an F1-score of $0.3832$—is more useful for the project's comparative classification objective than an unweighted model that detects no positive cases.
2. **Balanced Operating Trade-Off at $\tau = 0.50$:** Captures three-quarters (**$75.00\%$**) of all historical cancer cases ($480 / 640$) while correctly identifying nearly two-thirds (**$65.79\%$**) of negative respondents ($2,664 / 4,049$).
3. **Highest F1-Score:** Produces the highest F1-score (**$0.3832$**) among all evaluated candidates at $\tau = 0.50$.
4. **Higher Specificity & Fewer False Positives:** Compared to Balanced Random Forest, Balanced Logistic Regression has higher specificity ($65.79\%$ vs. $63.37\%$) and yields $98$ fewer false positives ($1,385$ vs. $1,483$).
5. **Parametric Transparency:** Inspectable log-odds parameters ($\beta$) provide direct information about the associations represented by its fitted linear log-odds formulation.
6. **Ultra-Compact Deployment Profile:** The serialized artifact is only **$1,343$ bytes**, facilitating lightweight deployment.

### B. Justification for Secondary Selection: Random Forest (Balanced)
1. **Marginally Higher Sensitivity:** Captures **$76.09\%$** of historical cancer cases ($487 / 640$), capturing 7 additional true positives compared to Balanced Logistic Regression.
2. **Strong Non-Linear Alternative:** Provides a robust non-linear ensemble baseline that accounts for potential non-linear feature interactions without manual feature engineering.
3. **Solid Global Metrics:** Achieves competitive ROC-AUC ($0.7653$) and Average Precision ($0.3153$).
4. **Reason for Secondary Placement:** Lower specificity ($63.37\%$ vs. $65.79\%$), lower Class 1 precision ($24.72\%$ vs. $25.74\%$), lower F1-score ($0.3732$ vs. $0.3832$), and a substantially larger file size ($5.22$ MB vs. $1,343$ bytes, ~3,888× larger).

### C. Reasons for Rejecting Other Candidates as Primary Choices
- **Majority Class Baseline:** Unconditional control baseline with zero discrimination ($\text{ROC-AUC} = 0.50$) and zero recall ($0.0\%$).
- **Logistic Regression (Standard):** Fails to predict a single positive case at $\tau = 0.50$ ($0.0\%$ sensitivity, $TP = 0, FP = 0, FN = 640$), despite having the highest overall ROC-AUC ($0.773633$).
- **Random Forest (Standard):** Predicts 42 positive cases, of which 20 are true positives, giving $3.125\%$ recall ($20 / 640$) and $47.62\%$ precision ($20 / 42$). While it detects a small number of positive cases, its sensitivity is very low, missing $620$ historical cancer cases ($FN = 620$).
- **MLP Classifier (Interim Baseline):** Predicts zero positive cases at $\tau = 0.50$ ($0.0\%$ sensitivity, $TP = 0, FP = 0, FN = 640$), despite achieving the highest Average Precision ($0.319269$). Additionally, it is an interim scikit-learn implementation rather than a complete deep learning architecture.

---

## 9. Limitations & Scientific Boundaries

> [!CAUTION]
> **Strict Clinical and Methodological Boundaries:**
> 1. **Retrospective Target Meaning:** The target `CANCER_HISTORY` captures whether an adult respondent has ever received a physician diagnosis of cancer. It must **never** be interpreted, presented, or deployed as:
>    - Diagnosing current or active malignant disease.
>    - Predicting individual future cancer onset, susceptibility, or risk.
>    - Providing individualized clinical or oncological guidance.
> 2. **Provisional Status — Not a Final Clinical Model:** This selection is provisional and comparative across baseline models evaluated on an unweighted survey validation cohort. It does not establish clinical utility or diagnostic accuracy.
> 3. **Fixed Threshold Dependency:** Metrics reflect the uncalibrated default threshold $\tau = 0.50$. Systematic threshold optimization (e.g., Youden's Index or cost-sensitive threshold analysis) has not been performed and would require a dedicated validation study.
> 4. **Uncalibrated Model Scores:** Predicted scores from class-weighted estimators reflect modified optimization penalties and do not represent calibrated posterior event rates without formal post-hoc recalibration.
> 5. **Cross-Sectional Non-Causality:** NHIS 2024 is a cross-sectional survey. Model coefficients reflect empirical correlations and do not demonstrate biological etiology or causal mechanisms.
> 6. **Unweighted ML vs. Complex Survey Design:** Models were fitted on unweighted complete cases without survey weights (`WTFA_A`), strata (`PSTRAT`), or clustering (`PPSU`). They do not represent design-corrected, nationally representative population prevalence estimates.
> 7. **Interim MLP Baseline Disclosure:** The MLP model is strictly an interim scikit-learn `MLPClassifier` baseline, not a deep learning model trained with TensorFlow, Keras, or PyTorch.

---

## 10. Test-Set Quarantine Confirmation

The held-out test partition remained strictly protected throughout this selection process:
- **Test File:** `datasets/NHIS/processed/nhis_test.csv` ($N = 4,689$).
- **Quarantine Status:** The test dataset was **never opened, read, loaded, inspected, or evaluated** in Phase 7D.
- **Reservation for Phase 7E:** Final unbiased model confirmation and testing across both NHIS and BRFSS components are strictly reserved for **Phase 7E (Final Held-Out Test Evaluation)**. Phase 7E has not started.

---

## 11. Formal Provisional Selection Decision

```
================================================================================
               PHASE 7D STEP 4 PROVISIONAL SELECTION DECISION
================================================================================
  Component                        : NHIS Historical Cancer Health Awareness
  Provisional Primary Candidate    : Logistic Regression (Balanced)
    Artifact Path                  : model/NHIS/logistic_regression_balanced.joblib
  Provisional Secondary Candidate  : Random Forest (Balanced)
    Artifact Path                  : model/NHIS/random_forest_balanced.joblib
  Selection Rationale              : Highest ROC-AUC among balanced candidates (0.7735),
                                     highest F1-score (0.3832), 75.00% sensitivity, 65.79%
                                     specificity, inspectable log-odds parameters, ultra-compact
                                     storage footprint (1,343 bytes).
  Final Confirmation Status        : RESERVED FOR PHASE 7E (Held-Out Test Set)
================================================================================
```

Phase 7D Step 4 provisional NHIS model selection is complete. No further actions or phase transitions will occur until explicit user review and approval.

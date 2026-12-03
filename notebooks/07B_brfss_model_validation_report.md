# Phase 7B: BRFSS 2024 Model Training and Validation Report

**Project Title:** Multilingual Deep Learning-Based Multi-Cancer Health Awareness and Colorectal Guidance System
**Document:** `notebooks/07B_brfss_model_validation_report.md`
**Phase:** Phase 7B — Step 2: BRFSS 2024 Model Training and Validation
**Audited Dataset:** CDC Behavioral Risk Factor Surveillance System (BRFSS) 2024 (`datasets/BRFSS/processed/`)
**Execution Script:** `notebooks/07_brfss_model_training.py`
**Execution Date:** November 2026
**Status:** **Phase 7B Step 2 Completed — Baseline Models Validated and Serialized**

---

## 1. Executive Summary

Phase 7B establishes baseline machine learning classifiers for the **Colorectal Cancer Screening Guidance Component** of our multilingual health system using the preprocessed **CDC BRFSS 2024 dataset**. Models were trained on the training partition ($N = 147,818$) and evaluated **strictly on the independent validation partition ($N = 31,675$)**:

1. **Majority-Class Baseline** (Empirical control predicting always $1$)
2. **Logistic Regression** (Standard unweighted and Balanced class-weighting)
3. **Random Forest Classifier** (Standard unweighted and Balanced class-weighting)
4. **Multi-Layer Perceptron (MLP)** (Interim Scikit-Learn baseline with internal training-subset early stopping; TensorFlow confirmed as uninstalled in the active virtual environment)

### Target Formulation & Class Distribution:
- **Target Variable:** `CRC_SCREENING_UPTODATE` ($1 = \text{Up-to-Date with USPSTF Colorectal Cancer Screening Guidelines}$, $0 = \text{Not Up-to-Date}$).
- **Target Meaning:** Strictly preventive screening adherence per clinical guidelines. This target **does not represent cancer diagnosis, the presence or absence of active malignancy, or future cancer risk**.
- **Class Distribution:** Unlike NHIS (where positive cancer history is the minority class at $13.65\%$), in BRFSS the adherent class is the **majority class ($73.94\%$ validation prevalence, $23,419 / 31,675$)**, with non-adherent respondents comprising the minority class ($26.06\%, 8,256 / 31,675$).

### Key Validation Findings:
- **Majority-Class Baseline Dynamics:** A naive baseline predicting $1$ (Up-to-Date) for all individuals achieves an apparent accuracy of **$73.94\%$**, recall of **$1.0000$**, precision of **$0.7394$**, and specificity of **$0.0000$** ($0 / 8,256$ non-adherent cases identified), with an Average Precision (AP) equal to the sample prevalence (**$0.7394$**).
- **Default Operating Point of Standard Unweighted Models:** At the default classification threshold of $\tau = 0.50$, standard unweighted models (Standard Logistic Regression, Standard Random Forest, and MLP) predict adherence for the overwhelming majority of respondents ($95.1\% - 97.0\%$ recall). However, their specificity (True Negative Rate, detecting actual non-adherent individuals) is low ($13.24\%$ for LR Standard, $18.16\%$ for RF Standard, and $21.31\%$ for MLP).
- **Impact of Balanced Class-Weighting:** Class weighting adjusts the training loss function by penalizing misclassifications inversely proportional to class frequencies ($w_0 \approx 1.919, w_1 \approx 0.676$). This modifies the fitted decision function and changes the predicted-score distribution, offering a different classification trade-off:
  - **Logistic Regression (Balanced)** at $\tau = 0.50$ yields a specificity (True Negative Rate) of **$63.34\%$** ($5,229 / 8,256$ actual non-adherent respondents correctly identified), a sensitivity (recall) of **$65.03\%$** ($15,230 / 23,419$ actual up-to-date respondents identified), a Class 1 precision of **$83.42\%$** ($15,230 / [15,230 + 3,027]$ for up-to-date predictions), a Class 0 precision of **$38.97\%$** ($5,229 / [5,229 + 8,189]$ for non-adherent predictions), and an F1-Score of **$0.7309$**.
  - **Random Forest (Balanced)** at $\tau = 0.50$ yields a specificity of **$55.86\%$** ($4,612 / 8,256$ actual non-adherent respondents correctly identified), a sensitivity of **$73.33\%$** ($17,173 / 23,419$ actual up-to-date respondents identified), a Class 1 precision of **$82.50\%$** ($17,173 / [17,173 + 3,644]$ for up-to-date predictions), a Class 0 precision of **$42.48\%$** ($4,612 / [4,612 + 6,246]$ for non-adherent predictions), and an F1-Score of **$0.7764$**.
- **Threshold-Independent Discriminative Performance:**
  - **ROC-AUC:** All trained models demonstrate modest discrimination within a tight range of **$0.6906$ to $0.6954$** on this validation dataset (MLP: $0.6954$, RF Standard: $0.6939$, RF Balanced: $0.6932$, LR Balanced: $0.6908$, LR Standard: $0.6906$).
  - **Average Precision (AP):** Evaluated strictly via `average_precision_score`, all trained models achieve Average Precision values between **$0.8388$ and $0.8428$** (MLP: $0.8428$, RF Standard: $0.8424$, RF Balanced: $0.8421$, LR Balanced: $0.8391$, LR Standard: $0.8388$), outperforming the naive positive prevalence baseline of **$0.7394$** by approximately $0.10$.
- **Model-Specific Feature Importance:** In fitted Random Forest models, continuous chronological age (`AGE_SCALED`, derived from `_AGE80`) has the highest model-specific Gini importance ($80.2\% - 81.0\%$ of impurity reduction), followed by current everyday smoking (`SMK_EVERYDAY`, $5.7\% - 6.3\%$) and physical exercise (`EXERCISE`, $3.3\% - 3.8\%$). Gini importance is tree-specific, sensitive to continuous variable splitting granularity, and does not demonstrate biological causation.
- **Strict Test Quarantine:** The held-out test partition (`brfss_test.csv`, `brfss_X_test.csv`, `brfss_y_test.csv`, $N = 31,676$) remained **completely unread, unloaded, uninspected, and quarantined** throughout this phase.
- **Provisional Status:** In accordance with protocol, **no final selected model is declared in this report**. Observations remain strictly provisional and comparative across baseline candidates.

---

## 2. Dataset and Target Description

### A. Data Origin & Preprocessing Heritage
The data originate from the Centers for Disease Control and Prevention (CDC) **2024 Behavioral Risk Factor Surveillance System (BRFSS)**. Preprocessing, recoding, split generation, and feature standardization were executed and audited in:
- Script: `notebooks/05_brfss_preprocessing.py`
- Preprocessing Report: `notebooks/05_brfss_preprocessing_report.md`
- Final Readiness Audit: `notebooks/06_final_preprocessing_readiness_audit.md`
- Pre-Training Readiness Verification: `notebooks/07B_brfss_pretraining_readiness_audit.md`

### B. Target Variable: `CRC_SCREENING_UPTODATE`
The classification target was constructed directly from the CDC calculated variable `_CRCREC3` (Colorectal cancer screening recommendations received). In BRFSS 2024, `_CRCREC3` operationalizes the United States Preventive Services Task Force (USPSTF) guidelines for adults aged 45 to 75:
- **Class 1 (Up-to-Date):** Respondent has received recommended colorectal cancer screening within guidelines (colonoscopy within 10 years, sigmoidoscopy within 5 years, stool DNA-FIT within 3 years, annual FIT/FOBT, or CT colonography within 5 years).
- **Class 0 (Not Up-to-Date / Non-Adherent):** Respondent has never had a colorectal cancer screening examination or is overdue for routine screening beyond guideline intervals.

> [!IMPORTANT]
> **Clinical Target Clarification:**
> `CRC_SCREENING_UPTODATE` is an indicator of **preventive healthcare utilization and guideline adherence**. It is **NOT** a marker of active colorectal cancer, neoplasm presence, polyp detection, oncological diagnosis, or future oncological risk.

---

## 3. Dataset Partitions and Split Dimensions

The BRFSS 2024 complete-case analytical cohort ($N = 211,169$) was partitioned using stratified random sampling ($70\% / 15\% / 15\%$, random seed 42) during Phase 6C:

| Partition | Total Records | Up-to-Date ($Y=1$) | Up-to-Date (%) | Not Up-to-Date ($Y=0$) | Not Up-to-Date (%) | Role in Phase 7B |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **Training Set (`brfss_train.csv`)** | $147,818$ | $109,312$ | $73.9504\%$ | $38,506$ | $26.0496\%$ | Model fitting |
| **Validation Set (`brfss_val.csv`)** | $31,675$ | $23,419$ | $73.9353\%$ | $8,256$ | $26.0647\%$ | Model comparison and validation |
| **Test Set (`brfss_test.csv`)** | $31,676$ | *Quarantined* | *Quarantined* | *Quarantined* | *Quarantined* | **STRICTLY QUARANTINED (Unaccessed)** |
| **Complete Analytical Cohort** | **$211,169$** | **$156,163$** | **$73.9517\%$** | **$55,006$** | **$26.0483\%$** | Upstream complete cases |

### Test Quarantine Confirmation:
All three test partition files (`brfss_test.csv`, `brfss_X_test.csv`, and `brfss_y_test.csv`) were verified for file existence and line-count integrity ($31,677$ lines each) during Phase 7B Step 1. In Phase 7B Step 2, **no test file was opened, loaded into memory, read, or evaluated**. Test evaluation is strictly quarantined until Phase 7E.

---

## 4. Input Feature List (13 Verified Features)

Models were trained and evaluated on strictly the **13 approved input features** in their exact specified order. All survey metadata columns (`_STATE`, `SEQNO`, `_LLCPWT`, `_STSTR`, `_PSU`, `COMPOSITE_ID`) and the target column were excluded from feature matrices:

| Feature Index | Feature Name | Variable Type | Source / Derivation | Coding & Reference Specification |
| :---: | :--- | :--- | :--- | :--- |
| **1** | `AGE_SCALED` | Continuous (Standardized) | `_AGE80` (single-year age, 45–75) | Standardized strictly on Training set ($\mu = 61.40750112, \sigma = 8.65400316$). Continuous standardized age. |
| **2** | `SEX_MALE` | Binary Dummy | `_SEX` | $1 = \text{Male}, 0 = \text{Female}$ |
| **3** | `SEX_FEMALE` | Binary Dummy | `_SEX` | $1 = \text{Female}, 0 = \text{Male}$ |
| **4** | `BMI_UNDERWEIGHT` | Binary Dummy | `_BMI5CAT` | $1$ if $\text{BMI} < 18.5$, $0$ otherwise |
| **5** | `BMI_NORMAL` | Binary Dummy | `_BMI5CAT` | $1$ if $18.5 \le \text{BMI} < 25.0$, $0$ otherwise |
| **6** | `BMI_OVERWEIGHT` | Binary Dummy | `_BMI5CAT` | $1$ if $25.0 \le \text{BMI} < 30.0$, $0$ otherwise |
| **7** | `BMI_OBESE` | Binary Dummy | `_BMI5CAT` | $1$ if $\text{BMI} \ge 30.0$, $0$ otherwise |
| **8** | `SMK_EVERYDAY` | Binary Dummy | `_SMOKER3` | $1$ if Current Everyday Smoker, $0$ otherwise |
| **9** | `SMK_SOMEDAY` | Binary Dummy | `_SMOKER3` | $1$ if Current Someday Smoker, $0$ otherwise |
| **10** | `SMK_FORMER` | Binary Dummy | `_SMOKER3` | $1$ if Former Smoker, $0$ otherwise |
| **11** | `SMK_NEVER` | Binary Dummy | `_SMOKER3` | $1$ if Never Smoked, $0$ otherwise |
| **12** | `DIABETES` | Binary Indicator | `DIABETE4` | $1$ if Diagnosed Diabetes, $0$ otherwise |
| **13** | `EXERCISE` | Binary Indicator | `EXERANY2` | $1$ if reported physical activity/exercise in past 30 days other than regular job, $0$ otherwise |

### Pre-Training Feature Integrity Checks:
- `✓` Feature count: Exactly 13 columns in both `brfss_X_train.csv` and `brfss_X_val.csv`.
- `✓` Feature order: Exact order preserved as specified above.
- `✓` Missing values: Exactly $0$ `NaN` values across both $X$ matrices and $y$ vectors.
- `✓` No label or metadata leakage: Features contain only demographic, behavioral, and clinical covariates.

---

## 5. Model Configurations & Hyperparameters

Estimator configurations were initialized with fixed seeds (`random_state=42`) and saved to `model/BRFSS/model_configs.json`:

```json
{
  "Logistic Regression (Standard)": {
    "model_type": "LogisticRegression",
    "solver": "lbfgs",
    "max_iter": 1000,
    "class_weight": null,
    "random_state": 42
  },
  "Logistic Regression (Balanced)": {
    "model_type": "LogisticRegression",
    "solver": "lbfgs",
    "max_iter": 1000,
    "class_weight": "balanced",
    "random_state": 42
  },
  "Random Forest (Standard)": {
    "model_type": "RandomForestClassifier",
    "n_estimators": 100,
    "max_depth": 10,
    "min_samples_leaf": 5,
    "class_weight": null,
    "random_state": 42
  },
  "Random Forest (Balanced)": {
    "model_type": "RandomForestClassifier",
    "n_estimators": 100,
    "max_depth": 10,
    "min_samples_leaf": 5,
    "class_weight": "balanced",
    "random_state": 42
  },
  "MLP Classifier (Interim Baseline)": {
    "model_type": "MLPClassifier",
    "implementation": "scikit-learn (interim baseline)",
    "hidden_layer_sizes": [64, 32],
    "activation": "relu",
    "solver": "adam",
    "alpha": 0.001,
    "batch_size": 64,
    "learning_rate_init": 0.001,
    "max_iter": 200,
    "early_stopping": true,
    "validation_fraction": 0.1,
    "n_iter_no_change": 10,
    "random_state": 42
  }
}
```

---

## 6. Evaluation Methodology & Metric Definitions

All models were evaluated on the independent validation set ($N = 31,675$). Standard binary decisions were computed using the default operating threshold of **$\tau = 0.50$**.

### Mathematical Definitions:
- **Accuracy:** $\frac{TP + TN}{TP + TN + FP + FN}$
- **Class 1 Precision (Positive Predictive Value):** $\frac{TP}{TP + FP}$ (proportion of up-to-date predictions that are actual up-to-date cases)
- **Class 0 Precision (Negative Predictive Value):** $\frac{TN}{TN + FN}$ (proportion of non-adherent predictions that are actual non-adherent cases)
- **Recall / Sensitivity (True Positive Rate):** $\frac{TP}{TP + FN}$ (proportion of actual up-to-date respondents correctly identified)
- **Specificity (True Negative Rate):** $\frac{TN}{TN + FP}$ (proportion of actual non-adherent respondents correctly identified)
- **F1-Score (Class 1):** $\frac{2 \cdot \text{Precision} \cdot \text{Recall}}{\text{Precision} + \text{Recall}}$
- **ROC-AUC:** Area under the Receiver Operating Characteristic curve across continuous thresholds.
- **Average Precision (AP):** Calculated strictly using `sklearn.metrics.average_precision_score`, which performs exact step-wise integration across all distinct recall thresholds:
  $$\text{AP} = \sum_{n} (R_n - R_{n-1}) P_n$$
  *Methodological Note:* AP avoids the linear-interpolation overestimates of the trapezoidal rule (`auc(recall, precision)`). The empirical positive prevalence baseline for BRFSS validation data is **$0.7394$** ($23,419 / 31,675$).

---

## 7. Complete Validation Metrics Table

The complete comparative results evaluated on `brfss_val.csv` ($N = 31,675$) are presented below (saved to `model/BRFSS/brfss_model_comparison.csv`). Note that in standard binary classification reporting, Precision, Recall, and F1-Score reflect positive Class 1 (Up-to-Date):

| Model | Class Weighting | Accuracy | Precision (Class 1) | Recall (Sens.) | Specificity (TNR) | F1-Score | ROC-AUC | Average Precision (AP) | TN | FP | FN | TP |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Majority Class Baseline** | N/A (Always 1) | $0.7394$ | $0.7394$ | $1.0000$ | $0.0000$ | $0.8501$ | $0.5000$ | $0.7394$ | 0 | 8,256 | 0 | 23,419 |
| **Logistic Regression (Standard)** | None | $0.7515$ | $0.7602$ | $0.9698$ | $0.1324$ | $0.8523$ | $0.6906$ | $0.8388$ | 1,093 | 7,163 | 708 | 22,711 |
| **Logistic Regression (Balanced)** | `balanced` | $0.6459$ | $0.8342$ | $0.6503$ | **$0.6334$** | $0.7309$ | $0.6908$ | $0.8391$ | **5,229** | 3,027 | 8,189 | 15,230 |
| **Random Forest (Standard)** | None | $0.7575$ | $0.7690$ | $0.9605$ | $0.1816$ | **$0.8541$** | $0.6939$ | $0.8424$ | 1,499 | 6,757 | 925 | 22,494 |
| **Random Forest (Balanced)** | `balanced` | $0.6878$ | $0.8250$ | $0.7333$ | $0.5586$ | $0.7764$ | $0.6932$ | $0.8421$ | 4,612 | 3,644 | 6,246 | 17,173 |
| **MLP Classifier (Interim Baseline)** | None | **$0.7590$** | **$0.7742$** | $0.9514$ | $0.2131$ | $0.8537$ | **$0.6954$** | **$0.8428$** | 1,759 | 6,497 | 1,137 | 22,282 |

---

## 8. Confusion Matrices Analysis

The confusion matrix breakdown on the validation cohort ($N = 31,675$, consisting of $23,419$ actual positive cases and $8,256$ actual negative cases) is summarized below:

```
                          Predicted 0 (Non-Adherent)    Predicted 1 (Up-to-Date)
Majority Baseline:
  Actual 0 (8,256):               0 (  0.00%)                   8,256 (100.00%)
  Actual 1 (23,419):              0 (  0.00%)                  23,419 (100.00%)

Logistic Regression (Standard):
  Actual 0 (8,256):           1,093 ( 13.24%)                   7,163 ( 86.76%)
  Actual 1 (23,419):            708 (  3.02%)                  22,711 ( 96.98%)

Logistic Regression (Balanced):
  Actual 0 (8,256):           5,229 ( 63.34%)                   3,027 ( 36.66%)
  Actual 1 (23,419):          8,189 ( 34.97%)                  15,230 ( 65.03%)

Random Forest (Standard):
  Actual 0 (8,256):           1,499 ( 18.16%)                   6,757 ( 81.84%)
  Actual 1 (23,419):            925 (  3.95%)                  22,494 ( 96.05%)

Random Forest (Balanced):
  Actual 0 (8,256):           4,612 ( 55.86%)                   3,644 ( 44.14%)
  Actual 1 (23,419):          6,246 ( 26.67%)                  17,173 ( 73.33%)

MLP Classifier (Interim Baseline):
  Actual 0 (8,256):           1,759 ( 21.31%)                   6,497 ( 78.69%)
  Actual 1 (23,419):          1,137 (  4.86%)                  22,282 ( 95.14%)
```

### Confusion Matrix Interpretation:
1. **Majority Imbalance & Recall Behavior:** In the validation cohort, $73.94\%$ of respondents are up-to-date with screening (Class 1). Recall (sensitivity) measures the proportion of actual up-to-date respondents correctly identified ($TP / [TP + FN]$). Standard unweighted models predict Class 1 for the large majority of records at threshold $\tau = 0.50$, resulting in high recall ($95.1\% - 97.0\%$) and capturing $22,282 - 22,711$ true positives. However, they misclassify most actual non-adherent respondents as adherent ($6,497 - 7,163$ false positives), yielding low specificity ($13.2\% - 21.3\%$).
2. **Balanced Model Trade-Off & Class 0 Precision:** Under inverse class frequency weighting ($w_0 \approx 1.919, w_1 \approx 0.676$), misclassifying non-adherent records receives higher loss penalty. At $\tau = 0.50$:
   - **Logistic Regression (Balanced):** Correctly identifies $5,229$ non-adherent respondents (specificity $= 5,229 / 8,256 = \mathbf{63.34\%}$) with a Class 0 precision of $\mathbf{38.97\%}$ ($5,229 / [5,229 + 8,189]$). For up-to-date cases, sensitivity is $65.03\%$ ($15,230 / 23,419$) with Class 1 precision of $83.42\%$ ($15,230 / [15,230 + 3,027]$).
   - **Random Forest (Balanced):** Correctly identifies $4,612$ non-adherent respondents (specificity $= 4,612 / 8,256 = \mathbf{55.86\%}$) with a Class 0 precision of $\mathbf{42.48\%}$ ($4,612 / [4,612 + 6,246]$). For up-to-date cases, sensitivity is $73.33\%$ ($17,173 / 23,419$) with Class 1 precision of $82.50\%$ ($17,173 / [17,173 + 3,644]$).
   - *Key Distinction:* Class 1 precision ($82.5\% - 83.4\%$) measures accuracy when predicting adherence. Class 0 precision ($39.0\% - 42.5\%$) measures accuracy when predicting non-adherence. Specificity ($55.9\% - 63.3\%$) measures the proportion of actual non-adherent individuals correctly identified.

---

## 9. ROC and Precision-Recall Curve Analysis

### A. Receiver Operating Characteristic (ROC) Dynamics
- **Plot Artifact:** `model/BRFSS/plots/roc_curves.png`
- **Discriminative Range:** Across all classification thresholds, all five trained models exhibit consistent, moderate discrimination between **$0.6906$ and $0.6954$**.
- **Model Trajectories:** The ROC curves of Logistic Regression, Random Forest, and MLP track closely together throughout the false positive rate continuum ($0.0$ to $1.0$).
- **Comparative Discrimination:** Across this validation dataset, all trained baseline models achieved similar discrimination, with ROC-AUC values ranging from $0.6906$ (Standard Logistic Regression) to $0.6954$ (interim MLP).

### B. Precision-Recall Dynamics
- **Plot Artifact:** `model/BRFSS/plots/precision_recall_curves.png`
- **Prevalence Baseline:** The empirical positive-class prevalence in the BRFSS validation cohort is 0.7394. This prevalence provides the expected precision baseline for a random-ranking classifier. A constant majority-class predictor is a different baseline and should not be described as equivalent to a random-ranking classifier.
- **Average Precision (AP) Elevation:** All trained models achieve Average Precision values of **$0.8388$ to $0.8428$** (MLP: $0.8428$, RF Standard: $0.8424$, RF Balanced: $0.8421$, LR Balanced: $0.8391$, LR Standard: $0.8388$). These Average Precision values exceed the empirical positive-class prevalence baseline, indicating better aggregate precision-recall performance than random ranking on this validation cohort. This does not imply that precision exceeds the prevalence baseline at every recall level.

---

## 10. Feature Analysis & Interpretability

### A. Random Forest Gini Feature Importance (MDI)
Feature importances were computed via Gini impurity decrease across the $100$ trees in both Random Forest models:

| Feature Name | Description | Standard RF Gini | Balanced RF Gini | Model-Specific Importance Description |
| :--- | :--- | :---: | :---: | :--- |
| **`AGE_SCALED`** | Continuous chronological age (`_AGE80`) | **$0.8097$ (81.0%)** | **$0.8015$ (80.2%)** | Primary split criterion accounting for the vast majority of tree impurity reduction. |
| **`SMK_EVERYDAY`** | Current everyday smoker | $0.0571$ (5.7%) | $0.0626$ (6.3%) | Second-ranked feature contributing impurity reduction. |
| **`EXERCISE`** | Physical activity in past 30 days (`EXERANY2`) | $0.0328$ (3.3%) | $0.0378$ (3.8%) | Third-ranked feature contributing impurity reduction. |
| **`DIABETES`** | Diagnosed diabetes | $0.0172$ (1.7%) | $0.0177$ (1.8%) | Modest impurity contribution. |
| **`SMK_FORMER`** | Former smoker | $0.0162$ (1.6%) | $0.0151$ (1.5%) | Modest impurity contribution. |
| **`SMK_NEVER`** | Never smoked | $0.0156$ (1.6%) | $0.0171$ (1.7%) | Modest impurity contribution. |
| **`SMK_SOMEDAY`** | Current someday smoker | $0.0125$ (1.3%) | $0.0124$ (1.2%) | Low impurity contribution. |
| **`SEX_FEMALE`** | Female sex indicator | $0.0086$ (0.9%) | $0.0077$ (0.8%) | Low impurity contribution among demographic indicators. |
| **`BMI_NORMAL`** | Normal BMI ($18.5 - 24.9$) | $0.0079$ (0.8%) | $0.0075$ (0.8%) | Low impurity contribution. |
| **`SEX_MALE`** | Male sex indicator | $0.0071$ (0.7%) | $0.0068$ (0.7%) | Low impurity contribution. |
| **`BMI_OBESE`** | Obese BMI ($\ge 30.0$) | $0.0065$ (0.7%) | $0.0058$ (0.6%) | Low impurity contribution. |
| **`BMI_OVERWEIGHT`** | Overweight BMI ($25.0 - 29.9$) | $0.0050$ (0.5%) | $0.0046$ (0.5%) | Low impurity contribution. |
| **`BMI_UNDERWEIGHT`** | Underweight BMI ($< 18.5$) | $0.0036$ (0.4%) | $0.0033$ (0.3%) | Lowest impurity contribution; low-frequency category. |

> [!NOTE]
> **Methodological Nuances of Gini Importance:**
> 1. **Model-Specific Metric:** Gini feature importance (Mean Decrease in Impurity, MDI) is an internal measure of node split purity within the ensemble. It does not measure population-level causal effect or epidemiological primacy.
> 2. **Continuous Variable Splitting Bias:** Continuous variables (such as `AGE_SCALED`) have many unique numerical values, offering many more candidate split thresholds during tree construction than binary indicators ($0/1$). This structurally inflates Gini importance relative to binary flags.
> 3. **Non-Causal Association:** The prominence of age aligns with clinical guideline structures (colorectal screening adherence increases steeply as individuals age from 45 to 65+), but this statistical relationship reflects policy recommendations and healthcare patterns, not a biological causal mechanism.

### B. Logistic Regression Coefficients (Descriptive Model Parameters)

In the preprocessing pipeline, one-hot dummy encoding was applied across all categories of sex (`_SEX`), BMI category (`_BMI5CAT`), and smoking status (`_SMOKER3`), while also including an intercept term. Because all dummy levels are retained simultaneously alongside an intercept, this represents an unconstrained parametrization of the $L_2$-regularized solver rather than standard reference-category contrast coefficients.

Consequently, the raw fitted weights ($\beta$) and their exponentiated values ($\exp(\beta)$) are presented below strictly as **descriptive model parameters of the fitted optimization problem**, without reference-category or epidemiological causal interpretations:

| Feature Name | Standard LR $\beta$ | Standard LR $\exp(\beta)$ | Balanced LR $\beta$ | Balanced LR $\exp(\beta)$ | Parameter Note |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **`AGE_SCALED`** | $+0.6528$ | $1.9209$ | $+0.6254$ | $1.8690$ | Change per 1-SD change in age ($\sigma = 8.65400316$ years), not 1 year. |
| **`EXERCISE`** | $+0.3530$ | $1.4234$ | $+0.3635$ | $1.4384$ | Binary indicator parameter ($1 = \text{Yes}, 0 = \text{No}$). |
| **`SMK_FORMER`** | $+0.3429$ | $1.4091$ | $+0.2153$ | $1.2402$ | Dummy category parameter. |
| **`SMK_NEVER`** | $+0.3373$ | $1.4012$ | $+0.2047$ | $1.2272$ | Dummy category parameter. |
| **`SEX_FEMALE`** | $+0.2330$ | $1.2623$ | $-0.0402$ | $0.9606$ | Dummy category parameter. |
| **`BMI_OBESE`** | $+0.2173$ | $1.2427$ | $+0.0939$ | $1.0984$ | Dummy category parameter. |
| **`BMI_OVERWEIGHT`** | $+0.1785$ | $1.1955$ | $+0.0594$ | $1.0612$ | Dummy category parameter. |
| **`DIABETES`** | $+0.1550$ | $1.1677$ | $+0.1474$ | $1.1588$ | Binary indicator parameter ($1 = \text{Yes}, 0 = \text{No}$). |
| **`SEX_MALE`** | $+0.0625$ | $1.0645$ | $-0.1967$ | $0.8215$ | Dummy category parameter. |
| **`BMI_NORMAL`** | $+0.0204$ | $1.0206$ | $-0.1003$ | $0.9046$ | Dummy category parameter. |
| **`BMI_UNDERWEIGHT`** | $-0.1208$ | $0.8863$ | $-0.2899$ | $0.7483$ | Dummy category parameter. |
| **`SMK_SOMEDAY`** | $-0.1195$ | $0.8874$ | $-0.2486$ | $0.7799$ | Dummy category parameter. |
| **`SMK_EVERYDAY`** | $-0.2653$ | $0.7670$ | $-0.4083$ | $0.6648$ | Dummy category parameter. |
| *(Intercept)* | $+0.2965$ | — | $-0.2376$ | — | Model intercept term. |

> [!WARNING]
> **Non-Epidemiological Caveat for Model Parameters:**
> 1. **Continuous Variable Standardization:** The coefficient for `AGE_SCALED` corresponds to a **one-standard-deviation change in age** ($\sigma = 8.65400316$ years), not a one-year increase.
> 2. **Unconstrained Dummy Parametrization:** Because all dummy levels for categorical variables were included simultaneously alongside an intercept, these coefficients reflect an unconstrained parametrization of the $L_2$-penalized log-loss objective. They do not represent contrasts relative to an omitted baseline category.
> 3. **Non-Causality & Sampling Design:** These parameters derive from an unweighted classifier trained on unweighted complete cases. They do not account for complex survey designs (`_LLCPWT`, strata, PSUs) and must **never be cited as population-representative epidemiological causal effect estimates**.

---

## 11. Multi-Layer Perceptron (MLP) Implementation Details

### Framework Selection:
Prior to training, the virtual environment (`.venv`) was inspected for deep learning frameworks. Because TensorFlow/Keras is not installed in the current environment, `sklearn.neural_network.MLPClassifier` was instantiated as an **interim baseline model**, in strict compliance with project execution instructions.

### Architecture and Solver Parameters:
- **Topology:** Two dense hidden layers with $64$ and $32$ units respectively (`hidden_layer_sizes=(64, 32)`).
- **Activation:** Rectified Linear Unit (`activation='relu'`).
- **Optimization Algorithm:** Adam optimizer (`solver='adam'`) with initial learning rate $\eta = 0.001$, minibatch size of $64$, and $L_2$ regularization penalty $\alpha = 0.001$.
- **Iteration Budget:** `max_iter=200`.

### Early Stopping & External Validation Isolation:
- Scikit-learn's `MLPClassifier` with `early_stopping=True` operates by automatically carving out an **internal stratified $10\%$ split from the training dataset**:
  - **Internal validation subset:** **$14,782$ records** ($10\%$ of $147,818$ training records, used exclusively for monitoring early-stopping convergence).
  - **Internal fitting subset:** **$133,036$ records** (used for iterative parameter gradient updates).
- The internal training validation score is monitored across consecutive solver epochs. If validation loss fails to improve by at least `tol=0.0001` for `n_iter_no_change=10` consecutive epochs, training terminates early to prevent overfitting.
- **External Validation Isolation:** The external validation dataset (`brfss_val.csv`, $N = 31,675$) was **never exposed to the MLP during optimization**. The external validation set was evaluated strictly post-hoc after model fitting was complete.

---

## 12. Model Comparison and Provisional Observations

### Comparative Summary:
1. **Unweighted vs. Balanced Classification Trade-Off:**
   - **Unweighted Models (Standard LR, Standard RF, Interim MLP):** Achieve higher overall accuracy ($75.1\% - 75.9\%$) and high sensitivity for up-to-date cases ($95.1\% - 97.0\%$), but low specificity for identifying non-adherent cases ($13.2\% - 21.3\%$). At $\tau = 0.50$, they classify most records as adherent.
   - **Balanced Models (Balanced LR, Balanced RF):** Provide a different classification trade-off at the standard $\tau = 0.50$ threshold. Specificity increases to $55.86\%$ (RF Balanced) and $63.34\%$ (LR Balanced), identifying $4,612 - 5,229$ actual non-adherent individuals in the validation cohort.
   - **Precision Differences Across Classes:** While Class 1 precision for predicting adherence remains high at $82.50\%$ (Balanced RF) and $83.42\%$ (Balanced LR), the Class 0 precision for identifying non-adherence is **$38.97\%$** for Balanced LR ($5,229 / [5,229 + 8,189]$) and **$42.48\%$** for Balanced RF ($4,612 / [4,612 + 6,246]$).
2. **Discriminative Capability:**
   - All models achieve similar ROC-AUC values ($\sim 0.691 - 0.695$) and Average Precision values ($\sim 0.839 - 0.843$).
   - The interim MLP achieved an ROC-AUC of $0.6954$ and Average Precision of $0.8428$, closely followed by Random Forest ($0.6939$ ROC-AUC, $0.8424$ AP) and Logistic Regression ($0.6908$ ROC-AUC, $0.8391$ AP).

> [!IMPORTANT]
> **Provisional Status — No Final Model Declared:**
> In accordance with project instructions, **no final selected model is declared at this stage**. These results represent descriptive baseline comparisons on the validation cohort and do not establish clinical recommendations or clinical utility. Final model selection and evaluation will be conducted during approved downstream project evaluation and testing phases (including final test set evaluation in Phase 7E).

---

## 13. Scientific and Methodological Boundaries

> [!CAUTION]
> **Strict Clinical and Epidemiological Boundaries:**
> 1. **Guideline Adherence vs. Cancer Diagnosis:** The target variable `CRC_SCREENING_UPTODATE` captures self-reported adherence to USPSTF colorectal cancer screening guidelines. It must **never** be interpreted, communicated, or deployed as:
>    - Predicting active colorectal cancer, colon polyps, or intestinal lesions.
>    - Predicting individual future oncological risk or lifetime cancer susceptibility.
>    - Providing individualized diagnostic or medical determinations.
> 2. **Cross-Sectional Non-Causality:** The BRFSS survey is cross-sectional. Observed associations between behaviors (e.g. smoking, exercise) and screening adherence do not prove causal relationships. Confounding factors such as health insurance status, routine primary care access, household income, and health literacy heavily influence screening behaviors and were not included in this 13-feature baseline.
> 3. **Uncalibrated Model Scores:** Predicted probabilities produced by standard or balanced estimators represent raw ranking scores. They must not be interpreted as calibrated true posterior probabilities without post-hoc calibration (e.g., Platt scaling or isotonic regression).
> 4. **Unweighted ML vs. Survey Inference:** Model fitting was conducted on unweighted complete cases. The preservation of BRFSS design variables (`_LLCPWT`, `_STSTR`, `_PSU`) does not confer design-corrected variance or nationally representative prevalence estimates to these machine learning models.
> 5. **Held-Out Test Set Quarantine:** The test partition (`brfss_test.csv`, $N = 31,676$) remained **100% unaccessed, unloaded, and uninspected**. It is strictly quarantined for final unbiased evaluation in Phase 7E.

---

## 14. Saved Artifact Inventory

All generated artifacts, configuration schemas, metric tables, and high-resolution visualizations have been verified on disk:

| Artifact Name | Path | Description | Verification Status |
| :--- | :--- | :--- | :---: |
| **Training Script** | `notebooks/07_brfss_model_training.py` | Complete reproducible training & validation script | Executed (Exit Code 0) |
| **Validation Report** | `notebooks/07B_brfss_model_validation_report.md` | Comprehensive Phase 7B validation report | Created & Verified |
| **Comparison CSV** | `model/BRFSS/brfss_model_comparison.csv` | Validation metrics across all 6 evaluated models | Saved (7 rows, 13 cols) |
| **Configs JSON** | `model/BRFSS/model_configs.json` | Exact hyperparameters for all model families | Saved (50 lines) |
| **LR Standard Artifact** | `model/BRFSS/logistic_regression_standard.joblib` | Serialized standard Logistic Regression (1,391 bytes) | Reload Verified (0.0 discrepancy) |
| **LR Balanced Artifact** | `model/BRFSS/logistic_regression_balanced.joblib` | Serialized balanced Logistic Regression (1,407 bytes) | Reload Verified (0.0 discrepancy) |
| **RF Standard Artifact** | `model/BRFSS/random_forest_standard.joblib` | Serialized standard Random Forest (10,086,649 bytes) | Reload Verified (0.0 discrepancy) |
| **RF Balanced Artifact** | `model/BRFSS/random_forest_balanced.joblib` | Serialized balanced Random Forest (11,736,953 bytes) | Reload Verified (0.0 discrepancy) |
| **MLP Interim Artifact** | `model/BRFSS/mlp_classifier_interim.joblib` | Serialized Scikit-Learn MLP baseline (81,237 bytes) | Reload Verified (0.0 discrepancy) |
| **ROC Curves Plot** | `model/BRFSS/plots/roc_curves.png` | High-res comparison of ROC curves (300 DPI) | Generated (298,605 bytes) |
| **PR Curves Plot** | `model/BRFSS/plots/precision_recall_curves.png` | High-res comparison of PR curves (300 DPI) | Generated (239,535 bytes) |
| **Confusion Matrices Plot** | `model/BRFSS/plots/confusion_matrices.png` | High-res $2 \times 3$ grid of confusion matrices (300 DPI) | Generated (267,858 bytes) |
| **Feature Importance Plot** | `model/BRFSS/plots/rf_feature_importance.png` | High-res Gini feature importance bar chart (300 DPI) | Generated (168,704 bytes) |

---

## 15. Final Validation Summary

Phase 7B Step 2 has trained, evaluated, and serialized baseline machine learning classifiers for the BRFSS 2024 colorectal cancer screening adherence task.

### Key Milestones Accomplished:
1. `✓` **Training on Approved Features:** All models fitted strictly on $147,818$ training records using the 13 verified input features in exact order.
2. `✓` **External Validation Evaluation:** All models evaluated strictly on $31,675$ validation records with comprehensive metrics (Accuracy, Precision, Recall, Specificity as TNR, F1-Score, ROC-AUC, Average Precision).
3. `✓` **Artifact Serialization & Concordance:** All model binaries, comparison tables, configuration files, and high-resolution visualizations generated and re-verified on disk with $0.0$ metric discrepancy.
4. `✓` **Strict Test Set Quarantine Maintained:** `brfss_test.csv` ($N = 31,676$) remained 100% unaccessed and protected for Phase 7E.
5. `✓` **No Final Model Declared:** Provisional observations documented objectively without declaring an early winner.

**Phase 7B Step 2 report corrections applied and prepared for independent audit.**

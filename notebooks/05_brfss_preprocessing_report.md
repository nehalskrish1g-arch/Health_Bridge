# Phase 6C: BRFSS 2024 Data Preprocessing and Feature Engineering Report

**Project Title:** Multilingual Deep Learning-Based Multi-Cancer Health Awareness and Colorectal Guidance System
**Dataset:** Behavioral Risk Factor Surveillance System (BRFSS) 2024
**Primary Input File:** `datasets/BRFSS/LLCP2024.XPT`
**Execution Script:** `notebooks/05_brfss_preprocessing.py`
**Document Author:** Deep Learning Research & Engineering Team
**Date:** November 2026
**Status:** Preprocessing Complete — Ready for Downstream Model Development

---

## 1. Executive Summary

Phase 6C implements the end-to-end data preprocessing, feature engineering, and reproducible partitioning pipeline for the **BRFSS 2024** dataset. This pipeline powers the **Colorectal Cancer Screening Guidance Component** of our multilingual health awareness system.

### Key Preprocessing Milestones
- **Raw Input Records:** $457,670$ records loaded from `datasets/BRFSS/LLCP2024.XPT`.
- **Target-Classified Cohort:** $227,647$ respondents aged 45–75 with verified colorectal cancer screening status.
- **Complete-Case Analytical Cohort:** **$211,169$ respondents** ($92.76\%$ retention of target-classified records).
- **Target Variable:** `CRC_SCREENING_UPTODATE` ($1 = \text{Up-to-Date [73.95\%]}$, $0 = \text{Non-Adherent [26.05\%]}$).
- **Model Feature Matrix:** **$13$ engineered features** (1 continuous standardized age, 10 one-hot encoded categorical indicators, 2 binary clinical/lifestyle indicators).
- **Partitioning:** Stratified jointly by State (`_STATE`) and binary target into Train ($147,818$, $70\%$), Validation ($31,675$, $15\%$), and Test ($31,676$, $15\%$) using random seed `42`.
- **Leakage Prevention:** Transformers (`StandardScaler` and `OneHotEncoder`) fitted **strictly on training data** and exported as `brfss_preprocessor.joblib`.
- **Metadata Isolation:** Complex survey design variables (`_STATE`, `SEQNO`, `_LLCPWT`, `_STSTR`, `_PSU`) are preserved in analytical split files but quarantined from model input matrices `X`.

---

## 2. Preprocessing Architecture & Workflow

The preprocessing workflow was executed according to the sequential stages illustrated below:

```
                            [ Raw BRFSS 2024 Dataset: LLCP2024.XPT ]
                                       N = 457,670 records
                                                │
                                                ▼
                                    Age & Target Eligibility
                          (Ages 45–75 with valid _CRCREC3 in {1, 2, 3})
                                                │
                                                ▼
                                 [ Target-Classified Cohort ]
                                       N = 227,647 records
                            Target: CRC_SCREENING_UPTODATE (0/1)
                                                │
                                                ▼
                                  Predictor Validity Filtering
                          (DIABETE4, _BMI5CAT, _SMOKER3, EXERANY2)
                                                │
                                                ▼
                              [ Complete-Case Analytical Cohort ]
                                       N = 211,169 records
                                 (16,478 incomplete dropped, 7.24%)
                                                │
                                                ▼
                                Joint Stratified Splitting (Seed 42)
                                 Stratified by _STATE and Target
                                                │
                       ┌────────────────────────┼────────────────────────┐
                       ▼                        ▼                        ▼
                 Training Set             Validation Set              Test Set
               N = 147,818 (70%)         N = 31,675 (15%)         N = 31,676 (15%)
                       │                        │                        │
                       ▼                        │                        │
            Fit Preprocessor Pipeline           │                        │
            - StandardScaler(_AGE80)            │                        │
            - OneHotEncoder(Cats)               │                        │
                       │                        │                        │
                       ├────────────────────────┴────────────────────────┤
                       ▼                                                 ▼
             Transform Features (X)                             Transform Features (X)
             brfss_X_train.csv (13 cols)                        brfss_X_val.csv / brfss_X_test.csv
```

---

## 3. Approved Target Definition & Clinical Interpretation

### Target Definition: `CRC_SCREENING_UPTODATE`
The target variable is formulated from CDC calculated variable `_CRCREC3`:
- **Code `1.0` $\rightarrow$ Target `1` (Up-to-Date):** Respondent has fully met USPSTF colorectal cancer screening recommendations across approved modalities (colonoscopy within 10 years, sigmoidoscopy within 5 years, stool DNA within 3 years, FIT/FOBT within 1 year, or CT colonography within 5 years).
- **Codes `2.0` & `3.0` $\rightarrow$ Target `0` (Non-Adherent):** Respondent either had a screening test that is now clinically outdated (Code 2), or has never been screened for colorectal cancer (Code 3).

```
Target Distribution (Target-Classified Cohort, Denominator N = 227,647):
  - Up-to-Date (1)   : 167,374 respondents (73.52%)
  - Non-Adherent (0) :  60,273 respondents (26.48%)
  - Total            : 227,647 respondents (100.00%)

Target Distribution (Complete-Case Analytical Cohort, Denominator N = 211,169):
  - Up-to-Date (1)   : 156,163 respondents (73.95%)
  - Non-Adherent (0) :  55,006 respondents (26.05%)
  - Total            : 211,169 respondents (100.00%)
```

> [!IMPORTANT]
> **Strict Clinical Interpretation Boundary:**
> `CRC_SCREENING_UPTODATE` measures **preventive healthcare behavior and screening adherence**, reflecting whether an eligible adult has accessed guideline-recommended colorectal cancer screening.
> It must **never** be described as cancer diagnosis, cancer absence, cancer detection, or future cancer risk.

---

## 4. Feature Recoding and Engineering Protocol

The six model input features were processed according to the verified specifications:

| Feature Name | Source Variable | Original Type | Preprocessing Transformation | Final Encoded Features |
| :--- | :--- | :--- | :--- | :--- |
| **Age** | `_AGE80` | Continuous (18–80) | Standardized via `StandardScaler` fitted strictly on Train ($\mu = 61.41, \sigma = 8.65$). | `AGE_SCALED` |
| **Sex** | `_SEX` | Categorical (1: Male, 2: Female) | One-hot encoded (`OneHotEncoder`, handle_unknown='ignore'). | `SEX_MALE`, `SEX_FEMALE` |
| **Diabetes** | `DIABETE4` | Survey question (1, 2, 3, 4, 7, 9) | Recoded: Code 1 $\rightarrow$ 1 (Diagnosed); Codes 2, 3, 4 $\rightarrow$ 0 (No reported non-gestational diabetes). Codes 7, 9, NaN $\rightarrow$ dropped. | `DIABETES` |
| **BMI Category** | `_BMI5CAT` | Derived (1, 2, 3, 4) | One-hot encoded (`OneHotEncoder`, categories 1–4). | `BMI_UNDERWEIGHT`, `BMI_NORMAL`, `BMI_OVERWEIGHT`, `BMI_OBESE` |
| **Smoking Status** | `_SMOKER3` | Derived (1, 2, 3, 4, 9) | One-hot encoded (`OneHotEncoder`, categories 1–4). Code 9 $\rightarrow$ dropped. | `SMK_EVERYDAY`, `SMK_SOMEDAY`, `SMK_FORMER`, `SMK_NEVER` |
| **Physical Activity** | `EXERANY2` | Survey question (1, 2, 7, 9) | Recoded: Code 1 $\rightarrow$ 1 (Active); Code 2 $\rightarrow$ 0 (Inactive). Codes 7, 9, NaN $\rightarrow$ dropped. | `EXERCISE` |

### Detailed Breakdown of the 13 Encoded Model Input Features:
1. `AGE_SCALED`: Continuous standardized single-year age for the analytical cohort (45–75 years). The original CDC `_AGE80` variable is top-coded at 80 in the full BRFSS dataset; however, the selected analytical cohort is restricted to respondents aged 45–75.
2. `SEX_MALE`: Binary indicator ($1$ if Male, $0$ otherwise).
3. `SEX_FEMALE`: Binary indicator ($1$ if Female, $0$ otherwise).
4. `BMI_UNDERWEIGHT`: Binary indicator ($1$ if $\text{BMI} < 18.5$, $0$ otherwise).
5. `BMI_NORMAL`: Binary indicator ($1$ if $18.5 \le \text{BMI} < 25.0$, $0$ otherwise).
6. `BMI_OVERWEIGHT`: Binary indicator ($1$ if $25.0 \le \text{BMI} < 30.0$, $0$ otherwise).
7. `BMI_OBESE`: Binary indicator ($1$ if $\text{BMI} \ge 30.0$, $0$ otherwise).
8. `SMK_EVERYDAY`: Binary indicator ($1$ if current everyday smoker, $0$ otherwise).
9. `SMK_SOMEDAY`: Binary indicator ($1$ if current someday smoker, $0$ otherwise).
10. `SMK_FORMER`: Binary indicator ($1$ if former smoker, $0$ otherwise).
11. `SMK_NEVER`: Binary indicator ($1$ if never smoked, $0$ otherwise).
12. `DIABETES`: Binary indicator ($1$ if diagnosed diabetes, $0$ if no reported non-gestational diabetes).
13. `EXERCISE`: Binary indicator ($1$ if participated in physical activity in past 30 days, $0$ otherwise).

---

## 5. Missing-Value Handling & Complete-Case Construction

Within the target-classified screening cohort ($N = 227,647$):

```
Target-Classified Cohort: 227,647 records

Individual Predictor Non-Response / Missing Counts:
  - _AGE80 invalid / missing   :      0 records ( 0.00%)
  - _SEX invalid / missing     :      0 records ( 0.00%)
  - DIABETE4 (codes 7, 9, NaN) :    357 records ( 0.16%)
  - _BMI5CAT (system NaN)      : 13,268 records ( 5.83%)
  - _SMOKER3 (code 9 DK/Ref)   :  2,858 records ( 1.26%)
  - EXERANY2 (codes 7, 9, NaN) :    540 records ( 0.24%)
  Naive Sum of Drops           : 17,023 instances

Combined Complete-Case Filter (Accounting for Co-Occurring Missingness):
  - Actual Unique Records Dropped: 16,478 records ( 7.24%)
  - Final Complete-Case Cohort   : 211,169 records (92.76% retention)
```

- Complete-case analysis retains **$92.76\%$** of target-eligible respondents, avoiding synthetic data imputation artifacts.

---

## 6. Train, Validation, and Test Partitioning

Data partitioning was performed using `StratifiedShuffleSplit` with joint stratification by reporting area (`_STATE`) and binary target (`CRC_SCREENING_UPTODATE`):
- **Random Seed:** `42` (fixed for exact reproducibility).
- **Stratification Structure:** $53 \text{ reporting areas} \times 2 \text{ target classes} = 106 \text{ strata}$ (minimum stratum size: $282$ records).

```
Partition Sample Sizes & Balance:
  - Training Set   : 147,818 records (70.00%) | Up-to-Date Prevalence: 73.95%
  - Validation Set :  31,675 records (15.00%) | Up-to-Date Prevalence: 73.94%
  - Test Set       :  31,676 records (15.00%) | Up-to-Date Prevalence: 73.97%
  - Total Sum      : 211,169 records (100.00%) | Overall Prevalence   : 73.95%
```

- **Geographic Representation:** All $53$ reporting areas are represented in all three splits.
- **Split Integrity:** Zero overlapping records exist across splits, verified via composite identifier `_STATE` + `_` + `SEQNO`.

---

## 7. Output Files and Directory Structure

All processed files were written to `datasets/BRFSS/processed/`:

| Filename | Dimensions | Description | Role in Pipeline |
| :--- | :---: | :--- | :--- |
| **`brfss_analytical_raw_recode.csv`** | $227,647 \times 16$ | Target-classified cohort with raw and recoded indicators | Full eligible sample audit |
| **`brfss_analytical_complete.csv`** | $211,169 \times 16$ | Complete-case analytical cohort before splitting | Base analytical cohort |
| **`brfss_train.csv`** | $147,818 \times 20$ | Combined training split (Features + Target + Metadata) | Full training set with metadata |
| **`brfss_val.csv`** | $31,675 \times 20$ | Combined validation split (Features + Target + Metadata) | Full validation set with metadata |
| **`brfss_test.csv`** | $31,676 \times 20$ | Combined test split (Features + Target + Metadata) | Full test set with metadata |
| **`brfss_X_train.csv`** | $147,818 \times 13$ | Standardized and one-hot encoded model input features | Model training feature matrix |
| **`brfss_X_val.csv`** | $31,675 \times 13$ | Validation model input features (Train-fitted transform) | Model tuning feature matrix |
| **`brfss_X_test.csv`** | $31,676 \times 13$ | Test model input features (Train-fitted transform) | Held-out benchmark feature matrix |
| **`brfss_y_train.csv`** | $147,818 \times 1$ | Training target labels (`CRC_SCREENING_UPTODATE`) | Model training target vector |
| **`brfss_y_val.csv`** | $31,675 \times 1$ | Validation target labels (`CRC_SCREENING_UPTODATE`) | Model tuning target vector |
| **`brfss_y_test.csv`** | $31,676 \times 1$ | Test target labels (`CRC_SCREENING_UPTODATE`) | Held-out benchmark target vector |
| **`brfss_preprocessor.joblib`** | Binary (3.2 KB) | Fitted `ColumnTransformer` pipeline | Production inference & pipeline serialization |

---

## 8. Verification & Sanity Checks

Programmatic assertions in `notebooks/05_brfss_preprocessing.py` verified:
1. `✓` Original records loaded: **$457,670$**.
2. `✓` Target cohort size: **$227,647$**.
3. `✓` Target category counts: Up-to-date = $167,374$; Non-adherent = $60,273$.
4. `✓` Individual predictor missingness verified ($357$ diabetes, $13,268$ BMI, $2,858$ smoking, $540$ exercise).
5. `✓` Combined complete-case records: **$211,169$**.
6. `✓` Exact split sizes: **$147,818 / 31,675 / 31,676$**.
7. `✓` Target prevalence identical across splits ($73.95\% / 73.94\% / 73.97\%$).
8. `✓` Transformed feature count: **$13$ features**.
9. `✓` Zero missing values in `X_train`, `X_val`, `X_test`.
10. `✓` Identical feature columns across all three partitions.
11. `✓` Age scaler fitted strictly on Train ($\mu = 61.41, \sigma = 8.65$).
12. `✓` Zero metadata or target leakage into feature matrices.
13. `✓` Zero duplicate composite IDs across splits.
14. `✓` Raw `LLCP2024.XPT` remains completely unaltered ($1,093,874,240$ bytes).

---

## 9. Limitations & Survey Design Considerations

1. **Self-Reported Adherence:** `_CRCREC3` is derived from self-reported survey responses. While reflecting USPSTF guidelines, it lacks medical record confirmation and is subject to recall bias.
2. **Individual-Level Stratification:** Partitioning was stratified at the individual respondent level across $53$ reporting areas. We explicitly do **not** claim PSU cluster isolation.
3. **Quarantined Metadata:** Survey weights (`_LLCPWT`), strata (`_STSTR`), and clusters (`_PSU`) are preserved strictly for post-hoc survey-weighted evaluation and standard error adjustment, and must never be fed into predictive feature matrices.
4. **Independent Processing:** BRFSS 2024 preprocessing is fully independent of NHIS 2024. No cross-dataset merging has occurred.

---

## 10. Conclusion & Readiness

Phase 6C is complete, verified, and audited. The BRFSS 2024 data preprocessing pipeline is executed and validated.

**Awaiting user review and approval before proceeding to downstream model development.**

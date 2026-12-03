# Phase 6A: NHIS 2024 Preprocessing and Feature Engineering Report (Final Verified)

**Project Title:** Multilingual Deep Learning-Based Multi-Cancer Health Awareness and Colorectal Guidance System
**Document:** `notebooks/04_nhis_preprocessing_report.md`
**Phase:** Phase 6A — Primary Dataset Preprocessing & Feature Engineering
**Primary Dataset:** `datasets/NHIS/adult24.csv`
**Execution Script:** `notebooks/03_nhis_preprocessing.py`
**Generated Output Directory:** `datasets/NHIS/processed/`
**Date:** November 2026 (Final Verification)

---

## 1. Executive Summary

This report documents the rigorous data cleaning, missing-value audit, feature transformation, and stratified splitting conducted on the **National Health Interview Survey (NHIS) 2024 Sample Adult dataset**.

Following the technical audit, the analytical schema and data outputs have been updated to a verified **14-column architecture**:
1. **Explicit Feature & Metadata Separation:** Model inputs are explicitly defined via `MODEL_FEATURE_COLS` (9 features), the target via `TARGET_COL` (`CANCER_HISTORY`), and survey metadata via `METADATA_COLS` (`HHX`, `WTFA_A`, `PSTRAT`, `PPSU`). Metadata columns are strictly excluded from predictive model inputs.
2. **Household Provenance Preservation:** The official household serial number (`HHX`) is preserved unscaled and untransformed as metadata in all analytical splits, enabling household-level provenance tracking. In the NHIS Sample Adult interview design, exactly one adult is randomly selected per sampled household, meaning each row in the Sample Adult file corresponds to a distinct household.
3. **Zero Data Leakage:** Continuous age scaling parameters ($\mu = 53.31\text{ years}, \sigma = 18.65\text{ years}$) were computed **strictly on the training split** and applied downstream to validation and test sets.
4. **Target Label Integrity:** The target `CANEV_A` was cleaned to retain only verified self-reported positive and negative cancer history responses. Individuals with special survey codes (Refused or Don't Know) were removed from the modeling cohort rather than being imputed.
5. **Methodological Rigor on Missingness:** We explicitly document that marginal similarity in cancer prevalence does not establish Missing Completely at Random (MCAR), detailing the inherent limitations and potential selection biases of complete-case analysis.
6. **Original Data Immutability:** The raw input file (`datasets/NHIS/adult24.csv`) remains completely untouched.

---

## 2. Codebook Verification of Selected Variables

All variables were audited against the official CDC National Center for Health Statistics (NCHS) 2024 NHIS Sample Adult Codebook:

| Variable Name | Official Description | Variable Type | Valid Range / Categories | Special Survey Response Codes |
| :--- | :--- | :--- | :--- | :--- |
| **`HHX`** *(Metadata)* | Household Serial Number | Identifier (String) | Alphanumeric household identifier | None (Fully populated for all respondents) |
| **`CANEV_A`** *(Target)* | *"Have you ever been told by a doctor or other health professional that you had cancer or a malignancy of any kind?"* | Categorical (Binary) | `1 = Yes`<br>`2 = No` | `7 = Refused` ($N=21$)<br>`9 = Don't Know` ($N=9$) |
| **`AGEP_A`** | Age of Sample Adult | Continuous / Discrete | `18–84 = Single years of age`<br>`85 = 85 years and older (top-coded)` | `97 = Refused` ($N=48$)<br>`99 = Don't Know` ($N=4$) |
| **`SEX_A`** | Sex of Sample Adult | Categorical (Binary) | `1 = Male`<br>`2 = Female` | `7 = Refused` ($N=3$)<br>`9 = Don't Know` ($N=2$) |
| **`DIBEV_A`** | *"Has a doctor or other health professional ever told you that you had diabetes?"* | Categorical (Binary) | `1 = Yes`<br>`2 = No` | `7 = Refused` ($N=18$)<br>`9 = Don't Know` ($N=11$) |
| **`BMICAT_A`** | Categorical Body Mass Index (Recode based on height/weight) | Categorical (Ordinal) | `1 = Underweight (<18.5)`<br>`2 = Healthy weight (18.5–<25)`<br>`3 = Overweight (25–<30)`<br>`4 = Obese (>=30)` | `9 = Unknown / Refused / Not reported` ($N=600$) |
| **`SMKCIGST_A`**| Cigarette Smoking Status (Recode) | Categorical (Nominal) | `1 = Current everyday smoker`<br>`2 = Current someday smoker`<br>`3 = Former smoker`<br>`4 = Never smoker` | `5 = Smoker, current status unknown` ($N=16$)<br>`9 = Unknown if ever smoked` ($N=737$) |
| **`WTFA_A`** *(Metadata)* | Weight - Final Annual Sample Adult | Continuous (Float) | Range: $57.04$ to $32,154.02$ | None (Fully populated for all respondents) |
| **`PSTRAT`** *(Metadata)* | Pseudo-Stratum for Variance Estimation | Discrete Integer | Range: $100$ to $153$ | None (Fully populated for all respondents) |
| **`PPSU`** *(Metadata)* | Pseudo-PSU for Variance Estimation | Discrete Integer | Range: $1$ to $79$ | None (Fully populated for all respondents) |

> [!IMPORTANT]
> **Key Finding on Age (`AGEP_A`):**
> In the NHIS dataset, the maximum chronological age reported is top-coded at **85** to protect privacy. The values **97** and **99** represent survey non-responses (*Refused* and *Don't Know*), not 97- or 99-year-old individuals. Failing to check the codebook would have erroneously treated survey non-responses as extreme elderly outliers.

---

## 3. Handling Missing & Special Survey Values

### A. Special Survey Codes vs. Genuine Missingness
In health survey research, missingness arises in three distinct forms:
1. **Explicit Non-Response (Special Codes):** The respondent was asked the question but answered *Refused* (code 7 / 97) or *Don't Know* (code 9 / 99).
2. **Questionnaire Skip Patterns (Out of Universe):** The question was skipped because of an earlier negative answer (e.g., organ-specific cancer questions skipped if `CANEV_A == 2`).
3. **System Blanks (`NaN`):** Data points missing due to data entry or capture failures.

In the selected variables, there are **0 system blanks (`NaN`)** in the raw file. All missingness exists as **explicit special survey codes**.

### B. Target Variable Cleaning (`CANEV_A`)
- **Total Raw Records:** 32,629
- **Excluded Non-Responses:**
  - Code `7` (Refused): 21 records
  - Code `9` (Don't Know): 9 records
  - Total excluded: **30 records (0.09%)**
- **Retained Valid Target Sample:** **32,599 records**
  - Positive Cases (`CANEV_A == 1` $\to$ `CANCER_HISTORY = 1`): **4,434** (13.60%)
  - Negative Cases (`CANEV_A == 2` $\to$ `CANCER_HISTORY = 0`): **28,165** (86.40%)
- **Rationale:** Ground-truth classification labels must represent verified participant history. Imputing or guessing target labels would introduce label noise and compromise model validity.

### C. Feature Missing-Value Audit Across Valid Target Sample ($N = 32,599$)

| Feature Name | Source Column | Special Code Definition | Records with Special Codes | Percentage of Cohort |
| :--- | :--- | :--- | :---: | :---: |
| **`AGE`** | `AGEP_A` | `97` (Refused), `99` (Don't Know) | 50 | 0.15% |
| **`SEX`** | `SEX_A` | `7` (Refused), `9` (Don't Know) | 5 | 0.02% |
| **`DIABETES`** | `DIBEV_A` | `7` (Refused), `9` (Don't Know) | 12 | 0.04% |
| **`BMI_CAT`** | `BMICAT_A` | `9` (Unknown / Refused) | 594 | 1.82% |
| **`SMOKING`** | `SMKCIGST_A` | `5` (Status Unknown), `9` (Never Smoked Unknown) | 748 | 2.29% |

*(Note: In the full dataset, diabetes has 29 special codes and age has 52. When the 30 target non-respondents were filtered, 17 diabetes special codes and 2 age special codes were dropped because survey non-response is correlated.)*

### D. Critical Methodological Discussion: Limitations of Complete-Case Analysis

In our preprocessing pipeline, complete-case analysis retains participants with complete clinical and behavioral observations across the 5 candidate features ($N = 31,260$, representing **95.89%** of the target-valid cohort; $1,339$ cases dropped for $\ge 1$ special code).

While the marginal target prevalence in complete cases ($13.64\%$, $4,265 / 31,260$) is numerically close to the full target-valid sample prevalence ($13.60\%$, $4,434 / 32,599$), **this does NOT establish that data are Missing Completely at Random (MCAR).**

> [!WARNING]
> **Methodological Limitations & Potential Selection Bias:**
> 1. **Potential Selection Bias & MCAR Non-Establishment:** Missing Completely at Random (MCAR) has **not** been established for this survey. While complete-case regression analyses can sometimes remain unbiased if missingness is independent of the outcome conditional on the included covariates, survey non-response in public health data frequently involves unmeasured socioeconomic, behavioral, or psychological factors. Individuals who refuse to report sensitive information (e.g., body weight in `BMICAT_A` or tobacco use in `SMKCIGST_A`) may differ systematically in unobserved health risks, introducing potential selection bias into estimated model parameters.
> 2. **Collider Bias Risks:** If missingness is associated with unmeasured health conditions or unobserved determinants of health that relate to cancer history, conditioning strictly on complete cases can induce spurious correlations between independent variables and the outcome.
> 3. **Reduced Subgroup Representation:** The 1,369 total excluded individuals from the raw file disproportionately include survey non-compliers, elderly respondents with cognitive limitations, or marginalized participants with privacy concerns, slightly narrowing the generalizability of the trained models.
> 4. **Survey-Weight Considerations:** The final annual Sample Adult weight (`WTFA_A`) is mathematically designed for population-representative estimates of the civilian, noninstitutionalized U.S. adult population (representing hundreds of millions of individuals). Subsetting to complete cases without post-stratification non-response weight readjustment means that raw weighted sums in the complete-case cohort will slightly under-represent the target population total.

Complete-case analysis was selected for primary model training because it guarantees 100% verified, observed clinical inputs without introducing synthetic imputation artifacts. However, its findings must be interpreted in light of these documented limitations.

---

## 4. Stratified Data Splitting & Leakage Prevention

To prevent data leakage, splitting was performed **prior to any feature scaling or transformation**:

- **Splitting Strategy:** Stratified Shuffle Split on `CANCER_HISTORY`
- **Random Seed:** `42`
- **Ratios:**
  - **Training Set (70%):** **21,882 records** (Cancer positive: 2,986, 13.65%)
  - **Validation Set (15%):** **4,689 records** (Cancer positive: 640, 13.65%)
  - **Test Set (15%):** **4,689 records** (Cancer positive: 639, 13.63%)

```
+-------------------------------------------------------------------------------+
|                      NHIS 2024 COMPLETE-CASE COHORT                           |
|                               (N = 31,260)                                    |
+-------------------------------------------------------------------------------+
                                       |
                   [Stratified Split 70 / 15 / 15 (Seed=42)]
                                       |
         +-----------------------------+-----------------------------+
         |                             |                             |
         v                             v                             v
+------------------+          +------------------+          +------------------+
|    TRAIN SET     |          |  VALIDATION SET  |          |     TEST SET     |
|   N = 21,882     |          |    N = 4,689     |          |    N = 4,689     |
| Cancer: 13.65%   |          | Cancer: 13.65%   |          | Cancer: 13.63%   |
+------------------+          +------------------+          +------------------+
         |                             |                             |
  [Fit Scaler on]                      |                             |
  [Train Data ONLY]                    |                             |
         |                             |                             |
         +============================>+============================>+
                            [Transform Val & Test]
```

### Verification of Zero Cross-Split Overlap
Using the official household serial number (`HHX`), we audited pairwise overlap between splits:
- $\text{Train } HHX \cap \text{Validation } HHX = \mathbf{0}$
- $\text{Train } HHX \cap \text{Test } HHX = \mathbf{0}$
- $\text{Validation } HHX \cap \text{Test } HHX = \mathbf{0}$

There are **zero overlapping households** across splits.

---

## 5. Explicit Schema Architecture (14 Columns)

The output datasets are constructed with a strict 14-column architecture. In downstream model scripts, model features must be loaded via `MODEL_FEATURE_COLS` rather than by dropping target columns.

```python
MODEL_FEATURE_COLS = [
    "AGE_SCALED",
    "SEX_FEMALE",
    "DIABETES",
    "BMI_UNDERWEIGHT",
    "BMI_OVERWEIGHT",
    "BMI_OBESE",
    "SMK_CURRENT_EVERYDAY",
    "SMK_CURRENT_SOMEDAY",
    "SMK_FORMER",
]

TARGET_COL = "CANCER_HISTORY"
METADATA_COLS = ["HHX", "WTFA_A", "PSTRAT", "PPSU"]
```

### A. Model Input Features (9 Columns)
1. **`AGE_SCALED`:** Continuous age standardized via `StandardScaler` fitted strictly on Train ($\mu = 53.31, \sigma = 18.65$).
2. **`SEX_FEMALE`:** Binary indicator ($1 = \text{Female}, 0 = \text{Male}$; Reference: Male).
3. **`DIABETES`:** Binary indicator ($1 = \text{Yes}, 0 = \text{No}$; Reference: No Diabetes).
4. **`BMI_UNDERWEIGHT`:** Dummy indicator ($1$ if `BMICAT == 1`, $0$ otherwise; Reference: Normal Weight).
5. **`BMI_OVERWEIGHT`:** Dummy indicator ($1$ if `BMICAT == 3`, $0$ otherwise; Reference: Normal Weight).
6. **`BMI_OBESE`:** Dummy indicator ($1$ if `BMICAT == 4`, $0$ otherwise; Reference: Normal Weight).
7. **`SMK_CURRENT_EVERYDAY`:** Dummy indicator ($1$ if `SMKCIGST == 1`, $0$ otherwise; Reference: Never Smoker).
8. **`SMK_CURRENT_SOMEDAY`:** Dummy indicator ($1$ if `SMKCIGST == 2`, $0$ otherwise; Reference: Never Smoker).
9. **`SMK_FORMER`:** Dummy indicator ($1$ if `SMKCIGST == 3`, $0$ otherwise; Reference: Never Smoker).

### B. Model Target (1 Column)
10. **`CANCER_HISTORY`:** Binary ground-truth target ($1 = \text{Yes, self-reported cancer history}$, $0 = \text{No}$).

### C. Survey Metadata Columns (4 Columns — Strictly Excluded from Model Inputs)
11. **`HHX`:** Household Serial Number (household-level provenance tracking; non-predictive identifier).
12. **`WTFA_A`:** Final Annual Sample Adult Weight (for population-weighted evaluation and nationwide projection).
13. **`PSTRAT`:** Pseudo-Stratum for Taylor-series variance estimation.
14. **`PPSU`:** Pseudo-PSU for cluster-level variance estimation.

---

## 6. Generated Output Files Summary

The following preprocessed datasets were generated in `datasets/NHIS/processed/`:

| Filename | Description | Row Count | Column Count | Status |
| :--- | :--- | :---: | :---: | :--- |
| **`nhis_analytical_raw_recode.csv`** | Valid-target sample with explicit NaNs for special survey codes | 32,599 | 16 | Preserved for full-sample auditing |
| **`nhis_analytical_complete.csv`** | Complete-case analytical cohort before splitting | 31,260 | 16 | Base modeling cohort |
| **`nhis_train.csv`** | Stratified training split (70%) with scaled features & metadata | **21,882** | **14** | Ready for model fitting |
| **`nhis_val.csv`** | Stratified validation split (15%) with train-fitted transformations | **4,689** | **14** | Ready for hyperparameter tuning |
| **`nhis_test.csv`** | Stratified test split (15%) with train-fitted transformations | **4,689** | **14** | Held-out evaluation benchmark |

---

## 7. Integrity Verifications & Sanity Checks

Programmatic assertions in `notebooks/03_nhis_preprocessing.py` verified:
- `✓` Complete-case cohort row count: **exactly 31,260**.
- `✓` Split row counts: **21,882 Train + 4,689 Val + 4,689 Test = 31,260**.
- `✓` Column count: **exactly 14 columns** across all three split files.
- `✓` Zero `NaN` values across all feature, target, and metadata columns.
- `✓` `HHX` has zero missing values and zero overlap across splits.
- `✓` Model feature matrix $X$ extracted via `MODEL_FEATURE_COLS` contains strictly the 9 intended features and excludes target and metadata.
- `✓` Raw `adult24.csv` remains completely unaltered.

---

## 8. Conclusion & Readiness

Phase 6A is complete, audited, and verified. The primary NHIS 2024 dataset is preprocessed, partitioned, and protected against data leakage and metadata contamination.

**Awaiting user approval before proceeding to Phase 6B (BRFSS 2024 Preprocessing) or Phase 7 (Baseline Model Benchmarking).**

# Phase 7D — Step 2: Provisional BRFSS Model Selection Report

**Project Title:** Multilingual Deep Learning-Based Multi-Cancer Health Awareness and Colorectal Guidance System
**Document:** `notebooks/07D_brfss_provisional_model_selection.md`
**Phase:** Phase 7D — Step 2: Provisional BRFSS Model Selection
**Audited Dataset:** CDC Behavioral Risk Factor Surveillance System (BRFSS) 2024 (`datasets/BRFSS/processed/`)
**Execution Date:** November 2026
**Status:** **Provisional Model Selection Completed — Primary & Secondary Candidates Formulated**

---

## 1. Objective & Scope

The primary objective of Phase 7D Step 2 is to conduct a transparent, documented, evidence-based provisional selection of a machine learning classifier for the **Colorectal Cancer Screening Guidance Component** of the multilingual cancer awareness system.

This evaluation is based strictly on previously audited and verified outputs from:
- Preprocessing and Split Verification: `notebooks/05_brfss_preprocessing_report.md`
- Pre-Training Readiness Audit: `notebooks/07B_brfss_pretraining_readiness_audit.md`
- Model Validation Report: `notebooks/07B_brfss_model_validation_report.md`
- Selection Readiness Audit: `notebooks/07D_brfss_model_selection_readiness_audit.md`
- Metrics Comparison Table: `model/BRFSS/brfss_model_comparison.csv`
- Serialized Model Binaries: `model/BRFSS/*.joblib`

### Strict Evaluation Scope:
- **Partition Evaluated:** External validation set only (`brfss_X_val.csv`, `brfss_y_val.csv`, $N = 31,675$).
- **Fixed Operating Threshold:** Evaluation is conducted at the standard default threshold of **$\tau = 0.50$**. Threshold optimization or post-hoc probability calibration is not performed in this phase.
- **Provisional Nature:** This selection is **provisional and comparative**. It identifies baseline candidates for downstream architectural benchmarking and pipeline integration. Final model confirmation and unbiased testing are strictly reserved for Phase 7E.
- **Strict Test Quarantine:** No test partition files (`brfss_test.csv`, `brfss_X_test.csv`, `brfss_y_test.csv`, $N = 31,676$) were accessed, loaded, or evaluated.

---

## 2. Candidate Models and Selection Criteria

### A. Candidate Model Profiles
Five candidate models developed in Phase 7B were evaluated, alongside the empirical majority-class baseline:
1. **Logistic Regression (Standard):** Linear model with L2 regularization, unweighted loss objective (`class_weight=None`).
2. **Logistic Regression (Balanced):** Linear model with L2 regularization, class-weighted loss objective (`class_weight='balanced'`).
3. **Random Forest (Standard):** Non-linear ensemble of 100 decision trees (`max_depth=10`, `min_samples_leaf=5`), unweighted loss objective (`class_weight=None`).
4. **Random Forest (Balanced):** Non-linear ensemble of 100 decision trees (`max_depth=10`, `min_samples_leaf=5`), class-weighted loss objective (`class_weight='balanced'`).
5. **MLP Classifier (Interim Baseline):** Scikit-learn multi-layer perceptron with two hidden layers ($64, 32$), Adam optimizer, and internal $10\%$ early stopping ($14,782$ records holdout).
6. **Majority Class Baseline (Reference Control):** Unconditional predictor always outputting Class 1 (Up-to-Date). Included solely as an empirical baseline control, not as a deployable candidate.

### B. Multi-Criteria Selection Framework
Rather than relying solely on global accuracy or threshold-independent discrimination (ROC-AUC), candidate models were evaluated across a holistic, six-dimensional framework:

1. **Guidance Relevance & Class 0 Detection (Specificity & Class 0 Precision):**
   - In a colorectal screening guidance system, the primary intervention target consists of individuals who are **not up-to-date with screening recommendations (Class 0)**.
   - A model that classifies nearly all individuals as adherent fails to identify individuals needing screening awareness and guidance.
   - Specificity (True Negative Rate, $TN / [TN + FP]$) quantifies the proportion of non-adherent individuals successfully captured.
   - Class 0 Precision ($TN / [TN + FN]$) quantifies how often a prediction of non-adherence is correct.
2. **Adherence Preservation (Class 1 Recall & Precision):**
   - Sensitivity / Recall ($TP / [TP + FN]$) quantifies the proportion of actual up-to-date respondents correctly recognized.
   - Class 1 Precision ($TP / [TP + FP]$) quantifies the accuracy of up-to-date predictions.
3. **Threshold-Independent Discrimination (ROC-AUC & Average Precision):**
   - ROC-AUC measures overall ranking separation between classes across all possible decision thresholds.
   - Average Precision (AP) measures precision-recall curve integration, benchmarked against the empirical sample positive prevalence ($0.7394$).
4. **Model Complexity & Storage Footprint:**
   - Serialized binary file size on disk (`.joblib`).
   - Algorithmic simplicity, deployment overhead, and hardware requirements.
5. **Interpretability & Transparency:**
   - Linear transparency (parametric log-odds coefficients $\beta$) versus non-linear tree ensembles or multi-layer neural architectures.
6. **Architectural Maturity:**
   - Distinguishing permanent production-ready estimators from interim prototype implementations.

---

## 3. Validation Performance Comparison

The complete validation performance evaluated on `brfss_val.csv` ($N = 31,675$; $23,419$ Class 1 Up-to-Date, $8,256$ Class 0 Not Up-to-Date) at threshold $\tau = 0.50$ is presented below:

| Model | Class Weighting | Accuracy | Precision (Class 1) | Recall (Class 1) | Specificity (Class 0) | Precision (Class 0) | F1-Score | ROC-AUC | Average Precision (AP) | Serialized Size | TN | FP | FN | TP |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Majority Class Baseline** | N/A (Always 1) | $0.7394$ | $0.7394$ | $1.0000$ | $0.0000$ | $0.0000^*$ | $0.8501$ | $0.5000$ | $0.7394$ | — | 0 | 8,256 | 0 | 23,419 |
| **Logistic Regression (Standard)** | None | $0.7515$ | $0.7602$ | $0.9698$ | $0.1324$ | $0.6069$ | $0.8523$ | $0.6906$ | $0.8388$ | **1,391 B** | 1,093 | 7,163 | 708 | 22,711 |
| **Logistic Regression (Balanced)** | `balanced` | $0.6459$ | **$0.8342$** | $0.6503$ | **$0.6334$** | $0.3897$ | $0.7309$ | $0.6908$ | $0.8391$ | **1,407 B** | **5,229** | 3,027 | 8,189 | 15,230 |
| **Random Forest (Standard)** | None | $0.7575$ | $0.7690$ | $0.9605$ | $0.1816$ | **$0.6184$** | **$0.8541$** | $0.6939$ | $0.8424$ | 10.1 MB | 1,499 | 6,757 | 925 | 22,494 |
| **Random Forest (Balanced)** | `balanced` | $0.6878$ | $0.8250$ | $0.7333$ | $0.5586$ | $0.4248$ | $0.7764$ | $0.6932$ | $0.8421$ | 11.7 MB | 4,612 | 3,644 | 6,246 | 17,173 |
| **MLP Classifier (Interim Baseline)** | None | **$0.7590$** | $0.7742$ | $0.9514$ | $0.2131$ | $0.6074$ | $0.8537$ | **$0.6954$** | **$0.8428$** | 81.2 KB | 1,759 | 6,497 | 1,137 | 22,282 |

*\*Note: For the majority baseline, Class 0 is never predicted; precision denominator is zero and mathematically undefined. 0.0000 reflects the zero_division=0 reporting convention.*

---

## 4. Strengths and Limitations of Each Candidate

### A. The Accuracy and Imbalance Trade-Off
In the BRFSS cohort, $73.94\%$ of respondents are up-to-date with screening recommendations. This structural imbalance produces distinct trade-offs:
- **Standard Unweighted Models (Standard LR, Standard RF, Interim MLP):**
  - Because Class 1 accounts for nearly three-quarters of cases, standard unweighted models maximize overall accuracy ($75.15\% - 75.90\%$) by predicting Class 1 for over $90\%$ of individuals.
  - While they capture nearly all adherent individuals ($95.14\% - 96.98\%$ sensitivity), they fail to detect over $78\% - 86\%$ of non-adherent respondents ($FP = 6,497 - 7,163$).
  - For a colorectal guidance tool aimed at screening awareness, their default specificity ($13.24\% - 21.31\%$) is severely inadequate at threshold $\tau = 0.50$.
- **Balanced Class-Weighted Models (Balanced LR, Balanced RF):**
  - Inverse frequency weighting penalizes misclassifications of the minority non-adherent class ($w_0 \approx 1.919, w_1 \approx 0.676$).
  - This shifts the operating point to achieve meaningful non-adherence detection: specificity rises to **$55.86\%$** (Balanced RF) and **$63.34\%$** (Balanced LR), successfully capturing $4,612$ to $5,229$ non-adherent individuals.
  - The trade-off is a decrease in Class 1 sensitivity ($65.03\% - 73.33\%$) and overall accuracy ($64.59\% - 68.78\%$).

### B. Detailed Candidate Evaluation

#### 1. Logistic Regression (Balanced)
- **Key Strengths:**
  - **Highest Specificity:** Identifies **$63.34\%$** ($5,229 / 8,256$) of actual non-adherent respondents, the highest among all candidates.
  - **Highest Class 1 Precision:** $83.42\%$ of up-to-date predictions are correct.
  - **Threshold-Independent Discrimination:** Balanced Logistic Regression achieves ROC-AUC of 0.6908 and Average Precision of 0.8391. Its ROC-AUC is approximately 0.0025 below Balanced Random Forest (0.6932) and approximately 0.0046 below the MLP interim baseline (0.6954). These results indicate broadly comparable, but not identical, threshold-independent discrimination on this validation cohort.
  - **Storage & Deployment Profile:** The serialized model is only 1,407 bytes, indicating a very small storage footprint and potentially lower deployment overhead. Actual model-loading time and inference latency were not independently benchmarked.
  - **Interpretability:** Parametric model with transparent linear log-odds coefficients ($\beta$).
- **Key Limitations:**
  - Lower sensitivity on up-to-date individuals ($65.03\%$) than unweighted models ($95\% - 97\%$).
  - Lower Class 0 precision ($38.97\%$) than Balanced RF ($42.48\%$).
  - Raw scores reflect class-weighted loss and require calibration before being interpreted as posterior event rates.

#### 2. Random Forest (Balanced)
- **Key Strengths:**
  - **Superior Dual-Class Balance:** Achieves higher Class 1 sensitivity (**$73.33\%$** vs. $65.03\%$) and higher overall F1-score (**$0.7764$** vs. $0.7309$) than Balanced LR.
  - **Higher Class 0 Precision:** $42.48\%$ of non-adherent predictions are correct (versus $38.97\%$ for Balanced LR).
  - **Strong Discrimination:** ROC-AUC of $0.6932$ and AP of $0.8421$.
  - **Non-Linear Interactions:** Ensemble structure captures non-linear feature interactions without manual interaction engineering.
- **Key Limitations:**
  - Lower specificity (**$55.86\%$**) than Balanced LR ($63.34\%$), identifying $617$ fewer non-adherent respondents ($4,612$ vs. $5,229$).
  - **Substantial Storage Footprint:** Serialized binary is **$11.7$ MB** (~$8,340\times$ larger than Balanced LR).
  - Greater architectural complexity and lack of direct linear parametric transparency.

#### 3. MLP Classifier (Interim Baseline)
- **Key Strengths:**
  - Highest threshold-independent discrimination: **$\text{ROC-AUC} = 0.6954$** and **$\text{AP} = 0.8428$**.
  - Highest overall accuracy ($75.90\%$) and high Class 1 recall ($95.14\%$).
- **Key Limitations:**
  - Very low specificity at $\tau = 0.50$ (**$21.31\%$**), misclassifying $6,497$ non-adherent individuals.
  - Interim scikit-learn implementation without class-weighting or advanced deep learning regularizers.
  - Opaque black-box architecture lacking parameter interpretability.

#### 4. Standard Logistic Regression & Standard Random Forest
- **Key Strengths:**
  - High Class 1 recall ($96.05\% - 96.98\%$) and solid accuracy ($75.15\% - 75.75\%$).
- **Key Limitations:**
  - Severe specificity failure at default $\tau = 0.50$ ($13.24\%$ for LR Standard, $18.16\%$ for RF Standard), misclassifying $6,757 - 7,163$ non-adherent individuals.
  - Inappropriate as primary screening guidance models at uncalibrated default thresholds.

---

## 5. Provisional Model Recommendations

Based on empirical validation metrics, project guidance objectives, computational footprint, and model transparency, the following provisional recommendations are established:

```
================================================================================
                    PROVISIONAL BRFSS MODEL SELECTION
================================================================================
  PROVISIONAL PRIMARY CANDIDATE   : Logistic Regression (Balanced)
    Artifact                      : model/BRFSS/logistic_regression_balanced.joblib
    Architecture                  : Logistic Regression (solver='lbfgs', max_iter=1000)
    Class Weighting               : balanced (w0 ≈ 1.919, w1 ≈ 0.676)
    Validation Specificity        : 63.34% (5,229 / 8,256 non-adherent cases identified)
    Validation Sensitivity        : 65.03% (15,230 / 23,419 up-to-date cases identified)
    Validation Class 1 Precision  : 83.42%
    Validation Class 0 Precision  : 38.97%
    Validation ROC-AUC / AP       : 0.6908 / 0.8391
    Serialized Size               : 1,407 bytes

  PROVISIONAL SECONDARY CANDIDATE : Random Forest (Balanced)
    Artifact                      : model/BRFSS/random_forest_balanced.joblib
    Architecture                  : Random Forest (n_estimators=100, max_depth=10, min_samples_leaf=5)
    Class Weighting               : balanced
    Validation Specificity        : 55.86% (4,612 / 8,256 non-adherent cases identified)
    Validation Sensitivity        : 73.33% (17,173 / 23,419 up-to-date cases identified)
    Validation Class 1 Precision  : 82.50%
    Validation Class 0 Precision  : 42.48%
    Validation ROC-AUC / AP       : 0.6932 / 0.8421
    Serialized Size               : 11,736,953 bytes (11.7 MB)
================================================================================
```

---

## 6. Justification for Recommendations

### A. Why Logistic Regression (Balanced) is Recommended as Primary Candidate:
1. **Prioritizing Non-Adherent Identification:**
   In a colorectal screening awareness and guidance tool, failing to identify an individual who is overdue for screening represents a substantial omission. Balanced Logistic Regression achieves the **highest specificity ($63.34\%$)** across all evaluated models at $\tau = 0.50$, correctly capturing $5,229$ non-adherent respondents.
2. **Comparable Global Discrimination:**
   Balanced Logistic Regression achieves validation discrimination reasonably close to the more complex candidate models. This suggests that the linear model captures some useful predictive associations in the available features, although the results do not establish that a linear formulation fully captures the underlying relationships.
3. **Parametric Interpretability & Model Transparency:**
   The model's coefficients are inspectable and provide information about the associations represented by its fitted linear log-odds formulation. These coefficients are model parameters and must not be interpreted as causal effects.
4. **Storage & Deployment Profile:**
   The serialized model is only 1,407 bytes, indicating a very small storage footprint and potentially lower deployment overhead. Actual model-loading time and inference latency were not independently benchmarked.

### B. Why Random Forest (Balanced) is Recommended as Secondary Candidate:
1. **Higher Class 0 Precision:**
   When Balanced Random Forest predicts that a respondent is non-adherent, it is correct **$42.48\%$** of the time, compared to $38.97\%$ for Balanced Logistic Regression.
2. **Superior Adherent Sensitivity:**
   Balanced Random Forest correctly preserves adherence classification for **$73.33\%$** of up-to-date individuals ($17,173 / 23,419$), outperforming Balanced Logistic Regression ($65.03\%$) by $8.30$ percentage points ($1,943$ additional true positives).
3. **Non-Linear Interactions:**
   Random Forest serves as a robust non-linear baseline to benchmark against potential future deep learning architectures.
4. **Reason for Secondary Placement:**
   It is designated as secondary due to lower specificity ($55.86\%$ vs. $63.34\%$, missing $617$ more non-adherent cases) and an $8,340\times$ larger storage footprint ($11.7$ MB).

### C. Why Other Candidates Were Rejected as Primary Choices:
- **Majority Class Baseline:** Unconditional predictor with zero discriminative capability ($\text{ROC-AUC} = 0.50$) and zero specificity ($0.0\%$).
- **Logistic Regression (Standard):** Rejected due to near-zero specificity ($13.24\%$) at $\tau = 0.50$, misclassifying $7,163$ non-adherent individuals.
- **Random Forest (Standard):** Rejected due to poor specificity ($18.16\%$) at $\tau = 0.50$, misclassifying $6,757$ non-adherent individuals.
- **MLP Classifier (Interim Baseline):** Despite achieving the highest ROC-AUC ($0.6954$), its unweighted formulation yields inadequate specificity ($21.31\%$) at $\tau = 0.50$. Furthermore, it is an interim scikit-learn model, not a complete deep learning architecture.

---

## 7. Remaining Limitations and Methodological Cautions

> [!CAUTION]
> **Strict Methodological and Clinical Limitations:**
> 1. **Provisional Status — Not a Final Clinical Selection:**
>    This selection is strictly **provisional and comparative**. It reflects baseline behavior on an unweighted survey validation cohort. It must **not** be presented as a clinically validated or clinically optimal diagnostic tool.
> 2. **Fixed Threshold Dependency:**
>    Performance characteristics depend directly on the default operating threshold ($\tau = 0.50$). Decision thresholds have not been calibrated or tuned. Formal threshold optimization (e.g. Youden's Index, cost-sensitive threshold tuning) represents a distinct validation activity that would require separate evaluation.
> 3. **Uncalibrated Model Scores:**
>    Class-weighted model outputs represent modified optimization scores. They do not reflect true empirical posterior probabilities unless calibrated post-hoc (e.g., via Platt scaling or isotonic regression).
> 4. **Guideline Adherence vs. Cancer Diagnosis:**
>    `CRC_SCREENING_UPTODATE` captures self-reported screening guideline adherence. It does not measure active malignancy, polyp presence, future cancer incidence, or clinical risk.
> 5. **Cross-Sectional Non-Causality:**
>    BRFSS is cross-sectional. Feature associations reflect statistical correlations and do not demonstrate causal mechanisms.
> 6. **Unweighted ML vs. Survey Inference:**
>    Models were fitted on unweighted complete cases without complex survey weighting adjustments (`_LLCPWT`, strata, PSUs). They do not provide nationally representative epidemiological estimates.

---

## 8. Test-Set Quarantine Confirmation

The held-out test partition remained strictly protected throughout this selection process:
- **Files:** `datasets/BRFSS/processed/brfss_test.csv`, `brfss_X_test.csv`, `brfss_y_test.csv` ($N = 31,676$).
- **Quarantine Status:** **100% unaccessed, unloaded, and uninspected**.
- **Role:** The test partition is strictly quarantined until **Phase 7E (Final Test Evaluation)**, ensuring completely unbiased final model validation.

---

## 9. Final Provisional Selection Decision

```
================================================================================
               PHASE 7D STEP 2 PROVISIONAL SELECTION DECISION
================================================================================
  Task Objective                   : Select provisional BRFSS baseline model
  Primary Candidate Recommended    : Logistic Regression (Balanced)
  Secondary Candidate Recommended  : Random Forest (Balanced)
  Selection Basis                  : Specificity on Class 0 (63.34%), Class 1
                                     precision (83.42%), compact footprint (1.4 KB),
                                     linear interpretability, competitive ROC-AUC
  Final Model Confirmation Status  : RESERVED FOR PHASE 7E (Held-Out Test Set)
================================================================================
```

Provisional model selection for the BRFSS 2024 screening adherence component is complete. No further actions will be taken until explicit user approval is granted.

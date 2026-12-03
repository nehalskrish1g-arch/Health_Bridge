# Phase 7A: NHIS 2024 Model Training and Validation Report

**Project Title:** Multilingual Deep Learning-Based Multi-Cancer Health Awareness and Colorectal Guidance System
**Document:** `notebooks/07A_nhis_model_validation_report.md`
**Phase:** Phase 7A — NHIS Model Development & Validation Evaluation
**Audited Dataset:** National Health Interview Survey (NHIS) 2024 Sample Adult (`datasets/NHIS/processed/`)
**Execution Script:** `notebooks/07_nhis_model_training.py`
**Execution Date:** November 2026
**Status:** **Phase 7A Completed Successfully — Models Validated and Serialized**

---

## 1. Executive Summary

Phase 7A establishes the machine learning benchmarks for the **Cancer Health Awareness Component** of our multilingual health system using the preprocessed **NHIS 2024 Sample Adult dataset**. Three primary model families were trained on the training partition ($N = 21,882$) and evaluated **strictly on the validation partition ($N = 4,689$)**:

1. **Logistic Regression** (Standard unweighted and Balanced class-weighting)
2. **Random Forest Classifier** (Standard unweighted and Balanced class-weighting)
3. **Multi-Layer Perceptron (MLP)** (Interim Scikit-Learn baseline with internal training-subset early stopping; TensorFlow confirmed as uninstalled in the virtual environment)

To ensure scientific integrity against target class imbalance ($13.65\%$ cancer history positive), an empirical **Majority-Class Baseline** was evaluated as the control benchmark.

### Key Validation Findings:
- **Class Imbalance & Default Threshold Dynamics:** At the default decision threshold ($0.5$), standard unweighted models (Standard Logistic Regression, Standard MLP, and Majority Baseline) predict negative for all or nearly all cases. While reporting an apparent accuracy of **$86.35\%$**, their sensitivity is **$0.00\%$** (or $3.12\%$ for Standard Random Forest), illustrating why accuracy alone is a misleading metric for imbalanced survey classification.
- **Balanced Class-Weighting Impact:** Class weighting modifies the loss contribution of each class during training (weighting errors inversely proportional to class frequencies) rather than shifting decision thresholds internally. This changes the fitted model and its predicted-score distribution. At the fixed default decision threshold of **$0.50$**, **Logistic Regression (Balanced)** yields a **$75.00\%$ sensitivity (recall)** ($480 / 640$ validation positive cases captured) and **$65.79\%$ specificity (true negative rate)** ($2,664 / 4,049$ negative cases correctly identified), with an **ROC-AUC of $0.7735$** and an **F1-Score of $0.3832$**.
- **Discriminative Performance:** Across threshold-independent discrimination metrics:
  - **ROC-AUC:** Logistic Regression achieved the highest discrimination (**$0.7736$** Standard, **$0.7735$** Balanced), closely followed by MLP (**$0.7690$**) and Random Forest (**$0.7653$** Balanced, **$0.7647$** Standard).
  - **Average Precision (AP):** Computed via `average_precision_score`, MLP achieved an AP of **$0.3193$**, followed by Random Forest (**$0.3165$**) and Logistic Regression (**$0.3098$**), all substantially exceeding the naive baseline prevalence of **$0.1365$**.
- **Model-Specific Feature Importance:** In these fitted Random Forest models, continuous chronological age (`AGE_SCALED`) exhibits the highest model-specific Gini importance ($85.7\%$–$89.1\%$ of impurity reduction), followed by former smoking (`SMK_FORMER`, $3.3\%$–$3.7\%$), sex (`SEX_FEMALE`, $2.4\%$–$3.0\%$), and diagnosed diabetes (`DIABETES`, $1.8\%$–$2.2\%$). Gini importance is strictly model-specific, is structurally sensitive to continuous variables with many candidate split thresholds, and does not establish causation, biological mechanism, or population-level epidemiological determinants.
- **Test Set Protection:** The held-out test dataset (`nhis_test.csv`) was **strictly untouched, unloaded, and uninspected** throughout this phase.

---

## 2. Experimental Setup & Quality Integrity Checks

### A. Dataset Partitions and Verified Dimensions
All data were loaded from the verified Phase 6A outputs in `datasets/NHIS/processed/`:
- **Training Set (`nhis_train.csv`):** $21,882$ records ($70.00\%$)
  - Non-Cancer History ($0$): $18,896$ ($86.35\%$)
  - Cancer History ($1$): $2,986$ ($13.65\%$)
- **Validation Set (`nhis_val.csv`):** $4,689$ records ($15.00\%$)
  - Non-Cancer History ($0$): $4,049$ ($86.35\%$)
  - Cancer History ($1$): $640$ ($13.65\%$)
- **Test Set (`nhis_test.csv`):** $4,689$ records ($15.00\%$) — **STRICTLY QUARANTINED (NOT ACCESSED)**.

### B. Input Features and Metadata Quarantine
- **Model Feature Matrix ($X$, 9 Features):**
  1. `AGE_SCALED`: Continuous chronological age standardized strictly on Train ($\mu = 53.305548, \sigma = 18.646328$).
  2. `SEX_FEMALE`: Binary indicator ($1 = \text{Female}, 0 = \text{Male}$; Reference: Male).
  3. `DIABETES`: Binary indicator ($1 = \text{Diagnosed Diabetes}, 0 = \text{No reported diabetes}$).
  4. `BMI_UNDERWEIGHT`: Binary indicator ($1$ if $\text{BMI} < 18.5$, $0$ otherwise).
  5. `BMI_OVERWEIGHT`: Binary indicator ($1$ if $25.0 \le \text{BMI} < 30.0$, $0$ otherwise).
  6. `BMI_OBESE`: Binary indicator ($1$ if $\text{BMI} \ge 30.0$, $0$ otherwise; Reference: Normal Weight).
  7. `SMK_CURRENT_EVERYDAY`: Binary indicator ($1$ if everyday cigarette smoker, $0$ otherwise).
  8. `SMK_CURRENT_SOMEDAY`: Binary indicator ($1$ if someday cigarette smoker, $0$ otherwise).
  9. `SMK_FORMER`: Binary indicator ($1$ if former smoker, $0$ otherwise; Reference: Never Smoker).
- **Target Vector ($y$, 1 Column):**
  - `CANCER_HISTORY`: Binary self-reported physician diagnosis of cancer ($1 = \text{Yes}, 0 = \text{No}$).
- **Quarantined Survey Metadata (4 Columns Excluded from $X$):**
  - `HHX`: Household serial number.
  - `WTFA_A`: Final annual sample adult survey weight.
  - `PSTRAT`: Pseudo-stratum for variance estimation.
  - `PPSU`: Pseudo-PSU for cluster-level variance estimation.
- **Pre-Training Assertions:**
  - `✓` Exact row counts verified ($21,882$ train, $4,689$ val).
  - `✓` Exactly 9 model features confirmed in both partitions.
  - `✓` Zero missing values (`NaN`) in $X_{\text{train}}$, $y_{\text{train}}$, $X_{\text{val}}$, $y_{\text{val}}$.
  - `✓` Zero metadata or target leakage into feature matrices.

---

## 3. Model Configurations & Training Parameters

Random seed `42` was enforced across all stochastic estimators. Full hyperparameters are preserved in `model/NHIS/model_configs.json`:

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

> [!NOTE]
> **Environment Architecture & Early Stopping Mechanism for Multi-Layer Perceptron:**
> 1. **Framework Selection:** Prior to model instantiation, the virtual environment was checked for TensorFlow/Keras. Because TensorFlow was not installed in the active environment, per prompt directives, it was not automatically installed. Instead, `sklearn.neural_network.MLPClassifier` was instantiated as an **interim MLP baseline**. In future phases (e.g. Phase 7C), a dedicated TensorFlow/Keras or PyTorch environment can be configured to train deep neural architectures.
> 2. **Early Stopping Operation:** In scikit-learn, `MLPClassifier(early_stopping=True, validation_fraction=0.1, n_iter_no_change=10)` internally sets aside a random $10\%$ stratified holdout subset of the *training dataset* ($10\%$ of $21,882 \approx 2,188$ records) passed to `fit(X_train, y_train)` to monitor validation score convergence during iterative solver updates. It **does not access or evaluate the external validation file (`nhis_val.csv`) during fitting**. The model executed for 12 iterations before meeting the early stopping criterion. The external validation set was evaluated strictly post-hoc after all model training was finalized.

---

## 4. Validation Performance & Comparative Results

All models were evaluated on the validation cohort ($N = 4,689$). The initial classification threshold was fixed at the standard default of **$\tau = 0.5$**.

### Metric Definitions and Calculation Specifications
- **Accuracy:** $(TP + TN) / (TP + TN + FP + FN)$
- **Precision (Positive Predictive Value):** $TP / (TP + FP)$ (set to $0.0$ when $TP + FP = 0$)
- **Recall / Sensitivity (True Positive Rate):** $TP / (TP + FN)$
- **Specificity (True Negative Rate):** $TN / (TN + FP)$, quantifying the proportion of actual negative cases correctly identified as negative.
- **F1-Score:** Harmonic mean of precision and recall: $2 \cdot (\text{Precision} \cdot \text{Recall}) / (\text{Precision} + \text{Recall})$.
- **ROC-AUC:** Area under the Receiver Operating Characteristic curve across all classification thresholds.
- **Average Precision (AP):** Computed strictly via `sklearn.metrics.average_precision_score`, which calculates the weighted mean of precisions achieved at each recall threshold:
  $$\text{AP} = \sum_{n} (R_n - R_{n-1}) P_n$$
  *Note:* Average Precision summarizes the precision-recall curve using exact step integration, avoiding the linear interpolation overestimates of the trapezoidal rule (`auc(recall, precision)`). The naive baseline AP equals the positive prevalence in the sample ($0.1365$).

### Comprehensive Validation Metrics Table
*(Saved to `model/NHIS/nhis_model_comparison.csv`)*

| Model | Class Weighting | Accuracy | Precision | Recall (Sens.) | Specificity (TNR) | F1-Score | ROC-AUC | Average Precision (AP) | TN | FP | FN | TP |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Majority Class Baseline** | N/A (Always 0) | $0.8635$ | $0.0000$ | $0.0000$ | $1.0000$ | $0.0000$ | $0.5000$ | $0.1365$ | 4,049 | 0 | 640 | 0 |
| **Logistic Regression (Standard)** | None | $0.8635$ | $0.0000$ | $0.0000$ | $1.0000$ | $0.0000$ | **$0.7736$** | $0.3098$ | 4,049 | 0 | 640 | 0 |
| **Logistic Regression (Balanced)** | `balanced` | $0.6705$ | $0.2574$ | **$0.7500$** | $0.6579$ | **$0.3832$** | **$0.7735$** | $0.3092$ | 2,664 | 1,385 | 160 | 480 |
| **Random Forest (Standard)** | None | $0.8631$ | **$0.4762$** | $0.0312$ | $0.9946$ | $0.0587$ | $0.7647$ | $0.3165$ | 4,027 | 22 | 620 | 20 |
| **Random Forest (Balanced)** | `balanced` | $0.6511$ | $0.2472$ | **$0.7609$** | $0.6337$ | $0.3732$ | $0.7653$ | $0.3153$ | 2,566 | 1,483 | 153 | 487 |
| **MLP Classifier (Interim Baseline)** | None | $0.8635$ | $0.0000$ | $0.0000$ | $1.0000$ | $0.0000$ | $0.7690$ | **$0.3193$** | 4,049 | 0 | 640 | 0 |

---

## 5. In-Depth Technical Analysis

### A. Class Imbalance and Threshold Dynamics
In public health survey data, positive self-reported cancer-history classification is relatively rare in the general adult population ($13.65\%$ in NHIS 2024). This structural imbalance has profound mathematical consequences:
1. **The Accuracy Paradox:** The naive Majority-Class Baseline (predicting $0$ for every individual) achieves an apparent accuracy of **$86.35\%$** by correctly identifying the $4,049$ non-cancer respondents, while failing to detect a single cancer history case ($0 / 640$, recall $= 0.00\%$).
2. **Default Threshold Suppression in Standard Estimators:** Both Standard Logistic Regression and the interim MLP generate continuous model scores / predicted probabilities that reflect the low positive prevalence in the training sample; consequently, almost all predicted probabilities remain below $0.50$ ($\hat{P}(Y=1|X) < 0.50$). Applying the fixed uncalibrated default threshold of $0.50$ results in negative predictions across all $4,689$ respondents, rendering them behaviorally indistinguishable from the majority baseline at that specific operating threshold. These outputs are raw model scores and must not be interpreted as verified or calibrated posterior probabilities.
3. **Threshold-Independent Discrimination:** Despite the zero recall at $\tau = 0.50$, Standard Logistic Regression and MLP exhibit moderate discrimination across continuous probability thresholds, with ROC-AUCs of **$0.7736$** and **$0.7690$**, and Average Precision (AP) values of **$0.3098$** and **$0.3193$** (more than double the random prevalence baseline of $0.1365$).

### B. Precision vs. Recall Trade-off Under Class Weighting
Class weighting adjusts the loss function to penalize misclassification of the minority class proportionally to inverse class frequencies ($w_1 \approx 3.66, w_0 \approx 0.58$):
- **Logistic Regression (Balanced):**
  - **Recall (Sensitivity):** Increases from $0.00\%$ to **$75.00\%$**, capturing $480$ of the $640$ validation positive cases.
  - **Precision:** Measures **$25.74\%$**, resulting in $1,385$ false positives out of $1,865$ total predicted positives.
  - **Specificity (True Negative Rate):** Decreases from $100.00\%$ to **$65.79\%$** ($2,664 / 4,049$ negative cases correctly identified).
  - **F1-Score:** Increases from $0.0000$ to **$0.3832$** (highest overall across all evaluated models at threshold $0.5$).
- **Random Forest (Balanced):**
  - **Recall (Sensitivity):** Achieves **$76.09\%$** ($487 / 640$ true positives).
  - **Precision:** $24.72\%$ with $1,483$ false positives.
  - **Specificity (True Negative Rate):** $63.37\%$ ($2,566 / 4,049$ negative cases correctly identified).
  - **F1-Score:** **$0.3732$**.

From a technical classification standpoint, class weighting modifies the decision boundary by penalizing false negatives more heavily than false positives. In imbalanced detection tasks where identifying positive instances is prioritized, this operating point accepts a higher false-positive rate and lower precision ($24.7\% - 25.7\%$) in exchange for capturing roughly three-quarters of all positive cases ($75.0\% - 76.1\%$ sensitivity). Conversely, unweighted models at the default $0.5$ threshold achieve near-$100\%$ specificity at the cost of near-zero recall.

---

## 6. Random Forest Feature Importance Analysis

Feature importances were computed via Gini impurity decrease (mean decrease in impurity) for both standard and balanced Random Forest models:

| Feature Name | Input Variable | Gini Importance (Standard RF) | Gini Importance (Balanced RF) | Model-Specific Importance Description |
| :--- | :--- | :---: | :---: | :--- |
| **`AGE_SCALED`** | Continuous Chronological Age | **$0.8574$ (85.7%)** | **$0.8906$ (89.1%)** | Highest model-specific Gini importance; accounts for most split-criterion impurity reduction in these trees. |
| **`SMK_FORMER`** | Former Cigarette Smoker | $0.0369$ (3.7%) | $0.0326$ (3.3%) | Second-ranked feature by tree impurity reduction in both models. |
| **`SEX_FEMALE`** | Female Sex Indicator | $0.0300$ (3.0%) | $0.0239$ (2.4%) | Third-ranked feature contributing modest impurity reduction. |
| **`DIABETES`** | Diagnosed Diabetes Indicator | $0.0222$ (2.2%) | $0.0180$ (1.8%) | Fourth-ranked feature contributing modest impurity reduction. |
| **`BMI_OBESE`** | $\text{BMI} \ge 30.0$ | $0.0160$ (1.6%) | $0.0099$ (1.0%) | Low-to-moderate impurity contribution among obesity indicators. |
| **`BMI_OVERWEIGHT`** | $25.0 \le \text{BMI} < 30.0$ | $0.0136$ (1.4%) | $0.0077$ (0.8%) | Low impurity contribution among overweight indicators. |
| **`SMK_CURRENT_EVERYDAY`** | Current Everyday Smoker | $0.0123$ (1.2%) | $0.0098$ (1.0%) | Low impurity contribution among active smoking indicators. |
| **`BMI_UNDERWEIGHT`** | $\text{BMI} < 18.5$ | $0.0071$ (0.7%) | $0.0033$ (0.3%) | Minimal impurity contribution; low-frequency category. |
| **`SMK_CURRENT_SOMEDAY`** | Current Someday Smoker | $0.0044$ (0.4%) | $0.0040$ (0.4%) | Lowest impurity contribution among smoking indicators. |

> [!NOTE]
> **Methodological Limitations of Gini Feature Importance:**
> 1. **Model-Specific Metric:** Gini feature importance (Mean Decrease in Impurity, MDI) measures the total reduction in node Gini impurity brought about by a feature across all trees in the ensemble. It is strictly an internal property of the fitted Random Forest and cannot be generalized as an intrinsic measure of biological importance.
> 2. **Continuous Variable Splitting Bias:** MDI is structurally biased toward continuous variables with many unique numerical values (such as `AGE_SCALED`), which provide far more candidate split thresholds during tree construction than single binary dummy indicators (e.g., `DIABETES` or `SMK_CURRENT_SOMEDAY`).
> 3. **Non-Causality:** Statistical association within decision trees reflects empirical correlation in cross-sectional survey data and **does not establish biological causality, oncological mechanism, or etiology**. Chronological age correlates with cumulative somatic lifetime exposure, but high feature importance does not demonstrate a causal pathway.

---

## 7. Generated Visualizations

All validation plots were generated at 300 DPI and saved under `model/NHIS/plots/`:

1. **ROC Curves (`roc_curves.png`):** Displays true positive rate vs. false positive rate across all probability thresholds, indicating moderate discrimination ($AUC \approx 0.765 - 0.774$) above the diagonal chance line ($0.50$).
2. **Precision-Recall Curves (`precision_recall_curves.png`):** Displays precision vs. recall across varying decision thresholds. While curve trajectories illustrate precision-recall trade-offs at different operating points, all trained models achieve Average Precision values ($\text{AP} \approx 0.309 - 0.319$) that exceed the baseline empirical positive prevalence ($0.1365$).
3. **Confusion Matrices (`confusion_matrices.png`):** A $2 \times 3$ grid displaying exact counts of $TN, FP, FN, TP$ across all five models and the majority baseline, highlighting the sensitivity shift under balanced class weighting.
4. **Feature Importance (`rf_feature_importance.png`):** Horizontal bar chart comparing Gini importances between Standard and Balanced Random Forest models.

---

## 8. Provisional Baseline Model Selection

### **Provisional Candidate: Logistic Regression (Balanced)**
- **Artifact:** `model/NHIS/logistic_regression_balanced.joblib`
- **Validation Metrics (Threshold $\tau = 0.50$):**
  - **ROC-AUC:** **$0.7735$** (highest discrimination among balanced models; tied with unweighted LR at $0.7736$)
  - **Average Precision (AP):** **$0.3092$** (substantially above naive prevalence of $0.1365$)
  - **Recall / Sensitivity:** **$75.00\%$** ($480 / 640$ positive cancer cases detected)
  - **Specificity (True Negative Rate):** **$65.79\%$** ($2,664 / 4,049$ negative cases correctly identified)
  - **Balanced Accuracy:** $\frac{0.7500 + 0.6579}{2} = \mathbf{70.40\%}$
  - **F1-Score:** **$0.3832$** (highest among all evaluated models at $\tau = 0.50$)

### **Methodological Rationale for Provisional Selection:**
1. **Competitive Discrimination:** Logistic Regression matches or exceeds the non-linear baselines in ROC-AUC ($0.7735$ vs. $0.7653$ for RF Balanced and $0.7690$ for MLP), indicating that the predictive signal across age, sex, smoking, and diabetes is captured effectively by a generalized linear model.
2. **Sensitivity-Prioritizing Operating Point at Default Threshold:** At $\tau = 0.50$, standard unweighted estimators predict negative across all cases ($0.0\%$ recall). In contrast, the balanced model provides a sensitivity-prioritizing operating point that captures $75.00\%$ of true positive instances with a $65.79\%$ true negative rate.
3. **Model-Specific Parametric Interpretation (Log-Odds & Odds Ratios):** In logistic regression, raw fitted weights represent **adjusted log-odds coefficients ($\beta$)**, and their exponentiated values ($\exp(\beta)$) represent **odds ratios (OR)** conditional on the other predictors in the model:
   - `AGE_SCALED`: $\beta = +1.2598 \implies \text{OR} = \exp(1.2598) \approx 3.52$ (each 1-SD increase of $18.65$ years corresponds to a $3.52$-fold increase in the model's fitted odds of reported cancer history).
   - `BMI_UNDERWEIGHT`: $\beta = +0.2388 \implies \text{OR} = \exp(0.2388) \approx 1.27$ relative to normal weight.
   - `SMK_FORMER`: $\beta = +0.2158 \implies \text{OR} = \exp(0.2158) \approx 1.24$ relative to never smokers.
   - `SMK_CURRENT_EVERYDAY`: $\beta = +0.1332 \implies \text{OR} = \exp(0.1332) \approx 1.14$ relative to never smokers.
   - `SEX_FEMALE`: $\beta = +0.1146 \implies \text{OR} = \exp(0.1146) \approx 1.12$ relative to males.
   - `DIABETES`: $\beta = -0.0262 \implies \text{OR} = \exp(-0.0262) \approx 0.97$ relative to no reported diabetes.
   - `BMI_OVERWEIGHT`: $\beta = -0.0604 \implies \text{OR} = \exp(-0.0604) \approx 0.94$ relative to normal weight.
   - `SMK_CURRENT_SOMEDAY`: $\beta = -0.1508 \implies \text{OR} = \exp(-0.1508) \approx 0.86$ relative to never smokers.
   - `BMI_OBESE`: $\beta = +0.0015 \implies \text{OR} = \exp(0.0015) \approx 1.00$ relative to normal weight.

4. **Epidemiological & Design Distinctions (Non-Epidemiological Caveat):**
   - **Class-Weighted Objective:** These coefficients and odds ratios are derived directly from the **class-weighted Logistic Regression model** (`class_weight='balanced'`). Because inverse class frequency weighting re-weights minority positive errors ($\approx 3.66\times$) relative to majority errors ($\approx 0.58\times$), the fitted objective differs fundamentally from maximum likelihood estimation on the true sample distribution. Consequently, these odds ratios are **model-specific classification parameters and must NOT be presented as population-representative epidemiological effect estimates**.
   - **Unweighted Complete Cases:** The model was trained on unweighted complete cases without survey-design adjustments (such as Taylor-series linearization or Sample Adult sampling weights `WTFA_A`). They reflect the mathematical optimization of a weighted empirical risk for classification, not design-corrected public health epidemiology.
5. **Calibration Caveat:** We explicitly do **not** claim probability calibration for the balanced logistic regression model. Down-weighting majority instances changes the predicted-score distribution, meaning raw model output scores do not reflect empirical population event rates unless formally recalibrated post-hoc (e.g. via Platt scaling or isotonic regression).
6. **Lightweight Deployment Footprint:** The serialized joblib artifact is only **$1,343$ bytes**, enabling instantaneous loading and minimal computational overhead.

---

## 9. Scientific and Methodological Boundaries

> [!CAUTION]
> **Strict Clinical & Methodological Limitations:**
> 1. **Historical Retrospective Target:** `CANCER_HISTORY` captures whether an adult respondent has **ever been told by a doctor that they had cancer**. It reflects past medical history and health awareness. It must **never** be interpreted or marketed as:
>    - Predicting future cancer risk or individual onset probability.
>    - Diagnosing current or active malignancy.
>    - Providing individualized medical or clinical risk estimates.
> 2. **Cross-Sectional Non-Causality:** The NHIS dataset is cross-sectional. Positive associations between diabetes, smoking, or BMI and cancer history **do not prove biological causation** (e.g., this model does not prove diabetes causes cancer). Reverse causality and unmeasured confounding (e.g. socioeconomic status, genetics, environmental exposures) cannot be ruled out.
> 3. **Unweighted ML vs. Survey Inference:** Model training was conducted on unweighted complete cases. The preservation of survey weights (`WTFA_A`), strata (`PSTRAT`), and PSUs (`PPSU`) does **not** confer design-corrected variance or nationally representative prevalence estimates to these standard machine learning models.
> 4. **Test Set Quarantine:** The test dataset (`nhis_test.csv`, $N = 4,689$) remained **100% unaccessed, unloaded, and uninspected**. It is strictly reserved for Phase 7E / final evaluation.

---

## 10. Summary of Generated Artifacts

| Artifact Name | Path | Description | Verified Status |
| :--- | :--- | :--- | :---: |
| **Training Script** | `notebooks/07_nhis_model_training.py` | Complete reproducible training & validation script | Executed (Exit Code 0) |
| **Validation Report** | `notebooks/07A_nhis_model_validation_report.md` | Comprehensive Phase 7A validation report | Documented |
| **Comparison CSV** | `model/NHIS/nhis_model_comparison.csv` | Full metric comparison across all 6 evaluated models | Saved |
| **Configs JSON** | `model/NHIS/model_configs.json` | Detailed hyperparameters for reproducibility | Saved |
| **LR Standard Artifact** | `model/NHIS/logistic_regression_standard.joblib` | Serialized standard Logistic Regression (1,327 bytes) | Reload & Predict Verified |
| **LR Balanced Artifact** | `model/NHIS/logistic_regression_balanced.joblib` | Serialized balanced Logistic Regression (1,343 bytes) | Reload & Predict Verified |
| **RF Standard Artifact** | `model/NHIS/random_forest_standard.joblib` | Serialized standard Random Forest (5.17 MB) | Reload & Predict Verified |
| **RF Balanced Artifact** | `model/NHIS/random_forest_balanced.joblib` | Serialized balanced Random Forest (5.22 MB) | Reload & Predict Verified |
| **MLP Interim Artifact** | `model/NHIS/mlp_classifier_interim.joblib` | Serialized Scikit-Learn MLP baseline (74.7 KB) | Reload & Predict Verified |
| **ROC Plot** | `model/NHIS/plots/roc_curves.png` | High-res comparison of ROC curves | Generated (300 DPI) |
| **PR Plot** | `model/NHIS/plots/precision_recall_curves.png` | High-res comparison of PR curves | Generated (300 DPI) |
| **Confusion Matrices** | `model/NHIS/plots/confusion_matrices.png` | High-res $2 \times 3$ grid of confusion matrices | Generated (300 DPI) |
| **Feature Importance** | `model/NHIS/plots/rf_feature_importance.png` | High-res Gini feature importance bar chart | Generated (300 DPI) |

---

## 11. Conclusion & Phase 7A Sign-Off

Phase 7A has successfully established reproducible, leak-free baseline models for the NHIS 2024 cancer health awareness component. All required models, baselines, plots, and metrics have been generated, audited, and serialized without modifying any upstream preprocessing outputs or accessing the test dataset.

**Awaiting user review and approval before proceeding to Phase 7B (BRFSS Model Development).**

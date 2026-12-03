# Phase 7F — Step 3: BRFSS Deep Learning Held-Out Test Evaluation Report

**Project:** Multilingual Deep Learning-Based Multi-Cancer Health Awareness and Colorectal Guidance System
**Phase:** Phase 7F — Step 3 (Final Held-Out Test Evaluation)
**Dataset:** BRFSS 2024 (`CRC_SCREENING_UPTODATE`)
**Evaluation Script:** `notebooks/07F_brfss_deep_learning_test_evaluation.py`
**Status:** Completed (Frozen Model Evaluated Once on Untouched Held-Out Test Split)

---

## 1. Evaluation Objective

This report documents the final, independent evaluation of the frozen TensorFlow/Keras tabular Multi-Layer Perceptron (`model/BRFSS_DL/selected_mlp_model.keras`) selected and approved in Phase 7F Step 2, using the previously untouched BRFSS 2024 held-out test split (`brfss_X_test.csv` and `brfss_y_test.csv`).

No retraining, weight updates, threshold tuning, preprocessing changes, or post-hoc model re-selection were performed.

---

## 2. Frozen Model & Configuration Details

Pre-evaluation verification was executed **before** loading the test dataset:

| Property | Verified Value |
| :--- | :--- |
| **Model Artifact** | `model/BRFSS_DL/selected_mlp_model.keras` |
| **Selected Experiment** | `mlp_class_weighted` (`MLP (Class-Weighted BCE)`) |
| **Architecture** | `Input(13) -> Dense(64, relu) -> Dropout(0.25) -> Dense(32, relu) -> Dropout(0.15) -> Dense(16, relu) -> Dense(1, sigmoid)` |
| **Input Shape** | `(None, 13)` |
| **Trainable Parameters** | `3,521` |
| **Frozen Decision Threshold** | `0.50` |
| **Target Encoding** | `Class 1 = Up-to-Date` (positive class); `Class 0 = Not Up-to-Date` (negative class) |
| **Config Source** | `model/BRFSS_DL/selected_model_config.json` |
| **Environment (`.venv_tf`)** | Python `3.12.0`, TensorFlow `2.21.0`, Keras `3.15.1`, NumPy `2.5.5`, pandas `3.1.1`, scikit-learn `1.9.1` |

---

## 3. Held-Out Test Dataset Verification

Only `datasets/BRFSS/processed/brfss_X_test.csv` and `datasets/BRFSS/processed/brfss_y_test.csv` were loaded:

- **Dimensions:** `31,676` rows × `13` features (matching `31,676` target rows)
- **Feature Order:** Verified exact match to the 13-feature list in `selected_model_config.json`:
  `AGE_SCALED`, `SEX_MALE`, `SEX_FEMALE`, `BMI_UNDERWEIGHT`, `BMI_NORMAL`, `BMI_OVERWEIGHT`, `BMI_OBESE`, `SMK_EVERYDAY`, `SMK_SOMEDAY`, `SMK_FORMER`, `SMK_NEVER`, `DIABETES`, `EXERCISE`
- **Target Distribution (`CRC_SCREENING_UPTODATE`):**
  - `Class 1 (Up-to-Date)`: `23,432` (`73.97%`)
  - `Class 0 (Not Up-to-Date)`: `8,244` (`26.03%`)
- **Data Integrity:** Strictly binary `{0, 1}` targets; `0` missing (`NaN`) or infinite (`Inf`) values in features or labels.

---

## 4. Final Held-Out Test Metrics (Threshold = 0.50)

| Metric | Held-Out Test Value | Definition / Scope |
| :--- | :---: | :--- |
| **Accuracy** | `0.6766` (`67.66%`) | Overall proportion correct (`(TP + TN) / 31,676`) |
| **Class 1 Precision** | `0.8260` (`82.60%`) | `TP / (TP + FP)` (`Up-to-Date` positive predictive value) |
| **Class 1 Recall / Sensitivity** | `0.7130` (`71.30%`) | `TP / (TP + FN)` (recall for `Up-to-Date`) |
| **Class 0 Recall / Specificity** | `0.5731` (`57.31%`) | `TN / (TN + FP)` (recall for `Not Up-to-Date`) |
| **Class 0 Precision / NPV** | `0.4126` (`41.26%`) | `TN / (TN + FN)` (`Not Up-to-Date` predictive value) |
| **Class 1 F1-Score** | `0.7653` | Harmonic mean of Class 1 Precision and Class 1 Recall |
| **ROC-AUC** | `0.6929` | Area under the ROC curve (`roc_auc_score`) |
| **PR-AUC (Average Precision)** | `0.8433` | Average Precision (`average_precision_score`) vs. `0.7397` Class 1 prevalence baseline (`+0.1036` lift) |

### Classification Report

```text
                          precision    recall  f1-score   support

Class 0 (Not Up-to-Date)     0.4126    0.5731    0.4798      8244
    Class 1 (Up-to-Date)     0.8260    0.7130    0.7653     23432

                accuracy                         0.6766     31676
               macro avg     0.6193    0.6431    0.6226     31676
            weighted avg     0.7184    0.6766    0.6910     31676
```

---

## 5. Confusion Matrix Interpretation

Held-out test confusion matrix at threshold `0.50` (`N = 31,676`):

| | Predicted Class 0 (`Not Up-to-Date`) | Predicted Class 1 (`Up-to-Date`) |
| :--- | :---: | :---: |
| **Actual Class 0 (`Not Up-to-Date`, `n = 8,244`)** | `TN = 4,725` | `FP = 3,519` |
| **Actual Class 1 (`Up-to-Date`, `n = 23,432`)** | `FN = 6,726` | `TP = 16,706` |

- **Class 1 (`Up-to-Date`):** Of `23,432` self-reported up-to-date respondents, `16,706` (`71.30%`) are correctly identified (`TP`), while `6,726` (`28.70%`) are predicted as Class 0 (`FN`). When the model predicts Class 1 (`20,225` total predictions), `82.60%` are truly Class 1.
- **Class 0 (`Not Up-to-Date`):** Of `8,244` self-reported not-up-to-date respondents, `4,725` (`57.31%`) are correctly identified (`TN`), while `3,519` (`42.69%`) are misclassified as Class 1 (`FP`). Because of the `6,726` false negatives from the larger Class 1 group, Class 0 Precision (NPV) is `41.26%` (`4,725 / 11,451`), reflecting the expected precision–recall trade-off of class-weighted training under `73.97% / 26.03%` class imbalance.

---

## 6. Validation vs. Held-Out Test Comparison

| Metric | Validation (`N = 31,675`) | Held-Out Test (`N = 31,676`) | Difference (`Test - Val`) |
| :--- | :---: | :---: | :---: |
| **Accuracy** | `0.6795` | `0.6766` | `-0.0030` |
| **Class 1 Precision** | `0.8294` | `0.8260` | `-0.0034` |
| **Class 1 Recall / Sensitivity** | `0.7132` | `0.7130` | `-0.0003` |
| **Class 0 Recall / Specificity** | `0.5839` | `0.5731` | `-0.0108` |
| **Class 0 Precision / NPV** | `0.4179` | `0.4126` | `-0.0052` |
| **Class 1 F1-Score** | `0.7669` | `0.7653` | `-0.0016` |
| **ROC-AUC** | `0.6956` | `0.6929` | `-0.0027` |
| **PR-AUC (Average Precision)** | `0.8429` | `0.8433` | `+0.0004` |

Validation and held-out test metrics align closely across all measures (all differences within `±0.011`, with `Accuracy` `-0.0030`, `ROC-AUC` `-0.0027`, `PR-AUC (AP)` `+0.0004`, and `Class 0 Recall / Specificity` `-0.0108`), confirming stable generalization of the frozen `mlp_class_weighted` model with no evidence of overfitting to the validation split.

- **Average Precision vs. Trapezoidal PR-Curve Area:** `PR-AUC` (`0.8433`) was computed via `sklearn.metrics.average_precision_score(y_test, y_prob)` (Average Precision: recall-increment-weighted mean of precision across thresholds), which is distinct from trapezoidal/interpolated PR-curve area (`sklearn.metrics.auc(recall, precision)`). Against the test Class 1 prevalence baseline (`0.7397`), `AP = 0.8433` represents a `+0.1036` lift.
- **Survey-Derived Feature & Class-Imbalance Limitations:** Because the 13 inputs represent coarse demographic and lifestyle survey variables (`AGE_SCALED`, `SEX_*`, `BMI_*`, `SMK_*`, `DIABETES`, `EXERCISE`), overall discrimination remains moderate (`ROC-AUC = 0.6929`). Under `73.97% / 26.03%` class imbalance, class-weighted training maintains `Class 0 Recall = 0.5731` at the cost of `Class 0 Precision = 0.4126` (`FN = 6,726`).
- **Preservation Confirmation:** No retraining, weight modification, preprocessing refit, threshold tuning (`0.50` frozen), or test-based model re-selection occurred.

---

## 7. Saved Artifacts & Visualizations (`model/BRFSS_DL/test_evaluation/`)

- `model/BRFSS_DL/test_evaluation/test_metrics.csv`
- `model/BRFSS_DL/test_evaluation/test_metrics.json`
- `model/BRFSS_DL/test_evaluation/classification_report.txt`
- `model/BRFSS_DL/test_evaluation/validation_vs_test_comparison.csv`
- `model/BRFSS_DL/test_evaluation/plots/test_confusion_matrix.png`
- `model/BRFSS_DL/test_evaluation/plots/test_roc_curve.png`
- `model/BRFSS_DL/test_evaluation/plots/test_pr_curve.png`

---

## 8. Scientific and Medical Limitations

- The target (`CRC_SCREENING_UPTODATE`) represents **self-reported colorectal cancer screening status** in BRFSS 2024 survey respondents.
- This model **does not diagnose colorectal cancer**.
- It **does not predict future cancer risk**.
- It **is not a clinical screening eligibility tool**.
- It **must not determine an individual's medical screening decisions**.
- All results describe **statistical patterns in the BRFSS survey dataset** only and are intended solely for population-level health-awareness research.

---

## 9. Final Status

**CONDITIONAL PASS** — Final held-out test evaluation completed successfully on the frozen `selected_mlp_model.keras` (`mlp_class_weighted`) at threshold `0.50` with stable validation-to-test generalization; conditional upon documented limitations (moderate `ROC-AUC = 0.6929` from 13 survey-only predictors, `Class 0 Precision = 0.4126` under class imbalance, and strictly non-clinical research-only scope).

# Phase 7F — Step 2: BRFSS Deep Learning Model Training and Validation Report

**Project:** Multilingual Deep Learning-Based Multi-Cancer Health Awareness and Colorectal Guidance System
**Phase:** Phase 7F — Step 2 (TensorFlow/Keras Tabular MLP Training & Validation)
**Dataset:** BRFSS 2024 (`CRC_SCREENING_UPTODATE`)
**Status:** Completed (Validation Stage Only — Held-Out Test Set Untouched)

---

## 1. Scope and Scientific Disclaimer

This report documents the training and validation of a genuine TensorFlow/Keras tabular Multi-Layer Perceptron (MLP) on the BRFSS 2024 colorectal cancer screening-status splits (`brfss_X_train.csv`, `brfss_y_train.csv`, `brfss_X_val.csv`, `brfss_y_val.csv`).

> **Important Scope Notice:** This model learns **survey-derived colorectal screening-status patterns** (`CRC_SCREENING_UPTODATE`) from self-reported BRFSS 2024 respondent variables. It is **not** a cancer diagnostic model, **not** a future cancer risk predictor, **not** an AI medical prescription system, and **not** a substitute for clinical advice.

---

## 2. Environment and Library Versions

An isolated Python 3.12 virtual environment (`.venv_tf`) was created without modifying the existing `.venv` environment used by the Flask application and classical ML pipeline.

| Component | Verified Version / Details |
| :--- | :--- |
| Virtual Environment | `.venv_tf` (isolated) |
| Python | `3.12.0` |
| TensorFlow | `2.21.0` |
| Keras | `3.15.1` |
| NumPy | `2.5.5` |
| pandas | `3.1.1` |
| scikit-learn | `1.9.1` |
| matplotlib | `3.11.2` |
| Hardware Execution | CPU (native Windows TensorFlow 2.21.0 with oneDNN / AVX2 / AVX_VNNI) |

TensorFlow import and tensor arithmetic (`tf.constant([[1.0, 2.0]]) + tf.constant([[3.0, 4.0]]) -> [[4.0, 6.0]]`) were verified prior to training.

---

## 3. Pre-Training Dataset Verification

Only the existing training and validation splits were loaded. **Held-out test files (`brfss_X_test.csv`, `brfss_y_test.csv`, `brfss_test.csv`) were never loaded or inspected.**

| Split | Rows | Features | Class 1 (`Up-to-Date`) | Class 0 (`Not Up-to-Date`) | NaN / Inf |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Training (`brfss_X_train.csv`, `brfss_y_train.csv`) | `147,818` | `13` | `109,312` (`73.95%`) | `38,506` (`26.05%`) | `0` |
| Validation (`brfss_X_val.csv`, `brfss_y_val.csv`) | `31,675` | `13` | `23,419` (`73.94%`) | `8,256` (`26.06%`) | `0` |

- Target encoding: `CRC_SCREENING_UPTODATE` is strictly binary `{0, 1}`, where **Class `1` (positive class) = `Up-to-Date`** and **Class `0` (negative class) = `Not Up-to-Date`**.
- The exact 13-feature order and encoding contract are recorded in `model/BRFSS_DL/selected_model_config.json`.
- No preprocessing was re-fit on validation data; existing frozen splits were used as-is.
- No target leakage or dimension mismatches were detected.

---

## 4. Verified 13-Feature Schema (Exact Order)

The training script asserted the exact 13-feature column order documented in `notebooks/07F_deep_learning_feasibility_audit.md`:

1. `AGE_SCALED`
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
13. `EXERCISE`

---

## 5. Deep Learning Architecture and Parameter Count

Model name: `brfss_tabular_mlp`

| Layer | Type | Output Shape | Trainable Parameters |
| :--- | :--- | :--- | :---: |
| Input | `Input(shape=(13,))` | `(None, 13)` | `0` |
| `dense_1` | `Dense(64, activation="relu")` | `(None, 64)` | `896` |
| `dropout_1` | `Dropout(0.25)` | `(None, 64)` | `0` |
| `dense_2` | `Dense(32, activation="relu")` | `(None, 32)` | `2,080` |
| `dropout_2` | `Dropout(0.15)` | `(None, 32)` | `0` |
| `dense_3` | `Dense(16, activation="relu")` | `(None, 16)` | `528` |
| `output` | `Dense(1, activation="sigmoid")` | `(None, 1)` | `17` |
| **Total** | | | **`3,521`** |

- Total params: `3,521` (`13.75 KB`)
- Trainable params: `3,521`
- Non-trainable params: `0`

---

## 6. Training Configuration

- **Training script:** `notebooks/07F_brfss_deep_learning_training.py`
- **Random seed:** `42` (Python `random`, NumPy, and TensorFlow via `tf.keras.utils.set_random_seed(42)`)
- **Optimizer:** `Adam(learning_rate=0.001)`
- **Loss function:** `binary_crossentropy`
- **Batch size:** `256`
- **Max epochs:** `100`
- **Callbacks:**
  - `EarlyStopping(monitor="val_loss", patience=10, restore_best_weights=True)`
  - `ModelCheckpoint(..., monitor="val_loss", save_best_only=True)`
- **Decision threshold for binary metrics:** `0.50`
- **Training-only class weights (Experiment 2):** Computed solely from `y_train` (`sklearn.utils.class_weight.compute_class_weight("balanced", ...)`):
  - Class `0` (`Not Up-to-Date`): `1.919415156079572`
  - Class `1` (`Up-to-Date`): `0.6761288788056206`

---

## 7. Validation Results and Experiment Comparison

Both models were evaluated on `brfss_X_val.csv` / `brfss_y_val.csv` (`N = 31,675`) using the restored best-`val_loss` weights at threshold `0.50`. All confusion-matrix-derived metrics were independently recomputed from `[TN, FP; FN, TP]`, where **Class `1` (`Up-to-Date`) is the positive class** and **Class `0` (`Not Up-to-Date`) is the negative class**.

| Metric | Experiment 1: MLP (Unweighted BCE) | Experiment 2: MLP (Class-Weighted BCE) |
| :--- | :---: | :---: |
| **Best Epoch** | `7` | `28` |
| **Epochs Run** | `17` | `38` |
| **Accuracy** | `0.7588` (`75.88%`) | `0.6795` (`67.95%`) |
| **Class 1 Precision (`TP / (TP + FP)`)** | `0.7768` | `0.8294` |
| **Class 1 Recall / Sensitivity (`TP / (TP + FN)`)** | `0.9453` | `0.7132` |
| **Specificity / Class 0 Recall (`TN / (TN + FP)`)** | `0.2298` | `0.5839` |
| **Class 0 Precision / NPV (`TN / (TN + FN)`)** | `0.5967` (`59.67%`) | `0.4179` (`41.79%`) |
| **Class 1 F1-Score** | `0.8528` | `0.7669` |
| **ROC-AUC** | `0.6955` | `0.6956` |
| **PR-AUC (Average Precision)** | `0.8429` | `0.8429` |
| **Confusion Matrix `[TN, FP; FN, TP]`** | `[1897, 6359; 1282, 22137]` | `[4821, 3435; 6716, 16703]` |

**Metric & AUC Interpretation Notes:**
- **Specificity as Class 0 Recall:** In this binary setup, Specificity (`TN / (TN + FP)`) is equivalent to **Recall for Class 0 (`Not Up-to-Date`)**.
- **Class 0 Precision Trade-off:** While Class-Weighted BCE raises Class 0 Recall (Specificity) from `0.2298` to `0.5839`, its **Class 0 Precision** (`TN / (TN + FN)`) decreases from `0.5967` to `0.4179` because `6,716` Class 1 respondents are predicted as Class 0 (`FN = 6,716`). Reporting both Class 0 Recall and Class 0 Precision ensures the model's ability to identify not-up-to-date respondents is not overstated.
- **ROC-AUC and PR-AUC Calculation:** `ROC-AUC` was computed via `sklearn.metrics.roc_auc_score(y_true, y_prob)`. `PR-AUC` was computed via `sklearn.metrics.average_precision_score(y_true, y_prob)`, which represents **Average Precision (AP)** (a recall-increment-weighted mean of precision across thresholds) rather than trapezoidal or interpolated precision-recall curve area.
- **Prevalence Baseline:** On the validation set, Class 1 (`Up-to-Date`) prevalence is `23,419 / 31,675 = 0.7394` (`73.94%`). Against this `0.7394` random baseline, `PR-AUC (AP) = 0.8429` represents a modest `+0.1035` lift, and `ROC-AUC = 0.6956` reflects moderate discrimination rather than strong predictive separation.

---

## 8. Model Selection Rationale

**Selected Candidate:** **Experiment 2 — `mlp_class_weighted` (`MLP (Class-Weighted BCE)`)**, verified byte-for-byte identical to `model/BRFSS_DL/selected_mlp_model.keras` (copied from `mlp_class_weighted_best.keras`).

**Rationale & Explicit Trade-offs:**
1. **Class-Imbalance Bias in Unweighted BCE:** Because the BRFSS 2024 training split is imbalanced (`73.95%` Class 1 vs. `26.05%` Class 0), the unweighted MLP achieves `75.88%` accuracy primarily by over-predicting the majority class (`TP = 22,137`, `FP = 6,359`), yielding low Class 0 Recall / Specificity (`0.2298`, identifying only `1,897` of `8,256` not-up-to-date respondents).
2. **Improved Class 0 Detection vs. Reduced Class 1 Recall & Accuracy:** Selecting `mlp_class_weighted` improves Class 0 Recall (Specificity) from `0.2298` to `0.5839` (`+0.3542`, identifying `4,821` of `8,256` not-up-to-date respondents) and raises Class 1 Precision (`0.8294` vs. `0.7768`), while maintaining comparable ranking metrics (`ROC-AUC = 0.6956` vs. `0.6955`; `PR-AUC = 0.8429` vs. `0.8429`). However, this comes with explicit trade-offs: **lower Accuracy (`0.6795` vs. `0.7588`)**, **lower Class 1 Recall (`0.7132` vs. `0.9453`)**, and **lower Class 0 Precision (`0.4179` vs. `0.5967`)**.
3. **Research-Only Scope:** This selection reflects a population-pattern research trade-off under class imbalance. Neither model is clinically validated, and neither is suitable for individual screening decisions or clinical care.

---

## 9. Saved Artifacts (`model/BRFSS_DL/`)

Existing classical ML artifacts under `model/BRFSS/` were left untouched. All new deep learning artifacts were written to `model/BRFSS_DL/`:

- `model/BRFSS_DL/mlp_unweighted_best.keras` — Best checkpoint for Experiment 1 (Epoch 7)
- `model/BRFSS_DL/mlp_class_weighted_best.keras` — Best checkpoint for Experiment 2 (Epoch 28)
- `model/BRFSS_DL/selected_mlp_model.keras` — Copy of the selected candidate (`mlp_class_weighted_best.keras`)
- `model/BRFSS_DL/model_architecture_summary.txt` — Keras layer summary (`3,521` trainable params)
- `model/BRFSS_DL/validation_metrics.csv` — Exact validation metrics and confusion matrix counts
- `model/BRFSS_DL/training_history.json` — Epoch-by-epoch training/validation metrics for both runs
- `model/BRFSS_DL/selected_model_config.json` — Architecture, hyperparameters, seed, class weights, feature order, and environment versions
- `model/BRFSS_DL/plots/training_curves.png` — Loss, accuracy, and AUC training curves
- `model/BRFSS_DL/plots/roc_pr_curves.png` — Validation ROC and Precision-Recall curves
- `model/BRFSS_DL/plots/confusion_matrices.png` — Validation confusion matrices for both experiments

---

## 10. Limitations and Reproducibility

- **Survey-only features:** The 13 features capture coarse demographic and lifestyle survey indicators (`AGE_SCALED`, `SEX_*`, `BMI_*`, `SMK_*`, `DIABETES`, `EXERCISE`), which naturally limits ceiling discrimination (`ROC-AUC ~ 0.6956`) across both classical ML and MLP models.
- **CPU execution:** Native Windows TensorFlow `2.21.0` ran on CPU with oneDNN enabled; minor floating-point order differences across hardware/platforms are possible, though seed `42` was fixed across Python, NumPy, and TensorFlow.
- **Next step boundary:** Held-out test evaluation (`brfss_X_test.csv` / `brfss_y_test.csv`) was intentionally **not** performed in Step 2 and remains reserved for Phase 7F Step 3.

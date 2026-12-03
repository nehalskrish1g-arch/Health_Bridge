"""
Phase 7E — Final Held-Out Test Evaluation Script
================================================
Project: Multilingual Deep Learning-Based Multi-Cancer Health Awareness and Colorectal Guidance System
Phase: 7E — Final Held-Out Test Evaluation

This script performs the strict, untouched evaluation of the four provisionally selected models:
  1. NHIS Primary:   Balanced Logistic Regression (model/NHIS/logistic_regression_balanced.joblib)
  2. NHIS Secondary: Balanced Random Forest      (model/NHIS/random_forest_balanced.joblib)
  3. BRFSS Primary:  Balanced Logistic Regression (model/BRFSS/logistic_regression_balanced.joblib)
  4. BRFSS Secondary: Balanced Random Forest     (model/BRFSS/random_forest_balanced.joblib)

Evaluation Constraints:
  - Strictly zero retraining or parameter updating.
  - Fixed decision threshold of tau = 0.50.
  - Zero row-level predictions written to disk.
  - Quarantined metadata strictly excluded from feature inputs.
"""

import os
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
    confusion_matrix,
)

# -----------------------------------------------------------------------------
# Configuration and Constants
# -----------------------------------------------------------------------------
NHIS_TEST_PATH = os.path.join("datasets", "NHIS", "processed", "nhis_test.csv")
BRFSS_X_TEST_PATH = os.path.join("datasets", "BRFSS", "processed", "brfss_X_test.csv")
BRFSS_Y_TEST_PATH = os.path.join("datasets", "BRFSS", "processed", "brfss_y_test.csv")

NHIS_MODELS = {
    "Logistic Regression (Balanced)": os.path.join("model", "NHIS", "logistic_regression_balanced.joblib"),
    "Random Forest (Balanced)": os.path.join("model", "NHIS", "random_forest_balanced.joblib"),
}

BRFSS_MODELS = {
    "Logistic Regression (Balanced)": os.path.join("model", "BRFSS", "logistic_regression_balanced.joblib"),
    "Random Forest (Balanced)": os.path.join("model", "BRFSS", "random_forest_balanced.joblib"),
}

NHIS_TARGET = "CANCER_HISTORY"
NHIS_METADATA = ["HHX", "WTFA_A", "PSTRAT", "PPSU"]
NHIS_FEATURES = [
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

BRFSS_TARGET = "CRC_SCREENING_UPTODATE"
BRFSS_FEATURES = [
    "AGE_SCALED",
    "SEX_MALE",
    "SEX_FEMALE",
    "BMI_UNDERWEIGHT",
    "BMI_NORMAL",
    "BMI_OVERWEIGHT",
    "BMI_OBESE",
    "SMK_EVERYDAY",
    "SMK_SOMEDAY",
    "SMK_FORMER",
    "SMK_NEVER",
    "DIABETES",
    "EXERCISE",
]

# Validation reference baselines from approved readiness audits & validation reports
VALIDATION_BASELINES = {
    "NHIS": {
        "Logistic Regression (Balanced)": {
            "Accuracy": 0.670505,
            "Precision_Class_1": 0.257373,
            "Recall_Class_1": 0.750000,
            "Specificity_Class_0": 0.657940,
            "Precision_Class_0": 0.943292,
            "F1_Score": 0.383234,
            "ROC_AUC": 0.773491,
            "Average_Precision": 0.309177,
        },
        "Random Forest (Balanced)": {
            "Accuracy": 0.651098,
            "Precision_Class_1": 0.247208,
            "Recall_Class_1": 0.760938,
            "Specificity_Class_0": 0.633737,
            "Precision_Class_0": 0.943684,
            "F1_Score": 0.373180,
            "ROC_AUC": 0.765282,
            "Average_Precision": 0.315314,
        },
    },
    "BRFSS": {
        "Logistic Regression (Balanced)": {
            "Accuracy": 0.645904,
            "Precision_Class_1": 0.834201,
            "Recall_Class_1": 0.650327,
            "Specificity_Class_0": 0.633358,
            "Precision_Class_0": 0.389736,
            "F1_Score": 0.730876,
            "ROC_AUC": 0.690757,
            "Average_Precision": 0.839140,
        },
        "Random Forest (Balanced)": {
            "Accuracy": 0.687766,
            "Precision_Class_1": 0.824951,
            "Recall_Class_1": 0.733293,
            "Specificity_Class_0": 0.558624,
            "Precision_Class_0": 0.424823,
            "F1_Score": 0.776426,
            "ROC_AUC": 0.693228,
            "Average_Precision": 0.842128,
        },
    },
}

# -----------------------------------------------------------------------------
# Metric Computation Helper
# -----------------------------------------------------------------------------
def compute_metrics(y_true, y_prob, threshold=0.50):
    y_pred = (y_prob >= threshold).astype(int)
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()

    accuracy = accuracy_score(y_true, y_pred)
    prec_1 = precision_score(y_true, y_pred, pos_label=1, zero_division=0)
    rec_1 = recall_score(y_true, y_pred, pos_label=1, zero_division=0)
    spec_0 = recall_score(y_true, y_pred, pos_label=0, zero_division=0)
    prec_0 = precision_score(y_true, y_pred, pos_label=0, zero_division=0)
    f1 = f1_score(y_true, y_pred, pos_label=1, zero_division=0)
    roc_auc = roc_auc_score(y_true, y_prob)
    ap = average_precision_score(y_true, y_prob)

    return {
        "Accuracy": float(accuracy),
        "Precision_Class_1": float(prec_1),
        "Recall_Class_1": float(rec_1),
        "Specificity_Class_0": float(spec_0),
        "Precision_Class_0": float(prec_0),
        "F1_Score": float(f1),
        "ROC_AUC": float(roc_auc),
        "Average_Precision": float(ap),
        "TN": int(tn),
        "FP": int(fp),
        "FN": int(fn),
        "TP": int(tp),
        "Total": int(len(y_true)),
    }

# -----------------------------------------------------------------------------
# Evaluation Runner
# -----------------------------------------------------------------------------
def run_evaluation():
    print("================================================================================")
    print("PHASE 7E: FINAL HELDOUT TEST EVALUATION")
    print("================================================================================")

    # 1. NHIS Cohort Loading and Validation
    print("\n[1/4] Loading NHIS Test Cohort...")
    if not os.path.exists(NHIS_TEST_PATH):
        raise FileNotFoundError(f"Missing NHIS test file: {NHIS_TEST_PATH}")

    nhis_test_df = pd.read_csv(NHIS_TEST_PATH)
    print(f"Loaded NHIS test shape: {nhis_test_df.shape}")
    assert nhis_test_df.shape[0] == 4689, f"Expected 4689 rows, got {nhis_test_df.shape[0]}"

    # Check features and metadata
    for col in NHIS_METADATA:
        assert col in nhis_test_df.columns, f"Missing metadata column: {col}"
    for col in NHIS_FEATURES:
        assert col in nhis_test_df.columns, f"Missing feature column: {col}"
    assert NHIS_TARGET in nhis_test_df.columns, f"Missing target column: {NHIS_TARGET}"

    y_nhis_test = nhis_test_df[NHIS_TARGET].values
    X_nhis_test = nhis_test_df[NHIS_FEATURES].copy()

    nhis_class_counts = pd.Series(y_nhis_test).value_counts().to_dict()
    nhis_pos_prev = float(np.mean(y_nhis_test))
    print(f"NHIS Test Class Distribution: Class 0: {nhis_class_counts.get(0, 0)}, Class 1: {nhis_class_counts.get(1, 0)}")
    print(f"NHIS Test Class 1 Prevalence: {nhis_pos_prev:.4f} ({nhis_pos_prev*100:.2f}%)")

    # 2. BRFSS Cohort Loading and Validation
    print("\n[2/4] Loading BRFSS Test Cohort...")
    if not os.path.exists(BRFSS_X_TEST_PATH) or not os.path.exists(BRFSS_Y_TEST_PATH):
        raise FileNotFoundError("Missing BRFSS test files.")

    X_brfss_test = pd.read_csv(BRFSS_X_TEST_PATH)
    y_brfss_test = pd.read_csv(BRFSS_Y_TEST_PATH)[BRFSS_TARGET].values
    print(f"Loaded BRFSS X_test shape: {X_brfss_test.shape}, y_test shape: {y_brfss_test.shape}")
    assert X_brfss_test.shape[0] == 31676, f"Expected 31676 rows, got {X_brfss_test.shape[0]}"
    assert len(y_brfss_test) == 31676, f"Expected 31676 targets, got {len(y_brfss_test)}"
    assert list(X_brfss_test.columns) == BRFSS_FEATURES, "BRFSS feature columns do not match expected schema."

    brfss_class_counts = pd.Series(y_brfss_test).value_counts().to_dict()
    brfss_pos_prev = float(np.mean(y_brfss_test))
    print(f"BRFSS Test Class Distribution: Class 0: {brfss_class_counts.get(0, 0)}, Class 1: {brfss_class_counts.get(1, 0)}")
    print(f"BRFSS Test Class 1 Prevalence: {brfss_pos_prev:.4f} ({brfss_pos_prev*100:.2f}%)")

    # 3. Evaluate NHIS Models
    print("\n[3/4] Evaluating NHIS Models on Test Set...")
    nhis_results = []
    for model_name, model_path in NHIS_MODELS.items():
        print(f"  Evaluating: {model_name} from {model_path}...")
        model = joblib.load(model_path)
        y_prob = model.predict_proba(X_nhis_test)[:, 1]
        m = compute_metrics(y_nhis_test, y_prob, threshold=0.50)
        m["Model"] = model_name
        m["Dataset"] = "NHIS"
        m["Target"] = NHIS_TARGET
        m["Role"] = "Primary" if "Logistic" in model_name else "Secondary"

        # Add baseline comparisons
        val_ref = VALIDATION_BASELINES["NHIS"][model_name]
        for metric_k, val_v in val_ref.items():
            m[f"Val_{metric_k}"] = val_v
            m[f"Delta_{metric_k}"] = m[metric_k] - val_v

        nhis_results.append(m)

    nhis_df = pd.DataFrame(nhis_results)

    # 4. Evaluate BRFSS Models
    print("\n[4/4] Evaluating BRFSS Models on Test Set...")
    brfss_results = []
    for model_name, model_path in BRFSS_MODELS.items():
        print(f"  Evaluating: {model_name} from {model_path}...")
        model = joblib.load(model_path)
        y_prob = model.predict_proba(X_brfss_test)[:, 1]
        m = compute_metrics(y_brfss_test, y_prob, threshold=0.50)
        m["Model"] = model_name
        m["Dataset"] = "BRFSS"
        m["Target"] = BRFSS_TARGET
        m["Role"] = "Primary" if "Logistic" in model_name else "Secondary"

        # Add baseline comparisons
        val_ref = VALIDATION_BASELINES["BRFSS"][model_name]
        for metric_k, val_v in val_ref.items():
            m[f"Val_{metric_k}"] = val_v
            m[f"Delta_{metric_k}"] = m[metric_k] - val_v

        brfss_results.append(m)

    brfss_df = pd.DataFrame(brfss_results)

    # 5. Output Summary CSVs
    print("\n--- Saving Metric Artifacts ---")
    os.makedirs(os.path.join("model", "NHIS"), exist_ok=True)
    os.makedirs(os.path.join("model", "BRFSS"), exist_ok=True)
    os.makedirs("model", exist_ok=True)

    nhis_csv_path = os.path.join("model", "NHIS", "nhis_final_test_metrics.csv")
    brfss_csv_path = os.path.join("model", "BRFSS", "brfss_final_test_metrics.csv")
    summary_csv_path = os.path.join("model", "final_test_metrics_summary.csv")

    nhis_df.to_csv(nhis_csv_path, index=False)
    brfss_df.to_csv(brfss_csv_path, index=False)

    combined_df = pd.concat([nhis_df, brfss_df], ignore_index=True)
    combined_df.to_csv(summary_csv_path, index=False)

    print(f"Saved: {nhis_csv_path}")
    print(f"Saved: {brfss_csv_path}")
    print(f"Saved: {summary_csv_path}")

    # 6. Print Formatted Terminal Results
    print("\n" + "="*80)
    print("FINAL TEST METRICS SUMMARY")
    print("="*80)
    for res in nhis_results + brfss_results:
        print(f"\nDataset: {res['Dataset']} | Model: {res['Model']} ({res['Role']}) | Target: {res['Target']}")
        print(f"  Test Cohort N = {res['Total']} | CM: TN={res['TN']}, FP={res['FP']}, FN={res['FN']}, TP={res['TP']}")
        print(f"  Accuracy:            {res['Accuracy']:.6f}  (Val: {res['Val_Accuracy']:.6f}, Delta: {res['Delta_Accuracy']:+.6f})")
        print(f"  Recall (Class 1):    {res['Recall_Class_1']:.6f}  (Val: {res['Val_Recall_Class_1']:.6f}, Delta: {res['Delta_Recall_Class_1']:+.6f})")
        print(f"  Specificity (Class 0): {res['Specificity_Class_0']:.6f}  (Val: {res['Val_Specificity_Class_0']:.6f}, Delta: {res['Delta_Specificity_Class_0']:+.6f})")
        print(f"  Precision (Class 1): {res['Precision_Class_1']:.6f}  (Val: {res['Val_Precision_Class_1']:.6f}, Delta: {res['Delta_Precision_Class_1']:+.6f})")
        print(f"  Precision (Class 0): {res['Precision_Class_0']:.6f}  (Val: {res['Val_Precision_Class_0']:.6f}, Delta: {res['Delta_Precision_Class_0']:+.6f})")
        print(f"  F1 Score:            {res['F1_Score']:.6f}  (Val: {res['Val_F1_Score']:.6f}, Delta: {res['Delta_F1_Score']:+.6f})")
        print(f"  ROC-AUC:             {res['ROC_AUC']:.6f}  (Val: {res['Val_ROC_AUC']:.6f}, Delta: {res['Delta_ROC_AUC']:+.6f})")
        print(f"  Average Precision:   {res['Average_Precision']:.6f}  (Val: {res['Val_Average_Precision']:.6f}, Delta: {res['Delta_Average_Precision']:+.6f})")

    print("\n" + "="*80)
    print("EVALUATION COMPLETED SUCCESSFULLY WITHOUT ERRORS")
    print("================================================================================")

if __name__ == "__main__":
    run_evaluation()

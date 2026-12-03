"""
07_brfss_model_training.py
=============================================================================
Project: Multilingual Deep Learning-Based Multi-Cancer Health Awareness
         and Colorectal Guidance System
Phase: Phase 7B — BRFSS Model Training and Validation (Step 2)

Objectives:
  1. Load preprocessed BRFSS training and validation feature matrices and target vectors.
  2. Verify input features (strictly 13 approved features) and ordering.
  3. Guarantee that the test set (brfss_test.csv, brfss_X_test.csv, brfss_y_test.csv)
     is strictly untouched, unread, and quarantined for Phase 7E.
  4. Train baseline classifiers on the training partition (N = 147,818):
     - Majority-Class Baseline (reference baseline)
     - Model A: Logistic Regression (Standard and Balanced class weighting)
     - Model B: Random Forest Classifier (Standard and Balanced class weighting)
     - Model C: Multi-Layer Perceptron (Interim Scikit-Learn MLPClassifier baseline;
                TensorFlow confirmed uninstalled; early stopping uses internal 10%
                training holdout, separate from external validation set)
  5. Evaluate all models exclusively on the external validation partition (N = 31,675)
     across 8 metrics: Accuracy, Precision, Recall/Sensitivity, Specificity,
     F1-Score, ROC-AUC, Average Precision (AP), and Confusion Matrix.
  6. Generate evaluation plots:
     - ROC curves
     - Precision-Recall curves (with positive prevalence baseline)
     - Confusion matrices
     - Random Forest Gini feature importances
  7. Serialize trained models, metrics table, and configurations under model/BRFSS/.
  8. Reload and verify all saved model artifacts against recomputed validation metrics.

Clinical & Scientific Boundaries:
  - Target: CRC_SCREENING_UPTODATE represents preventive screening adherence.
  - NOT cancer diagnosis, cancer presence/absence, or future cancer risk.
  - Cross-sectional, unweighted survey analysis. Retained design variables do
    not confer survey-weighted population representation to these ML models.
=============================================================================
"""

import sys
import os
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
    confusion_matrix,
    roc_curve,
    precision_recall_curve
)
import joblib

# -----------------------------------------------------------------------------
# Configuration Constants
# -----------------------------------------------------------------------------
RANDOM_SEED = 42

BRFSS_MODEL_FEATURES = [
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

TARGET_COL = "CRC_SCREENING_UPTODATE"

EXPECTED_TRAIN_ROWS = 147818
EXPECTED_VAL_ROWS = 31675


def resolve_project_root() -> Path:
    """Resolve project root directory robustly."""
    return Path(__file__).resolve().parent.parent


def main():
    print("=" * 80)
    print(" PHASE 7B: BRFSS MODEL TRAINING AND VALIDATION (STEP 2)")
    print("=" * 80)
    print(f"Python Executable : {sys.executable}")
    print(f"Random Seed       : {RANDOM_SEED}")

    project_root = resolve_project_root()
    processed_dir = project_root / "datasets" / "BRFSS" / "processed"
    model_dir = project_root / "model" / "BRFSS"
    plots_dir = model_dir / "plots"

    model_dir.mkdir(parents=True, exist_ok=True)
    plots_dir.mkdir(parents=True, exist_ok=True)

    X_train_path = processed_dir / "brfss_X_train.csv"
    y_train_path = processed_dir / "brfss_y_train.csv"
    X_val_path = processed_dir / "brfss_X_val.csv"
    y_val_path = processed_dir / "brfss_y_val.csv"

    # Strictly verify that test files exist without loading them
    test_path = processed_dir / "brfss_test.csv"
    X_test_path = processed_dir / "brfss_X_test.csv"
    y_test_path = processed_dir / "brfss_y_test.csv"

    print("\n[STEP 1] Verifying Data File Paths (Test Strictly Quarantined)...")
    print(f"  X_train File : {X_train_path}")
    print(f"  y_train File : {y_train_path}")
    print(f"  X_val File   : {X_val_path}")
    print(f"  y_val File   : {y_val_path}")
    print(f"  Test Files   : Strictly quarantined (Exists: {test_path.exists()} / {X_test_path.exists()} / {y_test_path.exists()}) - NOT READ.")

    assert X_train_path.exists() and y_train_path.exists(), "Training files missing!"
    assert X_val_path.exists() and y_val_path.exists(), "Validation files missing!"

    # -------------------------------------------------------------------------
    # Loading Training and Validation Data
    # -------------------------------------------------------------------------
    print("\n[STEP 2] Loading Training and Validation Data...")
    X_train = pd.read_csv(X_train_path)
    y_train = pd.read_csv(y_train_path)[TARGET_COL]

    X_val = pd.read_csv(X_val_path)
    y_val = pd.read_csv(y_val_path)[TARGET_COL]

    # Pre-training assertions
    assert len(X_train) == EXPECTED_TRAIN_ROWS, f"Expected {EXPECTED_TRAIN_ROWS} train rows, got {len(X_train)}"
    assert len(y_train) == EXPECTED_TRAIN_ROWS, f"Expected {EXPECTED_TRAIN_ROWS} train labels, got {len(y_train)}"
    assert len(X_val) == EXPECTED_VAL_ROWS, f"Expected {EXPECTED_VAL_ROWS} val rows, got {len(X_val)}"
    assert len(y_val) == EXPECTED_VAL_ROWS, f"Expected {EXPECTED_VAL_ROWS} val labels, got {len(y_val)}"
    print(f"  ✓ Row counts confirmed: Train = {len(X_train):,}, Val = {len(X_val):,}")

    assert list(X_train.columns) == BRFSS_MODEL_FEATURES, "X_train feature schema mismatch!"
    assert list(X_val.columns) == BRFSS_MODEL_FEATURES, "X_val feature schema mismatch!"
    print(f"  ✓ Exactly 13 approved features confirmed in exact order.")

    assert X_train.isna().sum().sum() == 0, "Missing values in X_train!"
    assert y_train.isna().sum() == 0, "Missing values in y_train!"
    assert X_val.isna().sum().sum() == 0, "Missing values in X_val!"
    assert y_val.isna().sum() == 0, "Missing values in y_val!"
    print("  ✓ Zero missing values confirmed across all input matrices and target vectors.")

    train_pos = int((y_train == 1).sum())
    train_neg = int((y_train == 0).sum())
    val_pos = int((y_val == 1).sum())
    val_neg = int((y_val == 0).sum())
    print(f"  Train Target: 1 (Up-to-Date) = {train_pos:,} ({train_pos/len(y_train)*100:.2f}%), 0 = {train_neg:,}")
    print(f"  Val Target  : 1 (Up-to-Date) = {val_pos:,} ({val_pos/len(y_val)*100:.2f}%), 0 = {val_neg:,}")

    # Determine majority class from training labels
    majority_class = 1 if train_pos >= train_neg else 0
    print(f"  Majority class in training labels: {majority_class} (Prevalence = {train_pos/len(y_train)*100:.2f}%)")

    # -------------------------------------------------------------------------
    # Model Registry Initialization
    # -------------------------------------------------------------------------
    print("\n[STEP 3] Initializing Model Architectures & Configurations...")

    model_registry = {}

    # Model A: Logistic Regression (Standard & Balanced)
    lr_std = LogisticRegression(
        max_iter=1000,
        solver="lbfgs",
        random_state=RANDOM_SEED
    )
    model_registry["Logistic Regression (Standard)"] = {
        "model": lr_std,
        "type": "Logistic Regression",
        "class_weight": "None",
        "file_name": "logistic_regression_standard.joblib",
        "config": {
            "model_type": "LogisticRegression",
            "solver": "lbfgs",
            "max_iter": 1000,
            "class_weight": None,
            "random_state": RANDOM_SEED
        }
    }

    lr_bal = LogisticRegression(
        max_iter=1000,
        solver="lbfgs",
        class_weight="balanced",
        random_state=RANDOM_SEED
    )
    model_registry["Logistic Regression (Balanced)"] = {
        "model": lr_bal,
        "type": "Logistic Regression",
        "class_weight": "balanced",
        "file_name": "logistic_regression_balanced.joblib",
        "config": {
            "model_type": "LogisticRegression",
            "solver": "lbfgs",
            "max_iter": 1000,
            "class_weight": "balanced",
            "random_state": RANDOM_SEED
        }
    }

    # Model B: Random Forest (Standard & Balanced)
    rf_std = RandomForestClassifier(
        n_estimators=100,
        max_depth=10,
        min_samples_leaf=5,
        class_weight=None,
        random_state=RANDOM_SEED,
        n_jobs=-1
    )
    model_registry["Random Forest (Standard)"] = {
        "model": rf_std,
        "type": "Random Forest",
        "class_weight": "None",
        "file_name": "random_forest_standard.joblib",
        "config": {
            "model_type": "RandomForestClassifier",
            "n_estimators": 100,
            "max_depth": 10,
            "min_samples_leaf": 5,
            "class_weight": None,
            "random_state": RANDOM_SEED
        }
    }

    rf_bal = RandomForestClassifier(
        n_estimators=100,
        max_depth=10,
        min_samples_leaf=5,
        class_weight="balanced",
        random_state=RANDOM_SEED,
        n_jobs=-1
    )
    model_registry["Random Forest (Balanced)"] = {
        "model": rf_bal,
        "type": "Random Forest",
        "class_weight": "balanced",
        "file_name": "random_forest_balanced.joblib",
        "config": {
            "model_type": "RandomForestClassifier",
            "n_estimators": 100,
            "max_depth": 10,
            "min_samples_leaf": 5,
            "class_weight": "balanced",
            "random_state": RANDOM_SEED
        }
    }

    # Model C: Multi-Layer Perceptron (Interim Scikit-Learn Baseline)
    mlp_interim = MLPClassifier(
        hidden_layer_sizes=(64, 32),
        activation="relu",
        solver="adam",
        alpha=0.001,
        batch_size=64,
        learning_rate_init=0.001,
        max_iter=200,
        early_stopping=True,
        validation_fraction=0.1,
        n_iter_no_change=10,
        random_state=RANDOM_SEED
    )
    model_registry["MLP Classifier (Interim Baseline)"] = {
        "model": mlp_interim,
        "type": "Multi-Layer Perceptron (Sklearn Interim)",
        "class_weight": "None",
        "file_name": "mlp_classifier_interim.joblib",
        "config": {
            "model_type": "MLPClassifier",
            "implementation": "scikit-learn (interim baseline)",
            "hidden_layer_sizes": [64, 32],
            "activation": "relu",
            "solver": "adam",
            "alpha": 0.001,
            "batch_size": 64,
            "learning_rate_init": 0.001,
            "max_iter": 200,
            "early_stopping": True,
            "validation_fraction": 0.1,
            "n_iter_no_change": 10,
            "random_state": RANDOM_SEED
        }
    }

    # -------------------------------------------------------------------------
    # Training & Evaluation Loop
    # -------------------------------------------------------------------------
    print("\n[STEP 4] Training Models and Evaluating on External Validation Set...")

    results = []
    roc_curves_data = {}
    pr_curves_data = {}
    confusion_matrices = {}

    # 1. Majority-Class Baseline (Constant prediction = majority_class = 1)
    y_pred_maj = np.full(len(y_val), majority_class, dtype=int)
    y_prob_maj = np.full(len(y_val), float(train_pos / len(y_train)), dtype=float)

    tn_m, fp_m, fn_m, tp_m = confusion_matrix(y_val, y_pred_maj).ravel()
    maj_acc = accuracy_score(y_val, y_pred_maj)
    maj_prec = precision_score(y_val, y_pred_maj, zero_division=0)
    maj_rec = recall_score(y_val, y_pred_maj, zero_division=0)
    maj_spec = tn_m / (tn_m + fp_m) if (tn_m + fp_m) > 0 else 0.0
    maj_f1 = f1_score(y_val, y_pred_maj, zero_division=0)
    maj_roc_auc = 0.500000
    maj_ap = float(y_val.mean())  # Baseline AP is empirical positive prevalence

    results.append({
        "Model": "Majority Class Baseline",
        "Class_Weighting": f"N/A (Always {majority_class})",
        "Accuracy": maj_acc,
        "Precision": maj_prec,
        "Recall": maj_rec,
        "Specificity": maj_spec,
        "F1_Score": maj_f1,
        "ROC_AUC": maj_roc_auc,
        "Average_Precision": maj_ap,
        "TN": tn_m,
        "FP": fp_m,
        "FN": fn_m,
        "TP": tp_m
    })
    confusion_matrices["Majority Class Baseline"] = np.array([[tn_m, fp_m], [fn_m, tp_m]])
    roc_curves_data["Majority Class Baseline"] = ([0.0, 1.0], [0.0, 1.0], maj_roc_auc)
    pr_curves_data["Majority Class Baseline"] = ([0.0, 1.0], [maj_ap, maj_ap], maj_ap)

    print(f"  Evaluated Majority Class Baseline -> Acc: {maj_acc:.4f}, Prec: {maj_prec:.4f}, Rec: {maj_rec:.4f}, Spec: {maj_spec:.4f}, F1: {maj_f1:.4f}, ROC-AUC: {maj_roc_auc:.4f}, AP: {maj_ap:.4f}")

    # Train each registered model
    for name, item in model_registry.items():
        print(f"  Training {name} on {len(X_train):,} training records...")
        clf = item["model"]
        clf.fit(X_train, y_train)

        # Predict on external validation set at default threshold 0.5
        y_pred = clf.predict(X_val)
        y_prob = clf.predict_proba(X_val)[:, 1]

        # Compute metrics
        tn, fp, fn, tp = confusion_matrix(y_val, y_pred).ravel()
        acc = accuracy_score(y_val, y_pred)
        prec = precision_score(y_val, y_pred, zero_division=0)
        rec = recall_score(y_val, y_pred, zero_division=0)
        spec = tn / (tn + fp) if (tn + fp) > 0 else 0.0
        f1 = f1_score(y_val, y_pred, zero_division=0)
        roc_auc = roc_auc_score(y_val, y_prob)
        ap = average_precision_score(y_val, y_prob)

        results.append({
            "Model": name,
            "Class_Weighting": item["class_weight"],
            "Accuracy": acc,
            "Precision": prec,
            "Recall": rec,
            "Specificity": spec,
            "F1_Score": f1,
            "ROC_AUC": roc_auc,
            "Average_Precision": ap,
            "TN": tn,
            "FP": fp,
            "FN": fn,
            "TP": tp
        })

        confusion_matrices[name] = np.array([[tn, fp], [fn, tp]])

        fpr, tpr, _ = roc_curve(y_val, y_prob)
        roc_curves_data[name] = (fpr, tpr, roc_auc)

        precision_vals, recall_vals, _ = precision_recall_curve(y_val, y_prob)
        pr_curves_data[name] = (recall_vals, precision_vals, ap)

        print(f"    Validation -> Acc: {acc:.4f}, Prec: {prec:.4f}, Rec: {rec:.4f}, Spec: {spec:.4f}, F1: {f1:.4f}, ROC-AUC: {roc_auc:.4f}, AP: {ap:.4f}")

    df_results = pd.DataFrame(results)

    # -------------------------------------------------------------------------
    # Save Model Artifacts & Outputs
    # -------------------------------------------------------------------------
    print("\n[STEP 5] Saving Model Artifacts & Metrics Table...")
    comparison_csv_path = model_dir / "brfss_model_comparison.csv"
    df_results.to_csv(comparison_csv_path, index=False)
    print(f"  Saved Comparison CSV: {comparison_csv_path}")

    configs_json_path = model_dir / "model_configs.json"
    configs_payload = {name: item["config"] for name, item in model_registry.items()}
    with open(configs_json_path, "w") as f:
        json.dump(configs_payload, f, indent=2)
    print(f"  Saved Configurations JSON: {configs_json_path}")

    # Serialize trained models
    for name, item in model_registry.items():
        artifact_path = model_dir / item["file_name"]
        joblib.dump(item["model"], artifact_path)
        print(f"  Saved Model Artifact: {artifact_path} ({os.path.getsize(artifact_path):,} bytes)")

    # -------------------------------------------------------------------------
    # Generate Visualizations
    # -------------------------------------------------------------------------
    print("\n[STEP 6] Generating Validation Performance Visualizations...")

    # Plot 1: ROC Curves
    plt.figure(figsize=(8, 6), dpi=300)
    for name, (fpr, tpr, auc_val) in roc_curves_data.items():
        if name == "Majority Class Baseline":
            plt.plot(fpr, tpr, linestyle="--", color="gray", label=f"{name} (AUC = {auc_val:.4f})")
        else:
            plt.plot(fpr, tpr, lw=2, label=f"{name} (AUC = {auc_val:.4f})")
    plt.plot([0, 1], [0, 1], linestyle=":", color="black", alpha=0.5)
    plt.xlim([0.0, 1.0])
    plt.ylim([0.0, 1.05])
    plt.xlabel("False Positive Rate (1 - Specificity)", fontsize=11)
    plt.ylabel("True Positive Rate (Recall / Sensitivity)", fontsize=11)
    plt.title("ROC Curves on BRFSS 2024 Validation Set (N = 31,675)", fontsize=12, fontweight="bold")
    plt.legend(loc="lower right", fontsize=9)
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.tight_layout()
    roc_plot_path = plots_dir / "roc_curves.png"
    plt.savefig(roc_plot_path)
    plt.close()
    print(f"  Saved ROC Plot: {roc_plot_path}")

    # Plot 2: Precision-Recall Curves
    plt.figure(figsize=(8, 6), dpi=300)
    val_prevalence = float(y_val.mean())
    for name, (rec_vals, prec_vals, ap_val) in pr_curves_data.items():
        if name == "Majority Class Baseline":
            plt.plot(rec_vals, prec_vals, linestyle="--", color="gray", label=f"{name} (Prevalence = {val_prevalence:.4f})")
        else:
            plt.plot(rec_vals, prec_vals, lw=2, label=f"{name} (AP = {ap_val:.4f})")
    plt.axhline(y=val_prevalence, color="black", linestyle=":", alpha=0.6, label=f"Baseline Prevalence ({val_prevalence:.4f})")
    plt.xlim([0.0, 1.0])
    plt.ylim([0.0, 1.05])
    plt.xlabel("Recall (Sensitivity)", fontsize=11)
    plt.ylabel("Precision (Positive Predictive Value)", fontsize=11)
    plt.title("Precision-Recall Curves on BRFSS 2024 Validation Set (N = 31,675)", fontsize=12, fontweight="bold")
    plt.legend(loc="lower left", fontsize=9)
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.tight_layout()
    pr_plot_path = plots_dir / "precision_recall_curves.png"
    plt.savefig(pr_plot_path)
    plt.close()
    print(f"  Saved PR Plot: {pr_plot_path}")

    # Plot 3: Confusion Matrices (2x3 grid)
    fig, axes = plt.subplots(2, 3, figsize=(15, 10), dpi=300)
    axes = axes.flatten()
    model_names_order = list(confusion_matrices.keys())

    for idx, name in enumerate(model_names_order):
        ax = axes[idx]
        cm = confusion_matrices[name]
        im = ax.imshow(cm, interpolation="nearest", cmap=plt.cm.Blues)
        ax.set_title(name, fontsize=11, fontweight="bold")
        tick_marks = np.arange(2)
        ax.set_xticks(tick_marks)
        ax.set_yticks(tick_marks)
        ax.set_xticklabels(["Not Up-to-Date (0)", "Up-to-Date (1)"])
        ax.set_yticklabels(["Not Up-to-Date (0)", "Up-to-Date (1)"])

        # Annotate text
        thresh = cm.max() / 2.0
        for i in range(2):
            for j in range(2):
                val_count = cm[i, j]
                ax.text(j, i, f"{val_count:,}",
                        horizontalalignment="center",
                        color="white" if val_count > thresh else "black",
                        fontsize=12, fontweight="bold")
        ax.set_ylabel("True Ground Truth", fontsize=9)
        ax.set_xlabel("Predicted Label (Threshold 0.5)", fontsize=9)
    plt.tight_layout()
    cm_plot_path = plots_dir / "confusion_matrices.png"
    plt.savefig(cm_plot_path)
    plt.close()
    print(f"  Saved Confusion Matrices Plot: {cm_plot_path}")

    # Plot 4: Random Forest Feature Importance (Standard and Balanced)
    rf_std_clf = model_registry["Random Forest (Standard)"]["model"]
    rf_bal_clf = model_registry["Random Forest (Balanced)"]["model"]

    importances_std = rf_std_clf.feature_importances_
    importances_bal = rf_bal_clf.feature_importances_

    indices = np.argsort(importances_std)

    plt.figure(figsize=(10, 7), dpi=300)
    y_pos = np.arange(len(BRFSS_MODEL_FEATURES))
    bar_width = 0.35

    plt.barh(y_pos - bar_width/2, importances_std[indices], height=bar_width, label="RF (Standard)", color="#1f77b4")
    plt.barh(y_pos + bar_width/2, importances_bal[indices], height=bar_width, label="RF (Balanced)", color="#ff7f0e")

    plt.yticks(y_pos, [BRFSS_MODEL_FEATURES[i] for i in indices], fontsize=10)
    plt.xlabel("Gini Feature Importance (Mean Decrease in Impurity)", fontsize=11)
    plt.title("Random Forest Gini Feature Importances on BRFSS 2024", fontsize=12, fontweight="bold")
    plt.legend(loc="lower right", fontsize=10)
    plt.grid(axis="x", linestyle="--", alpha=0.5)
    plt.tight_layout()
    fi_plot_path = plots_dir / "rf_feature_importance.png"
    plt.savefig(fi_plot_path)
    plt.close()
    print(f"  Saved Feature Importance Plot: {fi_plot_path}")

    # -------------------------------------------------------------------------
    # Verification & Reloading Check
    # -------------------------------------------------------------------------
    print("\n[STEP 7] Verifying Saved Model Artifacts & Metric Concordance...")
    for name, item in model_registry.items():
        artifact_path = model_dir / item["file_name"]
        loaded_clf = joblib.load(artifact_path)

        # Test reload prediction on full validation set
        reloaded_pred = loaded_clf.predict(X_val)
        reloaded_prob = loaded_clf.predict_proba(X_val)[:, 1]

        # Recompute validation metrics
        re_tn, re_fp, re_fn, re_tp = confusion_matrix(y_val, reloaded_pred).ravel()
        re_acc = accuracy_score(y_val, reloaded_pred)
        re_prec = precision_score(y_val, reloaded_pred, zero_division=0)
        re_rec = recall_score(y_val, reloaded_pred, zero_division=0)
        re_spec = re_tn / (re_tn + re_fp) if (re_tn + re_fp) > 0 else 0.0
        re_f1 = f1_score(y_val, reloaded_pred, zero_division=0)
        re_roc_auc = roc_auc_score(y_val, reloaded_prob)
        re_ap = average_precision_score(y_val, reloaded_prob)

        # Compare with saved row in results
        saved_row = df_results[df_results["Model"] == name].iloc[0]
        assert abs(re_acc - saved_row["Accuracy"]) < 1e-6
        assert abs(re_prec - saved_row["Precision"]) < 1e-6
        assert abs(re_rec - saved_row["Recall"]) < 1e-6
        assert abs(re_spec - saved_row["Specificity"]) < 1e-6
        assert abs(re_f1 - saved_row["F1_Score"]) < 1e-6
        assert abs(re_roc_auc - saved_row["ROC_AUC"]) < 1e-6
        assert abs(re_ap - saved_row["Average_Precision"]) < 1e-6
        assert (re_tn == saved_row["TN"]) and (re_fp == saved_row["FP"]) and (re_fn == saved_row["FN"]) and (re_tp == saved_row["TP"])
        print(f"  ✓ {item['file_name']}: Reloaded and verified with 0.0 discrepancy across all 8 metrics.")

    # -------------------------------------------------------------------------
    # Logistic Regression Coefficients Inspection
    # -------------------------------------------------------------------------
    print("\n[STEP 8] Extracting Logistic Regression Coefficients (Log-Odds & Odds Ratios)...")
    for lr_name in ["Logistic Regression (Standard)", "Logistic Regression (Balanced)"]:
        clf_lr = model_registry[lr_name]["model"]
        print(f"\n  --- {lr_name} ---")
        print(f"  Intercept: {clf_lr.intercept_[0]:.4f}")
        for feat, coef in zip(BRFSS_MODEL_FEATURES, clf_lr.coef_[0]):
            or_val = np.exp(coef)
            print(f"    {feat:<20}: log-odds beta = {coef:+.4f} | odds ratio exp(beta) = {or_val:.4f}")

    # Random forest feature importances summary
    print("\n[STEP 9] Random Forest Feature Importances (Gini MDI):")
    rf_df = pd.DataFrame({
        "Feature": BRFSS_MODEL_FEATURES,
        "RF_Standard_Gini": rf_std_clf.feature_importances_,
        "RF_Balanced_Gini": rf_bal_clf.feature_importances_
    }).sort_values("RF_Standard_Gini", ascending=False)
    print(rf_df.to_string(index=False))

    print("\n" + "=" * 80)
    print(" SUMMARY VALIDATION METRICS TABLE")
    print("=" * 80)
    print(df_results.to_string(index=False))
    print("=" * 80)
    print("PHASE 7B STEP 2 MODEL TRAINING, VALIDATION, AND SERIALIZATION COMPLETED SUCCESSFULLY!")


if __name__ == "__main__":
    main()

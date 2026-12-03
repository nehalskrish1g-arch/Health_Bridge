"""
07_nhis_model_training.py
=============================================================================
Project: Multilingual Deep Learning-Based Multi-Cancer Health Awareness
         and Colorectal Guidance System
Phase: Phase 7A — NHIS Model Training and Validation

Objectives:
  1. Load verified preprocessed NHIS training and validation datasets.
  2. Verify input features (strictly 9 model features) and quarantine metadata.
  3. Guarantee that the test set (nhis_test.csv) is NEVER loaded or evaluated.
  4. Train three benchmark models:
     - Model A: Logistic Regression (Standard and Balanced class weighting)
     - Model B: Random Forest Classifier (Standard and Balanced class weighting)
     - Model C: Multi-Layer Perceptron (Interim Scikit-Learn MLP baseline;
                TensorFlow verified as uninstalled in environment)
  5. Evaluate models exclusively on the validation set across 8 metrics:
     Accuracy, Precision, Recall/Sensitivity, Specificity, F1-Score,
     ROC-AUC, PR-AUC, and Confusion Matrix.
  6. Include a Majority-Class Baseline for rigorous context against class imbalance.
  7. Generate evaluation plots:
     - ROC curves
     - Precision-Recall curves
     - Confusion matrices
     - Random Forest feature importances
  8. Serialize all trained models and configurations under model/NHIS/.
  9. Reload and verify all saved model artifacts.

Scientific Boundaries:
  - Target: CANCER_HISTORY represents historical self-reported diagnosis.
  - NOT future risk prediction, NOT cancer diagnosis, NOT causal etiology.
  - Survey design variables are quarantined as metadata. Unweighted ML does
    not produce survey-weighted population estimates.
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

EXPECTED_TRAIN_ROWS = 21882
EXPECTED_VAL_ROWS = 4689


def resolve_project_root() -> Path:
    """Resolve project root directory robustly."""
    return Path(__file__).resolve().parent.parent


def main():
    print("=" * 80)
    print(" PHASE 7A: NHIS MODEL TRAINING AND VALIDATION")
    print("=" * 80)
    print(f"Python Executable : {sys.executable}")
    print(f"Random Seed       : {RANDOM_SEED}")

    project_root = resolve_project_root()
    processed_dir = project_root / "datasets" / "NHIS" / "processed"
    model_dir = project_root / "model" / "NHIS"
    plots_dir = model_dir / "plots"

    model_dir.mkdir(parents=True, exist_ok=True)
    plots_dir.mkdir(parents=True, exist_ok=True)

    train_path = processed_dir / "nhis_train.csv"
    val_path = processed_dir / "nhis_val.csv"
    test_path = processed_dir / "nhis_test.csv"

    # Strict restriction check
    if not train_path.exists() or not val_path.exists():
        raise FileNotFoundError("Required NHIS processed train or val files not found!")

    print(f"\n[STEP 1] Loading Training and Validation Data...")
    print(f"Train File : {train_path}")
    print(f"Val File   : {val_path}")
    print(f"Test File  : Strictly untouched (Exists: {test_path.exists()}) - NOT LOADED.")

    df_train = pd.read_csv(train_path)
    df_val = pd.read_csv(val_path)

    # -------------------------------------------------------------------------
    # Quality & Integrity Checks
    # -------------------------------------------------------------------------
    print("\n[STEP 2] Running Pre-Training Quality & Integrity Checks...")
    assert len(df_train) == EXPECTED_TRAIN_ROWS, f"Expected {EXPECTED_TRAIN_ROWS} train rows, got {len(df_train)}"
    assert len(df_val) == EXPECTED_VAL_ROWS, f"Expected {EXPECTED_VAL_ROWS} val rows, got {len(df_val)}"
    print(f"  ✓ Row counts verified: Train = {len(df_train):,}, Val = {len(df_val):,}")

    for col in MODEL_FEATURE_COLS:
        assert col in df_train.columns, f"Missing feature {col} in train!"
        assert col in df_val.columns, f"Missing feature {col} in val!"
    print(f"  ✓ All 9 model features confirmed present in both splits.")

    for meta in METADATA_COLS:
        assert meta not in MODEL_FEATURE_COLS, f"Leakage detected: {meta} in MODEL_FEATURE_COLS!"
    print(f"  ✓ Metadata isolation confirmed: {METADATA_COLS} quarantined from feature matrix.")

    X_train = df_train[MODEL_FEATURE_COLS]
    y_train = df_train[TARGET_COL]

    X_val = df_val[MODEL_FEATURE_COLS]
    y_val = df_val[TARGET_COL]

    assert X_train.isna().sum().sum() == 0, "Missing values found in X_train!"
    assert X_val.isna().sum().sum() == 0, "Missing values found in X_val!"
    assert y_train.isna().sum() == 0, "Missing values found in y_train!"
    assert y_val.isna().sum() == 0, "Missing values found in y_val!"
    print("  ✓ Zero missing values confirmed across all input matrices and target vectors.")

    train_pos = y_train.sum()
    val_pos = y_val.sum()
    print(f"  Train Target: 1 = {train_pos:,} ({y_train.mean()*100:.2f}%), 0 = {len(y_train)-train_pos:,}")
    print(f"  Val Target  : 1 = {val_pos:,} ({y_val.mean()*100:.2f}%), 0 = {len(y_val)-val_pos:,}")

    # -------------------------------------------------------------------------
    # Model Definitions
    # -------------------------------------------------------------------------
    print("\n[STEP 3] Initializing Model Architectures & Baselines...")

    # Check TensorFlow
    try:
        import tensorflow as tf
        tf_available = True
        print(f"  TensorFlow version: {tf.__version__}")
    except ImportError:
        tf_available = False
        print("  TensorFlow: NOT INSTALLED. Using Scikit-Learn MLPClassifier as Interim MLP Baseline.")

    model_registry = {}

    # Model A: Logistic Regression
    lr_std = LogisticRegression(
        max_iter=1000,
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

    # Model B: Random Forest
    rf_std = RandomForestClassifier(
        n_estimators=100,
        max_depth=10,
        min_samples_leaf=5,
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

    # Model C: Multi-Layer Perceptron (Interim Baseline)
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
    print("\n[STEP 4] Training Models and Evaluating on Validation Set...")

    results = []
    roc_curves_data = {}
    pr_curves_data = {}
    confusion_matrices = {}

    # Baseline 1: Majority Class Baseline
    y_pred_maj = np.zeros(len(y_val), dtype=int)
    y_prob_maj = np.zeros(len(y_val), dtype=float)
    tn_m, fp_m, fn_m, tp_m = confusion_matrix(y_val, y_pred_maj).ravel()
    maj_acc = accuracy_score(y_val, y_pred_maj)
    maj_prec = precision_score(y_val, y_pred_maj, zero_division=0)
    maj_rec = recall_score(y_val, y_pred_maj, zero_division=0)
    maj_spec = tn_m / (tn_m + fp_m)
    maj_f1 = f1_score(y_val, y_pred_maj, zero_division=0)
    maj_roc_auc = 0.500000
    maj_pr_auc = float(y_val.mean())

    results.append({
        "Model": "Majority Class Baseline",
        "Class_Weighting": "N/A (Always 0)",
        "Accuracy": maj_acc,
        "Precision": maj_prec,
        "Recall": maj_rec,
        "Specificity": maj_spec,
        "F1_Score": maj_f1,
        "ROC_AUC": maj_roc_auc,
        "PR_AUC": maj_pr_auc,
        "TN": tn_m,
        "FP": fp_m,
        "FN": fn_m,
        "TP": tp_m
    })
    confusion_matrices["Majority Class Baseline"] = np.array([[tn_m, fp_m], [fn_m, tp_m]])
    roc_curves_data["Majority Class Baseline"] = ([0.0, 1.0], [0.0, 1.0], maj_roc_auc)
    pr_curves_data["Majority Class Baseline"] = ([0.0, 1.0], [maj_pr_auc, maj_pr_auc], maj_pr_auc)

    print(f"  Evaluated Majority Class Baseline -> Acc: {maj_acc:.4f}, Rec: {maj_rec:.4f}, ROC-AUC: {maj_roc_auc:.4f}, PR-AUC: {maj_pr_auc:.4f}")

    # Train each registered model
    for name, item in model_registry.items():
        print(f"  Training {name}...")
        clf = item["model"]
        clf.fit(X_train, y_train)

        # Predictions at default threshold 0.5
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
        pr_auc = average_precision_score(y_val, y_prob)

        results.append({
            "Model": name,
            "Class_Weighting": item["class_weight"],
            "Accuracy": acc,
            "Precision": prec,
            "Recall": rec,
            "Specificity": spec,
            "F1_Score": f1,
            "ROC_AUC": roc_auc,
            "PR_AUC": pr_auc,
            "TN": tn,
            "FP": fp,
            "FN": fn,
            "TP": tp
        })

        confusion_matrices[name] = np.array([[tn, fp], [fn, tp]])

        fpr, tpr, _ = roc_curve(y_val, y_prob)
        roc_curves_data[name] = (fpr, tpr, roc_auc)

        precision_vals, recall_vals, _ = precision_recall_curve(y_val, y_prob)
        pr_curves_data[name] = (recall_vals, precision_vals, pr_auc)

        print(f"    Validation -> Acc: {acc:.4f}, Prec: {prec:.4f}, Rec: {rec:.4f}, Spec: {spec:.4f}, F1: {f1:.4f}, ROC-AUC: {roc_auc:.4f}, PR-AUC: {pr_auc:.4f}")

    df_results = pd.DataFrame(results)

    # -------------------------------------------------------------------------
    # Save Model Artifacts & Comparison Table
    # -------------------------------------------------------------------------
    print("\n[STEP 5] Saving Model Artifacts & Metrics Table...")
    comparison_csv_path = model_dir / "nhis_model_comparison.csv"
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
    print("\n[STEP 6] Generating Validation Performance Plots...")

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
    plt.title("ROC Curves on NHIS 2024 Validation Set (N = 4,689)", fontsize=12, fontweight="bold")
    plt.legend(loc="lower right", fontsize=9)
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.tight_layout()
    roc_plot_path = plots_dir / "roc_curves.png"
    plt.savefig(roc_plot_path)
    plt.close()
    print(f"  Saved ROC Plot: {roc_plot_path}")

    # Plot 2: Precision-Recall Curves
    plt.figure(figsize=(8, 6), dpi=300)
    for name, (rec_vals, prec_vals, pr_auc_val) in pr_curves_data.items():
        if name == "Majority Class Baseline":
            plt.plot(rec_vals, prec_vals, linestyle="--", color="gray", label=f"{name} (Prevalence = {pr_auc_val:.4f})")
        else:
            plt.plot(rec_vals, prec_vals, lw=2, label=f"{name} (PR-AUC = {pr_auc_val:.4f})")
    plt.axhline(y=y_val.mean(), color="black", linestyle=":", alpha=0.6, label=f"Baseline Prevalence ({y_val.mean():.4f})")
    plt.xlim([0.0, 1.0])
    plt.ylim([0.0, 1.05])
    plt.xlabel("Recall (Sensitivity)", fontsize=11)
    plt.ylabel("Precision (Positive Predictive Value)", fontsize=11)
    plt.title("Precision-Recall Curves on NHIS 2024 Validation Set (N = 4,689)", fontsize=12, fontweight="bold")
    plt.legend(loc="upper right", fontsize=9)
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
        ax.set_xticklabels(["No Cancer (0)", "Cancer (1)"])
        ax.set_yticklabels(["No Cancer (0)", "Cancer (1)"])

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

    plt.figure(figsize=(10, 6), dpi=300)
    y_pos = np.arange(len(MODEL_FEATURE_COLS))
    bar_width = 0.35

    plt.barh(y_pos - bar_width/2, importances_std[indices], height=bar_width, label="RF (Standard)", color="#1f77b4")
    plt.barh(y_pos + bar_width/2, importances_bal[indices], height=bar_width, label="RF (Balanced)", color="#ff7f0e")

    plt.yticks(y_pos, [MODEL_FEATURE_COLS[i] for i in indices], fontsize=10)
    plt.xlabel("Gini Feature Importance (Mean Decrease in Impurity)", fontsize=11)
    plt.title("Random Forest Feature Importances on NHIS 2024", fontsize=12, fontweight="bold")
    plt.legend(loc="lower right", fontsize=10)
    plt.grid(axis="x", linestyle="--", alpha=0.5)
    plt.tight_layout()
    fi_plot_path = plots_dir / "rf_feature_importance.png"
    plt.savefig(fi_plot_path)
    plt.close()
    print(f"  Saved Feature Importance Plot: {fi_plot_path}")

    # -------------------------------------------------------------------------
    # Verification of Model Reloading
    # -------------------------------------------------------------------------
    print("\n[STEP 7] Verifying Model Artifact Reloading & Inference...")
    sample_X = X_val.head(5)
    for name, item in model_registry.items():
        artifact_path = model_dir / item["file_name"]
        loaded_clf = joblib.load(artifact_path)
        sample_pred = loaded_clf.predict(sample_X)
        sample_prob = loaded_clf.predict_proba(sample_X)[:, 1]
        assert len(sample_pred) == 5, f"Prediction shape mismatch on {name}!"
        assert len(sample_prob) == 5, f"Probability shape mismatch on {name}!"
        print(f"  ✓ Successfully reloaded {item['file_name']}: sample predictions = {sample_pred}")

    print("\n" + "=" * 80)
    print(" SUMMARY VALIDATION METRICS TABLE")
    print("=" * 80)
    print(df_results.to_string(index=False))
    print("=" * 80)
    print("PHASE 7A MODEL TRAINING, VALIDATION, AND SERIALIZATION COMPLETED SUCCESSFULLY!")


if __name__ == "__main__":
    main()

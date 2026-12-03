"""
07F_brfss_deep_learning_test_evaluation.py
=============================================================================
Project: Multilingual Deep Learning-Based Multi-Cancer Health Awareness
         and Colorectal Guidance System
Phase: Phase 7F — Step 3: Final Held-Out Test Evaluation

Objective:
  1. Perform pre-evaluation verification on the frozen selected Keras model
     (model/BRFSS_DL/selected_mlp_model.keras) and config BEFORE loading test data.
  2. Load ONLY the untouched held-out test split (brfss_X_test.csv, brfss_y_test.csv).
  3. Evaluate at the frozen decision threshold (0.50) without retraining,
     modifying weights, changing preprocessing, or tuning thresholds.
  4. Save all outputs under model/BRFSS_DL/test_evaluation/.
=============================================================================
"""

import json
import os
import sys
from pathlib import Path

os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
import tensorflow as tf
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)


def resolve_project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def main() -> None:
    root = resolve_project_root()
    dl_dir = root / "model" / "BRFSS_DL"
    model_path = dl_dir / "selected_mlp_model.keras"
    config_path = dl_dir / "selected_model_config.json"
    val_metrics_path = dl_dir / "validation_metrics.csv"

    out_dir = dl_dir / "test_evaluation"
    plots_dir = out_dir / "plots"
    plots_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 80)
    print("PHASE 7F — STEP 3: BRFSS DEEP LEARNING HELD-OUT TEST EVALUATION")
    print("=" * 80)
    print(f"Python: {sys.version.split()[0]} | TensorFlow: {tf.__version__} | Keras: {tf.keras.__version__}")
    print(f"NumPy: {np.__version__} | pandas: {pd.__version__} | scikit-learn: {sklearn.__version__}")

    # -------------------------------------------------------------------------
    # 1. Pre-Evaluation Verification (BEFORE loading test data)
    # -------------------------------------------------------------------------
    assert model_path.exists(), f"Selected model not found: {model_path}"
    assert config_path.exists(), f"Selected model config not found: {config_path}"
    assert val_metrics_path.exists(), f"Validation metrics not found: {val_metrics_path}"

    config = json.loads(config_path.read_text(encoding="utf-8"))
    expected_features = config["features"]
    frozen_threshold = float(config["threshold"])

    assert config["selected_experiment"] == "mlp_class_weighted", (
        f"Unexpected selected_experiment: {config['selected_experiment']}"
    )
    assert frozen_threshold == 0.50, f"Unexpected frozen threshold: {frozen_threshold}"
    assert len(expected_features) == 13, f"Expected 13 features, got {len(expected_features)}"
    assert int(config["trainable_parameters"]) == 3521, (
        f"Unexpected config trainable_parameters: {config['trainable_parameters']}"
    )

    model = tf.keras.models.load_model(model_path, compile=False)
    assert model.input_shape == (None, 13), f"Unexpected model input shape: {model.input_shape}"

    trainable_params = int(np.sum([np.prod(v.shape) for v in model.trainable_weights]))
    assert trainable_params == 3521, f"Expected 3521 trainable params, got {trainable_params}"

    print("Pre-evaluation checks PASSED:")
    print(f"  Model path          : {model_path}")
    print(f"  Selected experiment : {config['selected_experiment']}")
    print(f"  Input shape         : {model.input_shape}")
    print(f"  Trainable params    : {trainable_params:,}")
    print(f"  Frozen threshold    : {frozen_threshold:.2f}")
    print("  Target encoding     : Class 1 = Up-to-Date | Class 0 = Not Up-to-Date")

    # -------------------------------------------------------------------------
    # 2. Load Held-Out Test Split ONLY (after pre-evaluation checks)
    # -------------------------------------------------------------------------
    proc_dir = root / "datasets" / "BRFSS" / "processed"
    X_test_path = proc_dir / "brfss_X_test.csv"
    y_test_path = proc_dir / "brfss_y_test.csv"
    assert X_test_path.exists() and y_test_path.exists(), "Test split files missing!"

    X_test_df = pd.read_csv(X_test_path)
    y_test_df = pd.read_csv(y_test_path)

    assert X_test_df.shape[1] == 13, f"Unexpected X_test column count: {X_test_df.shape}"
    assert len(X_test_df) == len(y_test_df), "Row count mismatch between X_test and y_test!"
    assert list(X_test_df.columns) == expected_features, "X_test feature order mismatch!"
    assert "CRC_SCREENING_UPTODATE" in y_test_df.columns, "Missing target column CRC_SCREENING_UPTODATE!"

    X_test = X_test_df.to_numpy(dtype=np.float32)
    y_test = y_test_df["CRC_SCREENING_UPTODATE"].to_numpy(dtype=np.int32)

    assert set(np.unique(y_test)).issubset({0, 1}), "Non-binary y_test values!"
    assert np.isfinite(X_test).all(), "NaN or Inf detected in X_test!"
    assert np.isfinite(y_test).all(), "NaN or Inf detected in y_test!"

    n_test = len(y_test)
    n_pos = int(y_test.sum())
    n_neg = int((y_test == 0).sum())
    prevalence = float(n_pos / n_test)
    print(f"\nHeld-out test split verified: {n_test:,} rows x {X_test.shape[1]} features")
    print(f"  Class 1 (Up-to-Date)     : {n_pos:,} ({prevalence * 100:.2f}%)")
    print(f"  Class 0 (Not Up-to-Date) : {n_neg:,} ({(1.0 - prevalence) * 100:.2f}%)")

    # -------------------------------------------------------------------------
    # 3. Inference & Metrics at Frozen Threshold (0.50)
    # -------------------------------------------------------------------------
    y_prob = model.predict(X_test, batch_size=1024, verbose=0).ravel()
    assert np.isfinite(y_prob).all(), "NaN or Inf in predicted probabilities!"
    y_pred = (y_prob >= frozen_threshold).astype(int)

    cm = confusion_matrix(y_test, y_pred, labels=[0, 1])
    tn, fp, fn, tp = (int(x) for x in cm.ravel())

    accuracy = float(accuracy_score(y_test, y_pred))
    class1_precision = float(precision_score(y_test, y_pred, pos_label=1, zero_division=0))
    class1_recall = float(recall_score(y_test, y_pred, pos_label=1, zero_division=0))
    class0_recall = float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0  # Specificity
    class0_precision = float(tn / (tn + fn)) if (tn + fn) > 0 else 0.0  # NPV
    class1_f1 = float(f1_score(y_test, y_pred, pos_label=1, zero_division=0))
    roc_auc = float(roc_auc_score(y_test, y_prob))
    pr_auc = float(average_precision_score(y_test, y_prob))

    cls_report = classification_report(
        y_test,
        y_pred,
        labels=[0, 1],
        target_names=["Class 0 (Not Up-to-Date)", "Class 1 (Up-to-Date)"],
        digits=4,
    )

    test_metrics = {
        "Model": "MLP (Class-Weighted BCE) — Frozen Selected",
        "Selected_Experiment": config["selected_experiment"],
        "Threshold": frozen_threshold,
        "Test_Samples": n_test,
        "Class_1_Count": n_pos,
        "Class_0_Count": n_neg,
        "Class_1_Prevalence": prevalence,
        "Accuracy": accuracy,
        "Class_1_Precision": class1_precision,
        "Class_1_Recall_Sensitivity": class1_recall,
        "Class_0_Recall_Specificity": class0_recall,
        "Class_0_Precision_NPV": class0_precision,
        "Class_1_F1_Score": class1_f1,
        "ROC_AUC": roc_auc,
        "PR_AUC_Average_Precision": pr_auc,
        "TN": tn,
        "FP": fp,
        "FN": fn,
        "TP": tp,
    }

    print("\n--- Final Held-Out Test Metrics (Threshold = 0.50) ---")
    for k, v in test_metrics.items():
        if isinstance(v, float):
            print(f"  {k}: {v:.6f}")
        else:
            print(f"  {k}: {v}")
    print("\nClassification Report:\n" + cls_report)

    # Save metrics & classification report
    pd.DataFrame([test_metrics]).to_csv(out_dir / "test_metrics.csv", index=False)
    (out_dir / "test_metrics.json").write_text(json.dumps(test_metrics, indent=2), encoding="utf-8")
    (out_dir / "classification_report.txt").write_text(cls_report, encoding="utf-8")

    # Validation vs. Test Comparison Table
    val_df = pd.read_csv(val_metrics_path)
    val_row = val_df[val_df["Experiment"] == "mlp_class_weighted"].iloc[0]
    comparison_rows = [
        {
            "Metric": "Accuracy",
            "Validation": float(val_row["Accuracy"]),
            "Held_Out_Test": accuracy,
            "Delta_Test_Minus_Val": accuracy - float(val_row["Accuracy"]),
        },
        {
            "Metric": "Class 1 Precision",
            "Validation": float(val_row["Precision"]),
            "Held_Out_Test": class1_precision,
            "Delta_Test_Minus_Val": class1_precision - float(val_row["Precision"]),
        },
        {
            "Metric": "Class 1 Recall / Sensitivity",
            "Validation": float(val_row["Recall"]),
            "Held_Out_Test": class1_recall,
            "Delta_Test_Minus_Val": class1_recall - float(val_row["Recall"]),
        },
        {
            "Metric": "Class 0 Recall / Specificity",
            "Validation": float(val_row["Specificity"]),
            "Held_Out_Test": class0_recall,
            "Delta_Test_Minus_Val": class0_recall - float(val_row["Specificity"]),
        },
        {
            "Metric": "Class 0 Precision / NPV",
            "Validation": float(val_row["TN"]) / float(val_row["TN"] + val_row["FN"]),
            "Held_Out_Test": class0_precision,
            "Delta_Test_Minus_Val": class0_precision - (float(val_row["TN"]) / float(val_row["TN"] + val_row["FN"])),
        },
        {
            "Metric": "Class 1 F1-Score",
            "Validation": float(val_row["F1_Score"]),
            "Held_Out_Test": class1_f1,
            "Delta_Test_Minus_Val": class1_f1 - float(val_row["F1_Score"]),
        },
        {
            "Metric": "ROC-AUC",
            "Validation": float(val_row["ROC_AUC"]),
            "Held_Out_Test": roc_auc,
            "Delta_Test_Minus_Val": roc_auc - float(val_row["ROC_AUC"]),
        },
        {
            "Metric": "PR-AUC (Average Precision)",
            "Validation": float(val_row["PR_AUC"]),
            "Held_Out_Test": pr_auc,
            "Delta_Test_Minus_Val": pr_auc - float(val_row["PR_AUC"]),
        },
    ]
    pd.DataFrame(comparison_rows).to_csv(out_dir / "validation_vs_test_comparison.csv", index=False)

    # -------------------------------------------------------------------------
    # 4. Visualizations
    # -------------------------------------------------------------------------
    # Plot 1: Confusion Matrix
    fig, ax = plt.subplots(figsize=(6.5, 5.2))
    im = ax.imshow(cm, cmap="Blues")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    ax.set_title(
        "BRFSS 2024 Held-Out Test Confusion Matrix\n"
        f"Selected Class-Weighted MLP (Threshold = {frozen_threshold:.2f}, N = {n_test:,})"
    )
    ax.set_xticks([0, 1])
    ax.set_yticks([0, 1])
    ax.set_xticklabels(["Predicted Class 0\n(Not Up-to-Date)", "Predicted Class 1\n(Up-to-Date)"])
    ax.set_yticklabels(["Actual Class 0\n(Not Up-to-Date)", "Actual Class 1\n(Up-to-Date)"])
    ax.set_xlabel("Predicted Screening Status")
    ax.set_ylabel("Self-Reported Screening Status")
    thresh_color = cm.max() / 2.0
    for i in range(2):
        for j in range(2):
            color = "white" if cm[i, j] > thresh_color else "black"
            ax.text(j, i, f"{cm[i, j]:,}", ha="center", va="center", color=color, fontsize=11, fontweight="bold")
    fig.tight_layout()
    fig.savefig(plots_dir / "test_confusion_matrix.png", dpi=150)
    plt.close(fig)

    # Plot 2: ROC Curve
    fpr, tpr, _ = roc_curve(y_test, y_prob)
    fig, ax = plt.subplots(figsize=(6.5, 5.2))
    ax.plot(fpr, tpr, color="#1f77b4", lw=2, label=f"Class-Weighted MLP (ROC-AUC = {roc_auc:.4f})")
    ax.plot([0, 1], [0, 1], "k--", alpha=0.6, label="Random Baseline (AUC = 0.5000)")
    ax.set_title("BRFSS 2024 Held-Out Test ROC Curve\n(Class 1 = Up-to-Date vs. Class 0 = Not Up-to-Date)")
    ax.set_xlabel("False Positive Rate (1 - Class 0 Specificity)")
    ax.set_ylabel("True Positive Rate (Class 1 Recall / Sensitivity)")
    ax.legend(loc="lower right")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(plots_dir / "test_roc_curve.png", dpi=150)
    plt.close(fig)

    # Plot 3: Precision-Recall Curve
    prec, rec, _ = precision_recall_curve(y_test, y_prob)
    fig, ax = plt.subplots(figsize=(6.5, 5.2))
    ax.plot(rec, prec, color="#2ca02c", lw=2, label=f"Class-Weighted MLP (AP = {pr_auc:.4f})")
    ax.axhline(
        y=prevalence,
        color="k",
        linestyle="--",
        alpha=0.6,
        label=f"Class 1 Prevalence Baseline = {prevalence:.4f}",
    )
    ax.set_title("BRFSS 2024 Held-Out Test Precision-Recall Curve\n(Positive Class: Class 1 = Up-to-Date)")
    ax.set_xlabel("Class 1 Recall (Sensitivity)")
    ax.set_ylabel("Class 1 Precision")
    ax.set_xlim([0.0, 1.0])
    ax.set_ylim([0.0, 1.02])
    ax.legend(loc="lower left")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(plots_dir / "test_pr_curve.png", dpi=150)
    plt.close(fig)

    print("\nALL PHASE 7F STEP 3 TEST EVALUATION ARTIFACTS SAVED TO model/BRFSS_DL/test_evaluation/")


if __name__ == "__main__":
    main()

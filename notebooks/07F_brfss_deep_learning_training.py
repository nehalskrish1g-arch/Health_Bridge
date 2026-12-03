"""
07F_brfss_deep_learning_training.py
=============================================================================
Project: Multilingual Deep Learning-Based Multi-Cancer Health Awareness
         and Colorectal Guidance System
Phase: Phase 7F — Step 2: TensorFlow/Keras Tabular MLP Training & Validation

Objective:
  1. Reuse verified BRFSS 2024 training and validation splits ONLY.
  2. Never load or evaluate held-out test splits (brfss_X_test.csv, etc.).
  3. Build the candidate 13 -> 64 -> 32 -> 16 -> 1 Keras MLP (3,521 params).
  4. Train & compare Unweighted vs. Class-Weighted Binary Cross-Entropy.
  5. Evaluate both on validation data across Accuracy, Precision, Recall,
     Specificity (TN / (TN + FP)), F1-score, ROC-AUC, PR-AUC, and CM.
  6. Save all artifacts separately under model/BRFSS_DL/.
=============================================================================
"""

import json
import os
import random
import shutil
import sys
from pathlib import Path

SEED = 42
os.environ["PYTHONHASHSEED"] = str(SEED)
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
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.utils.class_weight import compute_class_weight


EXPECTED_FEATURES = [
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

LEARNING_RATE = 0.001
BATCH_SIZE = 256
MAX_EPOCHS = 100
EARLY_STOPPING_PATIENCE = 10
THRESHOLD = 0.50


def set_reproducible_seeds(seed: int = SEED) -> None:
    random.seed(seed)
    np.random.seed(seed)
    tf.random.set_seed(seed)
    tf.keras.utils.set_random_seed(seed)


def resolve_project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def build_mlp_model() -> tf.keras.Model:
    model = tf.keras.Sequential(
        [
            tf.keras.Input(shape=(13,), name="brfss_features"),
            tf.keras.layers.Dense(64, activation="relu", name="dense_1"),
            tf.keras.layers.Dropout(0.25, name="dropout_1"),
            tf.keras.layers.Dense(32, activation="relu", name="dense_2"),
            tf.keras.layers.Dropout(0.15, name="dropout_2"),
            tf.keras.layers.Dense(16, activation="relu", name="dense_3"),
            tf.keras.layers.Dense(1, activation="sigmoid", name="output"),
        ],
        name="brfss_tabular_mlp",
    )
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=LEARNING_RATE),
        loss="binary_crossentropy",
        metrics=[
            tf.keras.metrics.BinaryAccuracy(name="accuracy"),
            tf.keras.metrics.Precision(name="precision"),
            tf.keras.metrics.Recall(name="recall"),
            tf.keras.metrics.AUC(name="auc", curve="ROC"),
        ],
    )
    return model


def compute_validation_metrics(y_true: np.ndarray, y_prob: np.ndarray, threshold: float = THRESHOLD) -> dict:
    y_pred = (y_prob >= threshold).astype(int)
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()
    specificity = float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0

    return {
        "Accuracy": float(accuracy_score(y_true, y_pred)),
        "Precision": float(precision_score(y_true, y_pred, pos_label=1, zero_division=0)),
        "Recall": float(recall_score(y_true, y_pred, pos_label=1, zero_division=0)),
        "Specificity": specificity,
        "F1_Score": float(f1_score(y_true, y_pred, pos_label=1, zero_division=0)),
        "ROC_AUC": float(roc_auc_score(y_true, y_prob)),
        "PR_AUC": float(average_precision_score(y_true, y_prob)),
        "TN": int(tn),
        "FP": int(fp),
        "FN": int(fn),
        "TP": int(tp),
        "Threshold": float(threshold),
    }


def main() -> None:
    set_reproducible_seeds(SEED)
    root = resolve_project_root()
    proc_dir = root / "datasets" / "BRFSS" / "processed"
    out_dir = root / "model" / "BRFSS_DL"
    plots_dir = out_dir / "plots"
    plots_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 80)
    print("PHASE 7F — STEP 2: BRFSS TENSORFLOW/KERAS MLP TRAINING & VALIDATION")
    print("=" * 80)
    print(f"Python: {sys.version.split()[0]} | TensorFlow: {tf.__version__} | Keras: {tf.keras.__version__}")
    print(f"NumPy: {np.__version__} | pandas: {pd.__version__} | scikit-learn: {sklearn.__version__}")

    # 1. Load ONLY Training and Validation Splits (NEVER load test files)
    X_train_df = pd.read_csv(proc_dir / "brfss_X_train.csv")
    y_train_df = pd.read_csv(proc_dir / "brfss_y_train.csv")
    X_val_df = pd.read_csv(proc_dir / "brfss_X_val.csv")
    y_val_df = pd.read_csv(proc_dir / "brfss_y_val.csv")

    assert X_train_df.shape == (147818, 13), f"Unexpected X_train shape: {X_train_df.shape}"
    assert X_val_df.shape == (31675, 13), f"Unexpected X_val shape: {X_val_df.shape}"
    assert list(X_train_df.columns) == EXPECTED_FEATURES, "X_train feature order mismatch!"
    assert list(X_val_df.columns) == EXPECTED_FEATURES, "X_val feature order mismatch!"

    X_train = X_train_df.to_numpy(dtype=np.float32)
    y_train = y_train_df["CRC_SCREENING_UPTODATE"].to_numpy(dtype=np.int32)
    X_val = X_val_df.to_numpy(dtype=np.float32)
    y_val = y_val_df["CRC_SCREENING_UPTODATE"].to_numpy(dtype=np.int32)

    assert set(np.unique(y_train)).issubset({0, 1}), "Non-binary y_train!"
    assert set(np.unique(y_val)).issubset({0, 1}), "Non-binary y_val!"
    assert np.isfinite(X_train).all() and np.isfinite(X_val).all(), "NaN or Inf detected in features!"

    print(f"Train samples: {len(y_train):,} (Class 1: {y_train.sum():,}, Class 0: {(y_train == 0).sum():,})")
    print(f"Val samples  : {len(y_val):,} (Class 1: {y_val.sum():,}, Class 0: {(y_val == 0).sum():,})")

    # 2. Compute Class Weights strictly from y_train
    cw_arr = compute_class_weight(class_weight="balanced", classes=np.array([0, 1]), y=y_train)
    class_weight_dict = {0: float(cw_arr[0]), 1: float(cw_arr[1])}
    print(f"Computed Training Class Weights: {class_weight_dict}")

    # 3. Verify Architecture & Parameter Count
    probe_model = build_mlp_model()
    probe_model.summary()
    trainable_params = int(np.sum([np.prod(v.shape) for v in probe_model.trainable_weights]))
    assert trainable_params == 3521, f"Expected 3521 trainable params, got {trainable_params}"
    print(f"Verified Trainable Parameters: {trainable_params:,}")

    summary_lines: list[str] = []
    probe_model.summary(print_fn=lambda x: summary_lines.append(x))
    (out_dir / "model_architecture_summary.txt").write_text("\n".join(summary_lines), encoding="utf-8")

    # 4. Run Both Experiments
    experiments = [
        {"name": "mlp_unweighted", "label": "MLP (Unweighted BCE)", "class_weight": None},
        {"name": "mlp_class_weighted", "label": "MLP (Class-Weighted BCE)", "class_weight": class_weight_dict},
    ]

    all_metrics = []
    all_histories = {}
    val_probs = {}

    for exp in experiments:
        print(f"\n--- Training {exp['label']} ---")
        set_reproducible_seeds(SEED)
        model = build_mlp_model()
        ckpt_path = out_dir / f"{exp['name']}_best.keras"

        callbacks = [
            tf.keras.callbacks.EarlyStopping(
                monitor="val_loss",
                patience=EARLY_STOPPING_PATIENCE,
                restore_best_weights=True,
                verbose=1,
            ),
            tf.keras.callbacks.ModelCheckpoint(
                filepath=str(ckpt_path),
                monitor="val_loss",
                save_best_only=True,
                verbose=1,
            ),
        ]

        history = model.fit(
            X_train,
            y_train,
            validation_data=(X_val, y_val),
            epochs=MAX_EPOCHS,
            batch_size=BATCH_SIZE,
            class_weight=exp["class_weight"],
            callbacks=callbacks,
            verbose=2,
        )

        hist_dict = {k: [float(v) for v in vals] for k, vals in history.history.items()}
        best_epoch = int(np.argmin(hist_dict["val_loss"])) + 1
        hist_dict["best_epoch"] = best_epoch
        all_histories[exp["name"]] = hist_dict

        # Reload best checkpoint and evaluate on validation set
        best_model = tf.keras.models.load_model(ckpt_path)
        y_val_prob = best_model.predict(X_val, batch_size=1024, verbose=0).ravel()
        val_probs[exp["name"]] = y_val_prob

        metrics = compute_validation_metrics(y_val, y_val_prob, threshold=THRESHOLD)
        metrics["Experiment"] = exp["name"]
        metrics["Model"] = exp["label"]
        metrics["Best_Epoch"] = best_epoch
        metrics["Epochs_Run"] = len(hist_dict["val_loss"])
        all_metrics.append(metrics)

        print(f"Best Epoch: {best_epoch} | Val Metrics: {metrics}")

    # 5. Model Selection (Class-Weighted vs. Unweighted at tau=0.50)
    # Consistent with Phase 7D/7E objective, select Class-Weighted MLP if it achieves
    # balanced Class 0 specificity (> 0.50) and comparable ROC-AUC/PR-AUC.
    metrics_df = pd.DataFrame(all_metrics)
    metrics_df.to_csv(out_dir / "validation_metrics.csv", index=False)

    weighted_row = metrics_df[metrics_df["Experiment"] == "mlp_class_weighted"].iloc[0]
    unweighted_row = metrics_df[metrics_df["Experiment"] == "mlp_unweighted"].iloc[0]

    selected_exp = (
        "mlp_class_weighted"
        if weighted_row["Specificity"] > unweighted_row["Specificity"]
        and abs(weighted_row["ROC_AUC"] - unweighted_row["ROC_AUC"]) <= 0.01
        else "mlp_unweighted"
    )
    selected_ckpt_src = out_dir / f"{selected_exp}_best.keras"
    selected_ckpt_dst = out_dir / "selected_mlp_model.keras"
    shutil.copy2(selected_ckpt_src, selected_ckpt_dst)
    print(f"\nSelected Candidate: {selected_exp} -> copied to {selected_ckpt_dst}")

    # 6. Save Training History & Config
    (out_dir / "training_history.json").write_text(json.dumps(all_histories, indent=2), encoding="utf-8")

    config_payload = {
        "selected_experiment": selected_exp,
        "selected_checkpoint": str(selected_ckpt_dst.relative_to(root).as_posix()),
        "threshold": THRESHOLD,
        "architecture": "Input(13) -> Dense(64, relu) -> Dropout(0.25) -> Dense(32, relu) -> Dropout(0.15) -> Dense(16, relu) -> Dense(1, sigmoid)",
        "trainable_parameters": trainable_params,
        "optimizer": "Adam",
        "learning_rate": LEARNING_RATE,
        "loss": "binary_crossentropy",
        "batch_size": BATCH_SIZE,
        "max_epochs": MAX_EPOCHS,
        "early_stopping_patience": EARLY_STOPPING_PATIENCE,
        "class_weights_train": class_weight_dict,
        "random_seed": SEED,
        "features": EXPECTED_FEATURES,
        "environment": {
            "python": sys.version.split()[0],
            "tensorflow": tf.__version__,
            "keras": tf.keras.__version__,
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "scikit_learn": sklearn.__version__,
        },
    }
    (out_dir / "selected_model_config.json").write_text(json.dumps(config_payload, indent=2), encoding="utf-8")

    # 7. Generate Validation Plots
    # Plot A: Training & Validation Loss / AUC curves
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    for exp_name, label in [("mlp_unweighted", "Unweighted BCE"), ("mlp_class_weighted", "Class-Weighted BCE")]:
        h = all_histories[exp_name]
        epochs_range = range(1, len(h["loss"]) + 1)
        axes[0].plot(epochs_range, h["val_loss"], label=f"{label} (val)")
        axes[0].plot(epochs_range, h["loss"], linestyle="--", alpha=0.6, label=f"{label} (train)")
        axes[1].plot(epochs_range, h["val_auc"], label=f"{label} (val AUC)")
    axes[0].set_title("BRFSS MLP Training & Validation Loss")
    axes[0].set_xlabel("Epoch")
    axes[0].set_ylabel("Binary Cross-Entropy Loss")
    axes[0].legend()
    axes[1].set_title("BRFSS MLP Validation ROC-AUC")
    axes[1].set_xlabel("Epoch")
    axes[1].set_ylabel("ROC-AUC")
    axes[1].legend()
    fig.tight_layout()
    fig.savefig(plots_dir / "training_curves.png", dpi=150)
    plt.close(fig)

    # Plot B: ROC and PR Curves
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    for exp_name, label in [("mlp_unweighted", "Unweighted BCE"), ("mlp_class_weighted", "Class-Weighted BCE")]:
        probs = val_probs[exp_name]
        fpr, tpr, _ = roc_curve(y_val, probs)
        roc_val = roc_auc_score(y_val, probs)
        axes[0].plot(fpr, tpr, label=f"{label} (AUC={roc_val:.4f})")

        prec, rec, _ = precision_recall_curve(y_val, probs)
        pr_val = average_precision_score(y_val, probs)
        axes[1].plot(rec, prec, label=f"{label} (PR-AUC={pr_val:.4f})")

    axes[0].plot([0, 1], [0, 1], "k--", alpha=0.5)
    axes[0].set_title("Validation ROC Curves (BRFSS MLP)")
    axes[0].set_xlabel("False Positive Rate")
    axes[0].set_ylabel("True Positive Rate")
    axes[0].legend()

    axes[1].axhline(y=float(y_val.mean()), color="k", linestyle="--", alpha=0.5, label=f"Prevalence={y_val.mean():.4f}")
    axes[1].set_title("Validation Precision-Recall Curves (BRFSS MLP)")
    axes[1].set_xlabel("Recall")
    axes[1].set_ylabel("Precision")
    axes[1].legend()
    fig.tight_layout()
    fig.savefig(plots_dir / "roc_pr_curves.png", dpi=150)
    plt.close(fig)

    # Plot C: Confusion Matrices
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    for idx, m in enumerate(all_metrics):
        cm = np.array([[m["TN"], m["FP"]], [m["FN"], m["TP"]]])
        im = axes[idx].imshow(cm, cmap="Blues")
        axes[idx].set_title(f"{m['Model']}\n(Threshold = 0.50)")
        axes[idx].set_xticks([0, 1])
        axes[idx].set_yticks([0, 1])
        axes[idx].set_xticklabels(["Pred 0", "Pred 1"])
        axes[idx].set_yticklabels(["True 0", "True 1"])
        for i in range(2):
            for j in range(2):
                axes[idx].text(j, i, f"{cm[i, j]:,}", ha="center", va="center", color="black")
    fig.tight_layout()
    fig.savefig(plots_dir / "confusion_matrices.png", dpi=150)
    plt.close(fig)

    print("\nALL PHASE 7F STEP 2 ARTIFACTS SAVED TO model/BRFSS_DL/")


if __name__ == "__main__":
    main()

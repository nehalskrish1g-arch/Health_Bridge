"""
05_brfss_preprocessing.py
=============================================================================
Project: Multilingual Deep Learning-Based Multi-Cancer Health Awareness
         and Colorectal Guidance System
Phase: Phase 6C — BRFSS 2024 Data Preprocessing and Feature Engineering

Objective:
  1. Load verified variables from raw BRFSS 2024 (LLCP2024.XPT).
  2. Filter to the approved target-classified screening cohort (Ages 45-75 with
     valid _CRCREC3 in {1, 2, 3}, N = 227,647).
  3. Formulate the binary target variable CRC_SCREENING_UPTODATE:
     - Code 1 -> 1 (Up-to-date with recommended CRC screening)
     - Codes 2 and 3 -> 0 (Not up-to-date with recommended CRC screening)
     * Note: This target reflects self-reported guideline screening adherence,
       NOT cancer diagnosis, absence, or future risk.
  4. Perform predictor validity filtering to construct the approved complete-case
     analytical cohort (N = 211,169).
  5. Perform joint stratified splitting by _STATE and binary target:
     - 70% Train: 147,818 records
     - 15% Validation: 31,675 records
     - 15% Test: 31,676 records
     - Random seed: 42
  6. Fit preprocessing transformers (StandardScaler for continuous age,
     OneHotEncoder for categorical features) strictly on training data ONLY.
  7. Preserve complex survey metadata (_STATE, SEQNO, _LLCPWT, _STSTR, _PSU)
     strictly as metadata, completely quarantined from model feature matrices.
  8. Export full split datasets, separated X/y matrices, and the fitted
     preprocessor pipeline (.joblib) into datasets/BRFSS/processed/.
  9. Run all 14 comprehensive data integrity and verification assertions.

Strict Constraints:
  - Original 'LLCP2024.XPT' is NEVER modified or overwritten.
  - Processed independently from NHIS. No dataset merging.
  - No model training in this script.
=============================================================================
"""

import os
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedShuffleSplit
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
import joblib

# -----------------------------------------------------------------------------
# Explicit Column Specifications
# -----------------------------------------------------------------------------
RAW_COLUMNS = [
    "_STATE",     # State FIPS code
    "SEQNO",      # Sequence number within state
    "_AGE80",     # Imputed single-year age (18-80)
    "_SEX",       # CDC calculated sex (1: Male, 2: Female)
    "DIABETE4",   # Diabetes status
    "_BMI5CAT",   # BMI category (1: Underweight, 2: Normal, 3: Overweight, 4: Obese)
    "_SMOKER3",   # Smoking status (1: Everyday, 2: Someday, 3: Former, 4: Never)
    "EXERANY2",   # Leisure physical activity (1: Yes, 2: No)
    "_CRCREC3",   # Colorectal screening recommendation adherence (1, 2, 3)
    "_LLCPWT",    # Final annual sampling weight
    "_STSTR",     # Sample design stratum identifier
    "_PSU",       # Primary sampling unit cluster identifier
]

TARGET_COL = "CRC_SCREENING_UPTODATE"
METADATA_COLS = ["_STATE", "SEQNO", "_LLCPWT", "_STSTR", "_PSU", "COMPOSITE_ID"]

# Feature columns for transformation
NUMERIC_FEATURE_COLS = ["_AGE80"]
CATEGORICAL_FEATURE_COLS = ["_SEX", "_BMI5CAT", "_SMOKER3"]
BINARY_FEATURE_COLS = ["DIABETES", "EXERCISE"]

RAW_PREDICTOR_COLS = NUMERIC_FEATURE_COLS + CATEGORICAL_FEATURE_COLS + BINARY_FEATURE_COLS


def resolve_project_root() -> Path:
    """Dynamically determine the project root directory."""
    return Path(__file__).resolve().parent.parent


def build_preprocessor() -> ColumnTransformer:
    """
    Construct the ColumnTransformer pipeline:
    - StandardScaler on continuous _AGE80
    - OneHotEncoder on categorical features (_SEX, _BMI5CAT, _SMOKER3)
    - Passthrough on binary indicators (DIABETES, EXERCISE)
    """
    # Explicit categories ensure fixed column ordering and safe unknown category handling
    sex_categories = [1.0, 2.0]
    bmi_categories = [1.0, 2.0, 3.0, 4.0]
    smk_categories = [1.0, 2.0, 3.0, 4.0]

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERIC_FEATURE_COLS),
            (
                "cat",
                OneHotEncoder(
                    categories=[sex_categories, bmi_categories, smk_categories],
                    sparse_output=False,
                    handle_unknown="ignore",
                ),
                CATEGORICAL_FEATURE_COLS,
            ),
            ("bin", "passthrough", BINARY_FEATURE_COLS),
        ],
        verbose_feature_names_out=False,
    )
    return preprocessor


def get_descriptive_feature_names() -> list[str]:
    """
    Return clean, descriptive, human-readable column names matching the
    13 transformed features produced by the ColumnTransformer.
    """
    return [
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


def preprocess_brfss(raw_xpt_path: Path, output_dir: Path, random_seed: int = 42):
    print("=" * 80)
    print(" PHASE 6C: BRFSS 2024 DATA PREPROCESSING & FEATURE ENGINEERING")
    print("=" * 80)
    print(f"Python Executable : {sys.executable}")
    print(f"Raw Input File    : {raw_xpt_path}")
    print(f"Output Directory  : {output_dir}")
    print(f"Random Seed       : {random_seed}")

    if not raw_xpt_path.exists():
        raise FileNotFoundError(f"Original BRFSS file not found: {raw_xpt_path}")

    # Record original file size for immutability verification
    initial_file_size = raw_xpt_path.stat().st_size
    output_dir.mkdir(parents=True, exist_ok=True)

    # -------------------------------------------------------------------------
    # STEP 1: Load Verified Columns from LLCP2024.XPT
    # -------------------------------------------------------------------------
    print("\n[STEP 1] Loading verified columns from LLCP2024.XPT...")
    df_raw = pd.read_sas(raw_xpt_path, format="xport", encoding="latin1")
    original_row_count = len(df_raw)
    print(f"Loaded {original_row_count:,} records and {df_raw.shape[1]} columns.")
    assert original_row_count == 457670, f"Expected 457,670 rows, got {original_row_count}!"

    # Keep only the verified columns
    df = df_raw[RAW_COLUMNS].copy()
    del df_raw  # Free memory

    # Create unique composite key for respondent provenance tracking
    df["COMPOSITE_ID"] = df["_STATE"].astype(int).astype(str) + "_" + df["SEQNO"].astype(int).astype(str)

    # -------------------------------------------------------------------------
    # STEP 2: Target Variable Formulation (_CRCREC3 -> CRC_SCREENING_UPTODATE)
    # -------------------------------------------------------------------------
    print("\n[STEP 2] Processing Target Variable (_CRCREC3)...")
    raw_target_counts = df["_CRCREC3"].value_counts(dropna=False).to_dict()
    print("Raw _CRCREC3 distribution:")
    for k, v in sorted(raw_target_counts.items(), key=lambda x: (pd.isna(x[0]), x[0])):
        print(f"  Code {k}: {v:,}")

    # Retain strictly valid recommendation adherence responses (Codes 1, 2, 3)
    target_mask = df["_CRCREC3"].isin([1.0, 2.0, 3.0])
    df_target = df[target_mask].copy()
    target_cohort_size = len(df_target)
    print(f"\nRetained target-classified cohort: {target_cohort_size:,} records")
    assert target_cohort_size == 227647, f"Expected 227,647 records, got {target_cohort_size}!"

    # Recode: Code 1 -> 1 (Up-to-date), Codes 2, 3 -> 0 (Not up-to-date)
    df_target[TARGET_COL] = (df_target["_CRCREC3"] == 1.0).astype(int)
    pos_count = (df_target[TARGET_COL] == 1).sum()
    neg_count = (df_target[TARGET_COL] == 0).sum()
    print("Target class balance in target cohort:")
    print(f"  - Non-adherent (0) : {neg_count:,} ({(neg_count/target_cohort_size*100):.2f}%)")
    print(f"  - Up-to-date (1)   : {pos_count:,} ({(pos_count/target_cohort_size*100):.2f}%)")

    # -------------------------------------------------------------------------
    # STEP 3: Feature Recoding and Special Code Handling
    # -------------------------------------------------------------------------
    print("\n[STEP 3] Recoding features and documenting individual missingness...")
    df_recode = df_target.copy()

    # Recode Diabetes: 1 -> 1 (Diagnosed), {2, 3, 4} -> 0 (No reported non-gestational diabetes), {7, 9} -> NaN
    df_recode["DIABETES"] = np.nan
    df_recode.loc[df_recode["DIABETE4"] == 1.0, "DIABETES"] = 1.0
    df_recode.loc[df_recode["DIABETE4"].isin([2.0, 3.0, 4.0]), "DIABETES"] = 0.0

    # Recode Exercise: 1 -> 1 (Active), 2 -> 0 (Inactive), {7, 9} -> NaN
    df_recode["EXERCISE"] = np.nan
    df_recode.loc[df_recode["EXERANY2"] == 1.0, "EXERCISE"] = 1.0
    df_recode.loc[df_recode["EXERANY2"] == 2.0, "EXERCISE"] = 0.0

    # Handle Smoking: Code 9 -> NaN
    df_recode.loc[df_recode["_SMOKER3"] == 9.0, "_SMOKER3"] = np.nan

    # Individual predictor validity conditions
    cond_age80 = df_recode["_AGE80"].notna() & (df_recode["_AGE80"] >= 45) & (df_recode["_AGE80"] <= 75)
    cond_sex = df_recode["_SEX"].isin([1.0, 2.0])
    cond_diab = df_recode["DIABETES"].isin([0.0, 1.0])
    cond_bmi = df_recode["_BMI5CAT"].isin([1.0, 2.0, 3.0, 4.0])
    cond_smk = df_recode["_SMOKER3"].isin([1.0, 2.0, 3.0, 4.0])
    cond_exer = df_recode["EXERCISE"].isin([0.0, 1.0])

    print("Individual Predictor Non-Response / Missingness in Target Cohort:")
    print(f"  - _AGE80 invalid/missing   : {(~cond_age80).sum():,} records ({(~cond_age80).mean()*100:.2f}%)")
    print(f"  - _SEX invalid/missing     : {(~cond_sex).sum():,} records ({(~cond_sex).mean()*100:.2f}%)")
    print(f"  - DIABETE4 (codes 7,9,NaN) : {(~cond_diab).sum():,} records ({(~cond_diab).mean()*100:.2f}%)")
    print(f"  - _BMI5CAT (system NaN)    : {(~cond_bmi).sum():,} records ({(~cond_bmi).mean()*100:.2f}%)")
    print(f"  - _SMOKER3 (code 9 DK/Ref) : {(~cond_smk).sum():,} records ({(~cond_smk).mean()*100:.2f}%)")
    print(f"  - EXERANY2 (codes 7,9,NaN) : {(~cond_exer).sum():,} records ({(~cond_exer).mean()*100:.2f}%)")

    # Export analytical raw recode dataset (N = 227,647)
    raw_recode_path = output_dir / "brfss_analytical_raw_recode.csv"
    df_recode.to_csv(raw_recode_path, index=False)
    print(f"\nSaved raw recoded analytical dataset: {raw_recode_path} ({len(df_recode):,} rows)")

    # -------------------------------------------------------------------------
    # STEP 4: Complete-Case Analytical Cohort Construction
    # -------------------------------------------------------------------------
    print("\n[STEP 4] Constructing Complete-Case Modeling Cohort...")
    complete_case_mask = cond_age80 & cond_sex & cond_diab & cond_bmi & cond_smk & cond_exer
    df_complete = df_recode[complete_case_mask].copy()
    complete_row_count = len(df_complete)

    dropped_count = target_cohort_size - complete_row_count
    dropped_pct = (dropped_count / target_cohort_size) * 100
    print(f"Complete-case analytical cohort : {complete_row_count:,} records ({100 - dropped_pct:.2f}% retention)")
    print(f"Total records removed          : {dropped_count:,} records ({dropped_pct:.2f}%)")
    assert complete_row_count == 211169, f"Expected 211,169 complete cases, got {complete_row_count}!"

    # Ensure integer types for recoded binary features
    df_complete["DIABETES"] = df_complete["DIABETES"].astype(int)
    df_complete["EXERCISE"] = df_complete["EXERCISE"].astype(int)

    # Export complete analytical cohort
    complete_path = output_dir / "brfss_analytical_complete.csv"
    df_complete.to_csv(complete_path, index=False)
    print(f"Saved complete-case analytical dataset: {complete_path}")

    # -------------------------------------------------------------------------
    # STEP 5: Stratified Train / Validation / Test Splitting (70% / 15% / 15%)
    # -------------------------------------------------------------------------
    print(f"\n[STEP 5] Splitting data (70% Train, 15% Val, 15% Test, Seed={random_seed})...")
    # Stratification strata: joint _STATE + '_' + TARGET
    split_strata = df_complete["_STATE"].astype(int).astype(str) + "_" + df_complete[TARGET_COL].astype(str)
    num_strata = split_strata.nunique()
    print(f"Total joint stratification strata (_STATE x Target): {num_strata} (Minimum cell size: {split_strata.value_counts().min()})")
    assert num_strata == 106, f"Expected 106 strata (53 states x 2 classes), got {num_strata}!"

    # First split: 70% Train, 30% Temporary
    sss1 = StratifiedShuffleSplit(n_splits=1, test_size=0.30, random_state=random_seed)
    train_idx, temp_idx = next(sss1.split(df_complete, split_strata))

    train_df = df_complete.iloc[train_idx].copy()
    temp_df = df_complete.iloc[temp_idx].copy()
    temp_strata = split_strata.iloc[temp_idx]

    # Second split: Temporary 30% split equally into 15% Validation and 15% Test
    sss2 = StratifiedShuffleSplit(n_splits=1, test_size=0.50, random_state=random_seed)
    val_idx, test_idx = next(sss2.split(temp_df, temp_strata))

    val_df = temp_df.iloc[val_idx].copy()
    test_df = temp_df.iloc[test_idx].copy()

    n_train = len(train_df)
    n_val = len(val_df)
    n_test = len(test_df)

    print(f"Train Set      : {n_train:,} records ({(n_train/complete_row_count*100):.2f}%) | Target Positive: {train_df[TARGET_COL].mean()*100:.2f}%")
    print(f"Validation Set : {n_val:,} records ({(n_val/complete_row_count*100):.2f}%) | Target Positive: {val_df[TARGET_COL].mean()*100:.2f}%")
    print(f"Test Set       : {n_test:,} records ({(n_test/complete_row_count*100):.2f}%) | Target Positive: {test_df[TARGET_COL].mean()*100:.2f}%")

    assert n_train == 147818, f"Expected 147,818 train records, got {n_train}!"
    assert n_val == 31675, f"Expected 31,675 validation records, got {n_val}!"
    assert n_test == 31676, f"Expected 31,676 test records, got {n_test}!"

    # -------------------------------------------------------------------------
    # STEP 6: Feature Engineering (Fitted on Training Set ONLY)
    # -------------------------------------------------------------------------
    print("\n[STEP 6] Fitting Feature Pipeline on Training Data ONLY...")
    preprocessor = build_preprocessor()

    # Fit ColumnTransformer strictly on Train
    X_train_raw = train_df[RAW_PREDICTOR_COLS]
    preprocessor.fit(X_train_raw)

    feature_names = get_descriptive_feature_names()
    print(f"Fitted pipeline produces {len(feature_names)} features:")
    for f in feature_names:
        print(f"  - {f}")
    assert len(feature_names) == 13, f"Expected 13 features, got {len(feature_names)}!"

    # Transform Train, Val, and Test
    X_train_arr = preprocessor.transform(train_df[RAW_PREDICTOR_COLS])
    X_val_arr = preprocessor.transform(val_df[RAW_PREDICTOR_COLS])
    X_test_arr = preprocessor.transform(test_df[RAW_PREDICTOR_COLS])

    X_train_df = pd.DataFrame(X_train_arr, columns=feature_names, index=train_df.index)
    X_val_df = pd.DataFrame(X_val_arr, columns=feature_names, index=val_df.index)
    X_test_df = pd.DataFrame(X_test_arr, columns=feature_names, index=test_df.index)

    y_train_df = train_df[[TARGET_COL]].copy()
    y_val_df = val_df[[TARGET_COL]].copy()
    y_test_df = test_df[[TARGET_COL]].copy()

    # Build combined split datasets (Transformed features + Target + Preserved Metadata)
    meta_cols_to_include = ["_STATE", "SEQNO", "COMPOSITE_ID", "_LLCPWT", "_STSTR", "_PSU"]
    train_combined = pd.concat([X_train_df, y_train_df, train_df[meta_cols_to_include]], axis=1)
    val_combined = pd.concat([X_val_df, y_val_df, val_df[meta_cols_to_include]], axis=1)
    test_combined = pd.concat([X_test_df, y_test_df, test_df[meta_cols_to_include]], axis=1)

    # -------------------------------------------------------------------------
    # STEP 7: Save Processed Outputs
    # -------------------------------------------------------------------------
    print("\n[STEP 7] Saving Processed CSV Datasets & Preprocessing Pipeline...")

    # 1. Combined split datasets
    train_combined.to_csv(output_dir / "brfss_train.csv", index=False)
    val_combined.to_csv(output_dir / "brfss_val.csv", index=False)
    test_combined.to_csv(output_dir / "brfss_test.csv", index=False)

    # 2. Separate X feature matrices
    X_train_df.to_csv(output_dir / "brfss_X_train.csv", index=False)
    X_val_df.to_csv(output_dir / "brfss_X_val.csv", index=False)
    X_test_df.to_csv(output_dir / "brfss_X_test.csv", index=False)

    # 3. Separate y target vectors
    y_train_df.to_csv(output_dir / "brfss_y_train.csv", index=False)
    y_val_df.to_csv(output_dir / "brfss_y_val.csv", index=False)
    y_test_df.to_csv(output_dir / "brfss_y_test.csv", index=False)

    # 4. Save fitted pipeline
    joblib_path = output_dir / "brfss_preprocessor.joblib"
    joblib.dump(preprocessor, joblib_path)
    print(f"Saved fitted preprocessing pipeline: {joblib_path}")

    # -------------------------------------------------------------------------
    # STEP 8: Comprehensive Verification & Integrity Assertions
    # -------------------------------------------------------------------------
    print("\n[STEP 8] Executing All 14 Verification Requirements...")

    # 1. Original records loaded
    print(f"Check 1: Original records loaded = {original_row_count:,}")
    assert original_row_count == 457670

    # 2. Target cohort size
    print(f"Check 2: Target cohort size = {target_cohort_size:,}")
    assert target_cohort_size == 227647

    # 3. Target category counts
    print(f"Check 3: Target counts -> Up-to-date: {pos_count:,}, Non-adherent: {neg_count:,}")
    assert pos_count == 167374
    assert neg_count == 60273

    # 4. Individual predictor missingness verified
    print("Check 4: Individual predictor missingness verified.")
    assert (~cond_diab).sum() == 357
    assert (~cond_bmi).sum() == 13268
    assert (~cond_smk).sum() == 2858
    assert (~cond_exer).sum() == 540

    # 5. Combined complete-case record count
    print(f"Check 5: Combined complete-case records = {complete_row_count:,}")
    assert complete_row_count == 211169

    # 6. Exact train/val/test counts
    print(f"Check 6: Exact split sizes = {n_train:,} / {n_val:,} / {n_test:,}")
    assert n_train == 147818 and n_val == 31675 and n_test == 31676

    # 7. Target distribution in each split
    print(f"Check 7: Target prevalence -> Train: {train_df[TARGET_COL].mean():.4f}, Val: {val_df[TARGET_COL].mean():.4f}, Test: {test_df[TARGET_COL].mean():.4f}")
    assert abs(train_df[TARGET_COL].mean() - val_df[TARGET_COL].mean()) < 0.001
    assert abs(train_df[TARGET_COL].mean() - test_df[TARGET_COL].mean()) < 0.001

    # 8. Number of features after encoding
    print(f"Check 8: Transformed feature count = {X_train_df.shape[1]}")
    assert X_train_df.shape[1] == 13
    assert X_val_df.shape[1] == 13
    assert X_test_df.shape[1] == 13

    # 9. No missing values in final feature matrices
    print("Check 9: Missing values in feature matrices = 0")
    assert not X_train_df.isna().any().any()
    assert not X_val_df.isna().any().any()
    assert not X_test_df.isna().any().any()

    # 10. Identical feature columns across partitions
    print("Check 10: Column names identical across partitions = True")
    assert list(X_train_df.columns) == list(X_val_df.columns) == list(X_test_df.columns) == feature_names

    # 11. Age scaler fitted on training data only
    age_scaler_fitted = preprocessor.named_transformers_["num"]
    print(f"Check 11: Age scaler fitted on Train: Mean={age_scaler_fitted.mean_[0]:.2f}, Scale={age_scaler_fitted.scale_[0]:.2f}")
    assert abs(age_scaler_fitted.mean_[0] - train_df["_AGE80"].mean()) < 1e-5

    # 12. No identifier, survey metadata, or target leakage into model features
    print("Check 12: Verifying zero metadata/target leakage into feature matrices...")
    for forbidden in [TARGET_COL] + meta_cols_to_include:
        assert forbidden not in X_train_df.columns
        assert forbidden not in X_val_df.columns
        assert forbidden not in X_test_df.columns

    # 13. No duplicate records across partitions
    print("Check 13: Verifying zero overlap across partitions...")
    train_keys = set(train_df["COMPOSITE_ID"])
    val_keys = set(val_df["COMPOSITE_ID"])
    test_keys = set(test_df["COMPOSITE_ID"])
    assert len(train_keys & val_keys) == 0, "Overlap detected between Train and Val!"
    assert len(train_keys & test_keys) == 0, "Overlap detected between Train and Test!"
    assert len(val_keys & test_keys) == 0, "Overlap detected between Val and Test!"

    # 14. Original dataset remains unchanged
    final_file_size = raw_xpt_path.stat().st_size
    print(f"Check 14: Original file size unchanged = {final_file_size == initial_file_size} ({final_file_size:,} bytes)")
    assert final_file_size == initial_file_size

    print("\n" + "=" * 80)
    print(" ALL 14 PHASE 6C PREPROCESSING & INTEGRITY VERIFICATIONS PASSED!")
    print("=" * 80)


def main():
    project_root = resolve_project_root()
    raw_xpt_path = project_root / "datasets" / "BRFSS" / "LLCP2024.XPT"
    output_dir = project_root / "datasets" / "BRFSS" / "processed"

    preprocess_brfss(raw_xpt_path, output_dir, random_seed=42)


if __name__ == "__main__":
    main()

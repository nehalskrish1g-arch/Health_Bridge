"""
03_nhis_preprocessing.py
=============================================================================
Project: Multilingual Deep Learning-Based Multi-Cancer Health Awareness
         and Colorectal Guidance System
Phase: Phase 6A — NHIS 2024 Data Preprocessing and Feature Engineering

Objective:
  1. Inspect and verify official NHIS 2024 codebook definitions.
  2. Handle missing and special survey values (Refused, Don't Know, Not Ascertained).
  3. Formulate the binary target variable (CANEV_A -> CANCER_HISTORY: 0/1).
  4. Compare complete-case vs imputation strategies without data leakage.
  5. Perform stratified train/validation/test splits (70% / 15% / 15%, seed=42).
  6. Fit feature transformers (scaling and encoding) on training data ONLY.
  7. Preserve complex survey design variables (WTFA_A, PSTRAT, PPSU) and
     the original household identifier (HHX) intact as metadata.
  8. Save clean, reproducible analytical datasets with exact 14-column schema.

Column Schema Architecture:
  - Model Inputs (9 features):
      ['AGE_SCALED', 'SEX_FEMALE', 'DIABETES',
       'BMI_UNDERWEIGHT', 'BMI_OVERWEIGHT', 'BMI_OBESE',
       'SMK_CURRENT_EVERYDAY', 'SMK_CURRENT_SOMEDAY', 'SMK_FORMER']
  - Target Variable (1 column):
      ['CANCER_HISTORY']
  - Survey Metadata (4 columns, strictly excluded from model feature matrix X):
      ['HHX', 'WTFA_A', 'PSTRAT', 'PPSU']
  Total Columns = 9 + 1 + 4 = 14 columns

Important Research Constraints:
  - Original 'adult24.csv' is never modified or overwritten.
  - BRFSS dataset is not touched in this phase.
  - Cancer history (CANEV_A) is a self-reported past outcome, NOT future cancer risk.
  - No model training or frontend development in this script.
=============================================================================
"""

import sys
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

# Explicit Column Specifications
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

METADATA_COLS = ["HHX", "WTFA_A", "PSTRAT", "PPSU"]
TARGET_COL = "CANCER_HISTORY"
ALL_PROCESSED_COLS = MODEL_FEATURE_COLS + [TARGET_COL] + METADATA_COLS


def resolve_project_root() -> Path:
    """Dynamically determine the project root directory."""
    return Path(__file__).resolve().parent.parent


def inspect_and_clean_nhis(raw_csv_path: Path, output_dir: Path, random_seed: int = 42):
    print("=" * 78)
    print(" PHASE 6A: NHIS 2024 PREPROCESSING & FEATURE ENGINEERING (UPDATED)")
    print("=" * 78)
    print(f"Python Executable : {sys.executable}")
    print(f"Raw Input File    : {raw_csv_path}")
    print(f"Output Directory  : {output_dir}")
    print(f"Random Seed       : {random_seed}")

    if not raw_csv_path.exists():
        raise FileNotFoundError(f"Original NHIS file not found: {raw_csv_path}")

    output_dir.mkdir(parents=True, exist_ok=True)

    # -------------------------------------------------------------------------
    # STEP 1: Load verified variables from raw adult24.csv
    # -------------------------------------------------------------------------
    print("\n[STEP 1] Loading selected verified variables from adult24.csv...")
    selected_vars = [
        "HHX",         # Household Serial Number (Unique household identifier in Sample Adult file)
        "AGEP_A",      # Continuous age (18-84, 85 top-coded; 97=Refused, 99=Don't Know)
        "SEX_A",       # Sex (1=Male, 2=Female; 7=Refused, 9=Don't Know)
        "DIBEV_A",     # Ever diagnosed diabetes (1=Yes, 2=No; 7=Refused, 9=Don't Know)
        "BMICAT_A",    # BMI category (1=Under, 2=Normal, 3=Over, 4=Obese; 9=Unknown)
        "SMKCIGST_A",  # Smoking status (1=Everyday, 2=Someday, 3=Former, 4=Never; 5,9=Unknown)
        "CANEV_A",     # Target: Ever diagnosed cancer (1=Yes, 2=No; 7=Refused, 9=Don't Know)
        "WTFA_A",      # Final Annual Sample Adult Weight
        "PSTRAT",      # Pseudo-Stratum
        "PPSU",        # Pseudo-PSU
    ]

    df_raw = pd.read_csv(raw_csv_path, usecols=selected_vars, low_memory=False)
    original_row_count = len(df_raw)
    print(f"Loaded {original_row_count:,} records and {len(selected_vars)} columns.")

    # -------------------------------------------------------------------------
    # STEP 2: Filter Target Variable (CANEV_A)
    # -------------------------------------------------------------------------
    print("\n[STEP 2] Processing Target Variable (CANEV_A)...")
    print("Raw CANEV_A distribution:")
    print(df_raw["CANEV_A"].value_counts(dropna=False).to_dict())

    # Retain strictly valid Yes (1) and No (2) responses
    target_valid_mask = df_raw["CANEV_A"].isin([1, 2])
    num_target_excluded = (~target_valid_mask).sum()
    df_valid = df_raw[target_valid_mask].copy()

    # Recode: 1 -> 1 (Yes, reported cancer history), 2 -> 0 (No reported cancer history)
    df_valid[TARGET_COL] = (df_valid["CANEV_A"] == 1).astype(int)
    print(f"Excluded {num_target_excluded} respondents with Refused (7) or Don't Know (9) for CANEV_A.")
    print(f"Retained {len(df_valid):,} records with ground-truth target labels.")
    print("Class balance:")
    print(f"  - No Cancer (0) : {(df_valid[TARGET_COL] == 0).sum():,} ({((df_valid[TARGET_COL] == 0).mean()*100):.2f}%)")
    print(f"  - Cancer (1)    : {(df_valid[TARGET_COL] == 1).sum():,} ({((df_valid[TARGET_COL] == 1).mean()*100):.2f}%)")

    # -------------------------------------------------------------------------
    # STEP 3: Handle Special Survey Response Codes in Features
    # -------------------------------------------------------------------------
    print("\n[STEP 3] Recoding special survey codes to NaN indicators...")
    df_recode = df_valid.copy()
    df_recode["AGE"] = df_recode["AGEP_A"].replace({97: np.nan, 99: np.nan})
    df_recode["SEX"] = df_recode["SEX_A"].replace({7: np.nan, 9: np.nan})
    df_recode["DIABETES"] = df_recode["DIBEV_A"].replace({7: np.nan, 9: np.nan})
    df_recode["BMI_CAT"] = df_recode["BMICAT_A"].replace({9: np.nan})
    df_recode["SMOKING"] = df_recode["SMKCIGST_A"].replace({5: np.nan, 9: np.nan})

    missing_summary = []
    for var, orig_col in [
        ("AGE", "AGEP_A"),
        ("SEX", "SEX_A"),
        ("DIABETES", "DIBEV_A"),
        ("BMI_CAT", "BMICAT_A"),
        ("SMOKING", "SMKCIGST_A"),
    ]:
        n_miss = df_recode[var].isna().sum()
        pct_miss = (n_miss / len(df_recode)) * 100
        missing_summary.append({
            "Feature": var,
            "Original_Col": orig_col,
            "Special_Codes_Found": n_miss,
            "Missing_Percentage": round(pct_miss, 2),
        })

    missing_df = pd.DataFrame(missing_summary)
    print(missing_df.to_string(index=False))

    # Save the raw recoded analytical dataset with explicit NaNs
    raw_recode_path = output_dir / "nhis_analytical_raw_recode.csv"
    df_recode.to_csv(raw_recode_path, index=False)
    print(f"\nSaved raw recoded analytical dataset: {raw_recode_path} ({len(df_recode):,} rows)")

    # -------------------------------------------------------------------------
    # STEP 4: Complete-Case Analysis Cohort Construction
    # -------------------------------------------------------------------------
    print("\n[STEP 4] Constructing Complete-Case Modeling Cohort...")
    feature_cols = ["AGE", "SEX", "DIABETES", "BMI_CAT", "SMOKING"]
    complete_case_mask = df_recode[feature_cols].notna().all(axis=1)
    df_complete = df_recode[complete_case_mask].copy()

    complete_row_count = len(df_complete)
    dropped_special_count = len(df_recode) - complete_row_count
    dropped_special_pct = (dropped_special_count / len(df_recode)) * 100

    print(f"Total complete-case records : {complete_row_count:,} ({100 - dropped_special_pct:.2f}% of valid target sample)")
    print(f"Records with special codes : {dropped_special_count:,} ({dropped_special_pct:.2f}%)")

    # Verify target balance preservation
    cc_pos = (df_complete[TARGET_COL] == 1).sum()
    cc_neg = (df_complete[TARGET_COL] == 0).sum()
    print(f"Target Distribution in Complete Cases:")
    print(f"  - No Cancer (0) : {cc_neg:,} ({(cc_neg / complete_row_count * 100):.2f}%)")
    print(f"  - Cancer (1)    : {cc_pos:,} ({(cc_pos / complete_row_count * 100):.2f}%)")

    complete_path = output_dir / "nhis_analytical_complete.csv"
    df_complete.to_csv(complete_path, index=False)
    print(f"Saved complete-case analytical dataset: {complete_path}")

    # -------------------------------------------------------------------------
    # STEP 5: Stratified Train / Validation / Test Splitting (70% / 15% / 15%)
    # -------------------------------------------------------------------------
    print(f"\n[STEP 5] Splitting data (70% Train, 15% Validation, 15% Test, Seed={random_seed})...")
    # First split: 70% Train, 30% Temporary
    train_df, temp_df = train_test_split(
        df_complete,
        test_size=0.30,
        random_state=random_seed,
        stratify=df_complete[TARGET_COL],
    )

    # Second split: Temporary 30% split equally into 15% Validation and 15% Test
    val_df, test_df = train_test_split(
        temp_df,
        test_size=0.50,
        random_state=random_seed,
        stratify=temp_df[TARGET_COL],
    )

    print(f"Train Set      : {len(train_df):,} records ({(len(train_df)/complete_row_count*100):.1f}%) | Cancer Prevalence: {train_df[TARGET_COL].mean()*100:.2f}%")
    print(f"Validation Set : {len(val_df):,} records ({(len(val_df)/complete_row_count*100):.1f}%) | Cancer Prevalence: {val_df[TARGET_COL].mean()*100:.2f}%")
    print(f"Test Set       : {len(test_df):,} records ({(len(test_df)/complete_row_count*100):.1f}%) | Cancer Prevalence: {test_df[TARGET_COL].mean()*100:.2f}%")

    # -------------------------------------------------------------------------
    # STEP 6: Feature Engineering & Preprocessing Transformations
    # -------------------------------------------------------------------------
    print("\n[STEP 6] Applying Preprocessing Transformations (Fitted on Train ONLY)...")
    # Fit StandardScaler for AGE on Train only to prevent data leakage
    age_scaler = StandardScaler()
    age_scaler.fit(train_df[["AGE"]])
    print(f"Age Scaler fitted on Train: Mean = {age_scaler.mean_[0]:.2f}, Std = {age_scaler.scale_[0]:.2f}")

    def transform_split(split_df: pd.DataFrame, scaler: StandardScaler) -> pd.DataFrame:
        transformed = pd.DataFrame(index=split_df.index)

        # 1. Continuous scaled feature (Model input)
        transformed["AGE_SCALED"] = scaler.transform(split_df[["AGE"]]).flatten()

        # 2. Binary clinical indicators (Model inputs)
        # SEX_A: 1=Male (reference), 2=Female
        transformed["SEX_FEMALE"] = (split_df["SEX"] == 2).astype(int)

        # DIBEV_A: 1=Yes, 2=No
        transformed["DIABETES"] = (split_df["DIABETES"] == 1).astype(int)

        # 3. Categorical BMI Indicators (Model inputs, reference: Normal Weight)
        transformed["BMI_UNDERWEIGHT"] = (split_df["BMI_CAT"] == 1).astype(int)
        transformed["BMI_OVERWEIGHT"] = (split_df["BMI_CAT"] == 3).astype(int)
        transformed["BMI_OBESE"] = (split_df["BMI_CAT"] == 4).astype(int)

        # 4. Categorical Smoking Indicators (Model inputs, reference: Never Smoker)
        transformed["SMK_CURRENT_EVERYDAY"] = (split_df["SMOKING"] == 1).astype(int)
        transformed["SMK_CURRENT_SOMEDAY"] = (split_df["SMOKING"] == 2).astype(int)
        transformed["SMK_FORMER"] = (split_df["SMOKING"] == 3).astype(int)

        # 5. Target Variable
        transformed[TARGET_COL] = split_df[TARGET_COL].astype(int)

        # 6. Preserved Survey Metadata (NOT ordinary model features)
        transformed["HHX"] = split_df["HHX"].values
        transformed["WTFA_A"] = split_df["WTFA_A"].values
        transformed["PSTRAT"] = split_df["PSTRAT"].values
        transformed["PPSU"] = split_df["PPSU"].values

        # Ensure exact column ordering
        return transformed[ALL_PROCESSED_COLS]

    train_proc = transform_split(train_df, age_scaler)
    val_proc = transform_split(val_df, age_scaler)
    test_proc = transform_split(test_df, age_scaler)

    # -------------------------------------------------------------------------
    # STEP 7: Save Processed Outputs (14 Columns Each)
    # -------------------------------------------------------------------------
    train_path = output_dir / "nhis_train.csv"
    val_path = output_dir / "nhis_val.csv"
    test_path = output_dir / "nhis_test.csv"

    train_proc.to_csv(train_path, index=False)
    val_proc.to_csv(val_path, index=False)
    test_proc.to_csv(test_path, index=False)

    print(f"\nSaved Train Dataset      : {train_path} ({train_proc.shape[0]:,} rows x {train_proc.shape[1]} cols)")
    print(f"Saved Validation Dataset : {val_path} ({val_proc.shape[0]:,} rows x {val_proc.shape[1]} cols)")
    print(f"Saved Test Dataset       : {test_path} ({test_proc.shape[0]:,} rows x {test_proc.shape[1]} cols)")

    # -------------------------------------------------------------------------
    # STEP 8: Verification & Integrity Assertions
    # -------------------------------------------------------------------------
    print("\n[STEP 8] Running Sanity, Metadata Isolation, and Leakage Checks...")

    # Check 1: Row count preservation
    assert len(train_proc) + len(val_proc) + len(test_proc) == complete_row_count, "Row count mismatch across splits!"
    assert complete_row_count == 31260, f"Expected 31,260 complete cases, got {complete_row_count}!"

    # Check 2: Column schema consistency (14 columns)
    assert train_proc.shape[1] == 14, f"Expected 14 columns, got {train_proc.shape[1]}"
    assert val_proc.shape[1] == 14, f"Expected 14 columns, got {val_proc.shape[1]}"
    assert test_proc.shape[1] == 14, f"Expected 14 columns, got {test_proc.shape[1]}"
    assert list(train_proc.columns) == ALL_PROCESSED_COLS, "Train columns do not match expected schema!"
    assert list(val_proc.columns) == ALL_PROCESSED_COLS, "Val columns do not match expected schema!"
    assert list(test_proc.columns) == ALL_PROCESSED_COLS, "Test columns do not match expected schema!"

    # Check 3: Check zero NaNs
    assert not train_proc.isna().any().any(), "Train dataset contains unexpected NaNs!"
    assert not val_proc.isna().any().any(), "Validation dataset contains unexpected NaNs!"
    assert not test_proc.isna().any().any(), "Test dataset contains unexpected NaNs!"

    # Check 4: Check HHX integrity and zero split overlap
    assert not train_proc["HHX"].isna().any(), "Train contains missing HHX values!"
    assert not val_proc["HHX"].isna().any(), "Val contains missing HHX values!"
    assert not test_proc["HHX"].isna().any(), "Test contains missing HHX values!"

    train_hhx = set(train_proc["HHX"])
    val_hhx = set(val_proc["HHX"])
    test_hhx = set(test_proc["HHX"])
    assert len(train_hhx & val_hhx) == 0, "Overlap detected between Train and Val HHX!"
    assert len(train_hhx & test_hhx) == 0, "Overlap detected between Train and Test HHX!"
    assert len(val_hhx & test_hhx) == 0, "Overlap detected between Val and Test HHX!"

    # Check 5: Survey weights valid
    assert (train_proc["WTFA_A"] <= 0).sum() == 0, "Non-positive survey weights found!"

    # Check 6: Explicit Model Feature Isolation
    # Verify that constructing X using MODEL_FEATURE_COLS excludes target and metadata
    X_train_check = train_proc[MODEL_FEATURE_COLS]
    assert X_train_check.shape[1] == 9, "Feature matrix X does not contain exactly 9 features!"
    for forbidden in [TARGET_COL] + METADATA_COLS:
        assert forbidden not in X_train_check.columns, f"Forbidden column {forbidden} found in feature matrix X!"

    print("ALL 10 INTEGRITY, PROVENANCE, AND LEAKAGE CHECKS PASSED SUCCESSFULLY!")
    print("=" * 78)


def main():
    project_root = resolve_project_root()
    raw_nhis_path = project_root / "datasets" / "NHIS" / "adult24.csv"
    output_dir = project_root / "datasets" / "NHIS" / "processed"

    inspect_and_clean_nhis(raw_nhis_path, output_dir, random_seed=42)


if __name__ == "__main__":
    main()

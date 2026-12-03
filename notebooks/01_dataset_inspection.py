"""
01_dataset_inspection.py
=============================================================================
Project: Multilingual Deep Learning-Based Colorectal Cancer Risk Awareness
         and Health Guidance System
Phase: Initial Dataset Inspection and Verification (Phase 3 & 4)

Datasets Inspected:
  1. NHIS 2024 (National Health Interview Survey) - CSV format
  2. BRFSS 2024 (Behavioral Risk Factor Surveillance System) - SAS XPT format

Important Research Rules:
  1. NEVER merge NHIS and BRFSS into a single unified dataset (different sampling
     designs, weighting methodologies, and target populations).
  2. NEVER assume missing values (NaN) mean "No". In survey data, skip patterns
     mean questions were legitimately not applicable to that respondent.
  3. NEVER invent columns, labels, or synthetic values.
  4. DO NOT treat colorectal cancer history or screening status as a future
     cancer-risk label. A screening test is a preventive health behavior, and
     past history is prevalence, not incidence.
  5. DO NOT train any model yet.
=============================================================================
"""

import sys
from pathlib import Path
import pandas as pd
import numpy as np


def find_file(possible_paths: list[Path]) -> Path:
    """Helper function to locate a file from a list of plausible paths."""
    for path in possible_paths:
        if path.exists() and path.is_file():
            return path
    raise FileNotFoundError(f"None of the candidate paths exist: {possible_paths}")


def inspect_nhis(project_root: Path):
    """
    Load and inspect the NHIS 2024 Adult dataset.
    """
    print("\n" + "=" * 70)
    print(" SECTION 1: NHIS 2024 DATASET INSPECTION (CSV FORMAT)")
    print("=" * 70)

    # 1. Resolve path to NHIS file
    nhis_candidates = [
        project_root / "datasets" / "NHIS" / "adult24.csv",
        project_root / "datasets" / "adult24.csv",
    ]
    nhis_path = find_file(nhis_candidates)
    print(f"[NHIS] Found dataset file at: {nhis_path}")
    print(f"[NHIS] File size: {nhis_path.stat().st_size / (1024 * 1024):.2f} MB")

    # 2. Load the CSV dataset using pandas
    print("[NHIS] Loading CSV data into pandas DataFrame...")
    df_nhis = pd.read_csv(nhis_path, low_memory=False)

    # 3. Dimensions and basic info
    num_rows, num_cols = df_nhis.shape
    print(f"[NHIS] Dimensions: {num_rows:,} rows x {num_cols} columns")

    # 4. Display first 5 records (selected preview)
    print("\n[NHIS] First 5 records (preview of first 8 columns):")
    print(df_nhis.iloc[:5, :8])

    # 5. Missing value summary (top 10 columns with highest missingness)
    missing_counts = df_nhis.isna().sum()
    missing_pct = (missing_counts / num_rows) * 100
    missing_df = pd.DataFrame({"Missing_Count": missing_counts, "Percentage": missing_pct})
    high_missing = missing_df[missing_df["Missing_Count"] > 0].sort_values(by="Percentage", ascending=False)
    print(f"\n[NHIS] Total columns with missing values: {len(high_missing)} out of {num_cols}")
    print("[NHIS] Top 10 columns with highest missing percentage:")
    print(high_missing.head(10).to_string())

    # 6. Relevant variables for Colorectal Cancer and general health guidance
    # CDC NHIS 2024 Variable Definitions:
    # - AGEP_A: Age in single years (85 is top-coded at 85+)
    # - SEX_A: Biological sex (1 = Male, 2 = Female, 7 = Refused, 9 = Don't Know)
    # - DIBEV_A: Ever told had diabetes (1 = Yes, 2 = No, 7 = Refused, 9 = Don't Know)
    # - BMICAT_A: Categorical BMI (1 = Underweight, 2 = Normal, 3 = Overweight, 4 = Obese, 9 = Unknown)
    # - SMKCIGST_A: Cigarette smoking status (1 = Current everyday, 2 = Current someday, 3 = Former, 4 = Never, ...)
    # - CANEV_A: Ever had cancer of any kind (1 = Yes, 2 = No, 7 = Refused, 9 = Don't Know)
    # - COLRCCAN_A: Colorectal cancer history (Asked only if CANEV_A == 1)
    # - COLONCAN_A: Colon cancer history (Asked only if CANEV_A == 1)
    # - RECTUCAN_A: Rectal cancer history (Asked only if CANEV_A == 1)
    target_vars_nhis = [
        "AGEP_A",
        "SEX_A",
        "DIBEV_A",
        "BMICAT_A",
        "SMKCIGST_A",
        "CANEV_A",
        "COLRCCAN_A",
        "COLONCAN_A",
        "RECTUCAN_A",
    ]

    print("\n" + "-" * 70)
    print(" [NHIS] Frequency Distributions of Key Variables")
    print("-" * 70)
    for var in target_vars_nhis:
        if var in df_nhis.columns:
            print(f"\nVariable: {var} (dtype: {df_nhis[var].dtype})")
            val_counts = df_nhis[var].value_counts(dropna=False).head(10)
            val_pct = (df_nhis[var].value_counts(dropna=False, normalize=True) * 100).head(10)
            summary_table = pd.DataFrame({"Count": val_counts, "Percentage (%)": val_pct.round(2)})
            print(summary_table.to_string())
        else:
            print(f"Warning: {var} not found in NHIS columns.")

    return df_nhis


def inspect_brfss(project_root: Path):
    """
    Load and inspect the BRFSS 2024 dataset (SAS XPT format).
    """
    print("\n" + "=" * 70)
    print(" SECTION 2: BRFSS 2024 DATASET INSPECTION (SAS XPT FORMAT)")
    print("=" * 70)

    # 1. Resolve path to BRFSS file
    brfss_candidates = [
        project_root / "datasets" / "BRFSS" / "LLCP2024.XPT",
        project_root / "datasets" / "LLCP2024.XPT",
    ]
    brfss_path = find_file(brfss_candidates)
    print(f"[BRFSS] Found dataset file at: {brfss_path}")
    print(f"[BRFSS] File size: {brfss_path.stat().st_size / (1024 * 1024):.2f} MB")

    # 2. Load the XPT file using pandas read_sas
    print("[BRFSS] Loading SAS XPT data into pandas DataFrame (encoding='infer')...")
    print("[BRFSS] Note: Because this file is >1 GB, loading may take 30-45 seconds.")
    df_brfss = pd.read_sas(brfss_path, format="xport", encoding="infer")

    # 3. Dimensions and basic info
    num_rows, num_cols = df_brfss.shape
    print(f"[BRFSS] Dimensions: {num_rows:,} rows x {num_cols} columns")

    # 4. Display first 5 records (selected preview)
    print("\n[BRFSS] First 5 records (preview of first 8 columns):")
    print(df_brfss.iloc[:5, :8])

    # 5. Missing value summary (top 10 columns with highest missingness)
    missing_counts = df_brfss.isna().sum()
    missing_pct = (missing_counts / num_rows) * 100
    missing_df = pd.DataFrame({"Missing_Count": missing_counts, "Percentage": missing_pct})
    high_missing = missing_df[missing_df["Missing_Count"] > 0].sort_values(by="Percentage", ascending=False)
    print(f"\n[BRFSS] Total columns with missing values: {len(high_missing)} out of {num_cols}")
    print("[BRFSS] Top 10 columns with highest missing percentage:")
    print(high_missing.head(10).to_string())

    # 6. Relevant variables for Colorectal Cancer, Lifestyle & Screening
    # CDC BRFSS 2024 Variable Definitions:
    # - _AGEG5YR: Fourteen-level reported age category (1: 18-24 ... 13: 80+, 14: Don't know/Refused)
    # - _SEX: Reported sex (1 = Male, 2 = Female)
    # - DIABETE4: Ever told had diabetes (1 = Yes, 2 = Yes during pregnancy, 3 = No, 4 = Pre-diabetes, ...)
    # - _BMI5CAT: Four-category Body Mass Index (1 = Underweight, 2 = Normal, 3 = Overweight, 4 = Obese)
    # - _SMOKER3: Four-level smoker status (1 = Current everyday, 2 = Current someday, 3 = Former, 4 = Never)
    # - EXERANY2: Exercise / physical activity in past 30 days (1 = Yes, 2 = No, 7 = Don't know, 9 = Refused)
    # - HADSIGM4: Ever had sigmoidoscopy or colonoscopy (1 = Yes, 2 = No, 7 = Don't know, 9 = Refused)
    # - COLNCNCR: Has doctor recommended colonoscopy/sigmoidoscopy or colon cancer screening
    target_vars_brfss = [
        "_AGEG5YR",
        "_SEX",
        "DIABETE4",
        "_BMI5CAT",
        "_SMOKER3",
        "EXERANY2",
        "HADSIGM4",
        "COLNCNCR",
    ]

    print("\n" + "-" * 70)
    print(" [BRFSS] Frequency Distributions of Key Variables")
    print("-" * 70)
    for var in target_vars_brfss:
        if var in df_brfss.columns:
            print(f"\nVariable: {var} (dtype: {df_brfss[var].dtype})")
            val_counts = df_brfss[var].value_counts(dropna=False).head(10)
            val_pct = (df_brfss[var].value_counts(dropna=False, normalize=True) * 100).head(10)
            summary_table = pd.DataFrame({"Count": val_counts, "Percentage (%)": val_pct.round(2)})
            print(summary_table.to_string())
        else:
            print(f"Warning: {var} not found in BRFSS columns.")

    return df_brfss


def main():
    print("=" * 70)
    print(" COLORECTAL CANCER PROJECT: DATASET INSPECTION")
    print("=" * 70)
    print(f"Python Executable : {sys.executable}")
    print(f"Python Version    : {sys.version.split()[0]}")

    # Determine project root directory dynamically
    project_root = Path(__file__).resolve().parent.parent
    print(f"Project Root Path : {project_root}")

    # Execute inspections
    df_nhis = inspect_nhis(project_root)
    df_brfss = inspect_brfss(project_root)

    print("\n" + "=" * 70)
    print(" SUMMARY OF INSPECTION FINDINGS")
    print("=" * 70)
    print(f"1. NHIS 2024  : {df_nhis.shape[0]:,} records x {df_nhis.shape[1]} variables (CSV)")
    print(f"2. BRFSS 2024 : {df_brfss.shape[0]:,} records x {df_brfss.shape[1]} variables (SAS XPT)")
    print("\n[NOTE] As per research guidelines:")
    print(" - Missing survey responses reflect skip patterns; do NOT impute them as 'No'.")
    print(" - NHIS and BRFSS datasets remain separate and unmerged.")
    print(" - Screening status indicates health-seeking behavior, NOT future cancer risk.")
    print("Inspection completed successfully!")


if __name__ == "__main__":
    main()
